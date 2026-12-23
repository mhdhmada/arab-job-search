#!/usr/bin/env python3
"""Make the text layer of a browser-printed PDF read as normal Arabic letters.

Browsers write Arabic glyphs into the PDF text map (ToUnicode) as "presentation
forms" (U+FB50..U+FDFF, U+FE70..U+FEFF): the initial, medial and final shapes
of each letter. People see the right letters, but an ATS that copies the text
gets look-alike characters that do not match a normal search for the same
word. This tool rewrites each font's ToUnicode map so every presentation form
maps to its normal letter(s) (Unicode NFKC).

It also removes the "ActualText" label that browsers put around single Arabic
letters. Arabic glyphs are stored in drawing order (left to right). Chrome's
own PDF reader (PDFium) turns plain glyphs back into reading order, but takes
labelled ones as they come, so a word of labelled letters is copied backwards.
Once the text map is right the label says nothing new, so it is dropped, but
only when the map already gives exactly the same letter. Browsers also place
every letter with its own operator, and PDFium then sometimes sees a space or a
line break inside a word, so the letters of one run are joined into one operator
at the same positions.

The drawing of the page is not touched: only the hidden text layer changes.

Usage:
  python tools/pdf_text_fix.py FILE.pdf            (fixes the file in place)
  python tools/pdf_text_fix.py IN.pdf --out OUT.pdf
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

try:
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, NameObject, NumberObject, StreamObject
except ImportError:  # pragma: no cover
    sys.exit("pypdf is missing. Run: python -m pip install pypdf")

# Latin ligatures (U+FB00..FB06, e.g. "fi") and Arabic presentation forms both go back to plain letters.
PRESENTATION = re.compile("[\uFB00-\uFB06\uFB50-\uFDFF\uFE70-\uFEFF]")
HEX = r"<([0-9A-Fa-f]*)>"
BFCHAR_BLOCK = re.compile(r"beginbfchar(.*?)endbfchar", re.S)
BFRANGE_BLOCK = re.compile(r"beginbfrange(.*?)endbfrange", re.S)
ARABIC = re.compile("[\u0600-\u06FF]")
# A font change, or an ActualText label around nothing but text-showing operators.
_NUM = rb"-?[\d.]+"
FONT_OR_LABEL = re.compile(
    rb"/(?P<font>[^\s/<>\[\]()]+) " + _NUM + rb" Tf\b"
    rb"|/Span\s*<<\s*/ActualText\s*<(?P<text>[0-9A-Fa-f]*)>\s*>>\s*BDC\s"
    rb"(?P<body>(?:\s|/[^\s/<>\[\]()]+ " + _NUM + rb" Tf\b|(?:" + _NUM + rb" )+(?:Td|Tm)\b|<[0-9A-Fa-f]+> Tj\b)*)"
    rb"EMC[ \t]*\r?\n?")
FONT = re.compile(rb"/([^\s/<>\[\]()]+) " + _NUM + rb" Tf\b")
SHOWN = re.compile(rb"<([0-9A-Fa-f]+)> Tj\b")
# One right-to-left run as Edge and Chrome write it, and the operators it may hold.
RUN = re.compile(rb"/ReversedChars BMC\n(.*?)EMC\nET\b", re.S)
RUN_OP = re.compile(
    rb"/(?P<font>[^\s/<>\[\]()]+) (?P<size>" + _NUM + rb") Tf\s+"
    rb"|(?P<matrix>(?:" + _NUM + rb" ){6}Tm)\s+"
    rb"|(?P<dx>" + _NUM + rb") (?P<dy>" + _NUM + rb") Td\s+"
    rb"|<(?P<show>[0-9A-Fa-f]+)> Tj\s+")
CODESPACE = re.compile(r"\d+\s+begincodespacerange.*?endcodespacerange", re.S)


def _decode_dst(hexstr: str) -> str:
    raw = bytes.fromhex(hexstr) if hexstr else b""
    if len(raw) % 2:
        raw = b"\x00" + raw
    return raw.decode("utf-16-be", errors="replace")


def _encode_dst(text: str) -> str:
    return text.encode("utf-16-be").hex().upper()


def parse_cmap(data: str) -> tuple[dict[str, str], int]:
    """Return {source code hex: unicode text} and the code width in hex digits."""
    mapping: dict[str, str] = {}
    width = 4
    for block in BFCHAR_BLOCK.findall(data):
        for src, dst in re.findall(HEX + r"\s*" + HEX, block):
            width = len(src)
            mapping[src.upper()] = _decode_dst(dst)
    for block in BFRANGE_BLOCK.findall(data):
        for match in re.finditer(HEX + r"\s*" + HEX + r"\s*(\[[^\]]*\]|<[0-9A-Fa-f]*>)", block):
            lo_hex, hi_hex, dst = match.groups()
            width = len(lo_hex)
            lo, hi = int(lo_hex, 16), int(hi_hex, 16)
            if dst.startswith("["):
                items = re.findall(HEX, dst)
                for offset, item in enumerate(items):
                    if lo + offset > hi:
                        break
                    mapping[f"{lo + offset:0{width}X}"] = _decode_dst(item)
            else:
                base = _decode_dst(dst[1:-1])
                if not base:
                    continue
                for offset in range(hi - lo + 1):
                    text = base[:-1] + chr(ord(base[-1]) + offset)
                    mapping[f"{lo + offset:0{width}X}"] = text
    return mapping, width


def normalize_value(text: str) -> str:
    return PRESENTATION.sub(lambda m: unicodedata.normalize("NFKC", m.group(0)), text)


def build_cmap(mapping: dict[str, str], codespace: str) -> str:
    lines = [
        "/CIDInit /ProcSet findresource begin",
        "12 dict begin",
        "begincmap",
        "/CIDSystemInfo",
        "<<  /Registry (Adobe)",
        "/Ordering (UCS)",
        "/Supplement 0",
        ">> def",
        "/CMapName /Adobe-Identity-UCS def",
        "/CMapType 2 def",
        codespace,
    ]
    items = sorted(mapping.items(), key=lambda kv: int(kv[0], 16))
    for start in range(0, len(items), 100):  # the PDF spec allows at most 100 per block
        chunk = items[start:start + 100]
        lines.append(f"{len(chunk)} beginbfchar")
        lines.extend(f"<{src}> <{_encode_dst(dst)}>" for src, dst in chunk)
        lines.append("endbfchar")
    lines += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end", ""]
    return "\n".join(lines)


def _fonts_in(resources, seen: set) -> list:
    found = []
    if resources is None:
        return found
    resources = resources.get_object()
    fonts = resources.get("/Font")
    if fonts is not None:
        for ref in fonts.get_object().values():
            found.append(ref)
    xobjects = resources.get("/XObject")
    if xobjects is not None:
        for ref in xobjects.get_object().values():
            key = getattr(ref, "idnum", id(ref))
            if key in seen:
                continue
            seen.add(key)
            obj = ref.get_object()
            if obj.get("/Subtype") == "/Form":
                found.extend(_fonts_in(obj.get("/Resources"), seen))
    return found


def drop_letter_labels(data: bytes, maps: dict[bytes, tuple[dict[str, str], int]]) -> tuple[bytes, int]:
    """Remove ActualText labels around single Arabic letters that the text map already gives.

    maps: font resource name -> (code to text, code width). Labels that add anything (several letters
    in one glyph, or a letter the map does not know) stay; empty ones go. Returns (content stream, labels removed).
    """
    font, removed = None, 0

    def replace(m):
        nonlocal font, removed
        if m.group("font"):
            font = m.group("font")
            return m.group(0)
        body = m.group("body")
        inner = FONT.findall(body)  # the first label of a line holds the font change itself
        if inner:
            font = inner[-1]
        label = _decode_dst(m.group("text").decode("ascii")).lstrip("\uFEFF")
        mapping, width = maps.get(font, ({}, 4))
        codes = b"".join(SHOWN.findall(body)).decode("ascii").upper()
        if not codes and ARABIC.search(label):  # empty: the text itself is drawn on the next page
            removed += 1
            return body
        if len(label) == 1 and ARABIC.match(label) and len(codes) == width and mapping.get(codes) == label:
            removed += 1
            return body
        return m.group(0)

    return FONT_OR_LABEL.sub(replace, data), removed


Widths = dict[bytes, tuple[dict[int, float], float]]  # font resource name -> ({glyph code: width}, default)


def join_letters(data: bytes, widths: Widths) -> tuple[bytes, set[bytes]]:
    """Write each right-to-left run as one text operator instead of one per letter, at the same positions.

    PDFium guesses spaces and line breaks between separate operators, so on some pages it cut words such as
    "تقارير" apart. A run with anything unexpected in it stays as it is. Widths are in 1/1000 of the font size.
    PDFium drops their fraction, so positions are written for whole widths; the caller must store whole widths
    (_whole_widths) for the fonts returned here. Returns (content stream, fonts of the joined runs).
    """
    fonts_used: set[bytes] = set()

    def rewrite(m):
        head, glyphs, end = [], [], 0  # glyphs: (code, exact position)
        font, size, start, pen = None, 0.0, 0.0, 0.0  # start: of the operator, pen: after the last glyph
        body = m.group(1)
        for op in RUN_OP.finditer(body):
            if op.start() != end:
                return m.group(0)
            end = op.end()
            if op.group("font") or op.group("matrix"):
                if glyphs:
                    return m.group(0)
                head.append(op.group(0).rstrip() + b"\n")
                if op.group("font"):
                    font, size = op.group("font"), float(op.group("size"))
            elif op.group("dx"):
                if float(op.group("dy")) or not glyphs:
                    return m.group(0)
                start += float(op.group("dx"))
                pen = start
            else:
                codes = op.group("show").decode("ascii")
                if font not in widths or not size or len(codes) % 4:
                    return m.group(0)
                for i in range(0, len(codes), 4):
                    glyphs.append((codes[i:i + 4], pen))
                    pen += widths[font][0].get(int(codes[i:i + 4], 16), widths[font][1]) * size / 1000
        if end != len(body) or len(glyphs) < 2:
            return m.group(0)
        fonts_used.add(font)
        known, default = widths[font]
        out, pen = "", 0.0
        for code, exact in glyphs:
            shift = round((pen - exact) * 1000 / size, 2)
            if abs(shift) >= 0.1:
                out += f"> {shift:g} <"
                pen -= shift * size / 1000
            out += code
            pen += int(known.get(int(code, 16), default)) * size / 1000
        return b"/ReversedChars BMC\n" + b"".join(head) + b"[<" + out.encode("ascii") + b">] TJ\nEMC\nET"

    return RUN.sub(rewrite, data), fonts_used


def _descendant_font(font):
    """The glyph table of a two-byte font (Identity-H), the only kind browsers use for Arabic."""
    if font.get("/Subtype") == "/Type0" and font.get("/Encoding") == "/Identity-H":
        return font["/DescendantFonts"].get_object()[0].get_object()
    return None


def _font_widths(resources) -> Widths:
    fonts = resources.get_object().get("/Font") if resources is not None else None
    found: Widths = {}
    for name, ref in (fonts.get_object() if fonts is not None else {}).items():
        glyph_font = _descendant_font(ref.get_object())
        if glyph_font is None:
            continue
        table = [x.get_object() for x in (glyph_font["/W"].get_object() if "/W" in glyph_font else [])]
        known, i = {}, 0
        while i + 1 < len(table):
            if isinstance(table[i + 1], list):  # first [w w w]
                known.update({int(table[i]) + n: float(w) for n, w in enumerate(table[i + 1])})
                i += 2
            else:  # first last w
                known.update({code: float(table[i + 2]) for code in range(int(table[i]), int(table[i + 1]) + 1)})
                i += 3
        found[name[1:].encode("latin-1")] = (known, float(glyph_font.get("/DW", 1000)))
    return found


def _whole_widths(glyph_font) -> None:
    """Drop the fraction of every glyph width, as PDFium does, so all readers place the letters the same."""
    def whole(value):
        value = value.get_object()
        return ArrayObject(whole(v) for v in value) if isinstance(value, list) else NumberObject(int(float(value)))

    for key in ("/W", "/DW"):
        if key in glyph_font:
            glyph_font[NameObject(key)] = whole(glyph_font[key])


def _font_maps(resources) -> dict[bytes, tuple[dict[str, str], int]]:
    fonts = resources.get_object().get("/Font") if resources is not None else None
    maps = {}
    for name, ref in (fonts.get_object() if fonts is not None else {}).items():
        to_unicode = ref.get_object().get("/ToUnicode")
        if to_unicode is not None:
            maps[name[1:].encode("latin-1")] = parse_cmap(to_unicode.get_object().get_data().decode("latin-1"))
    return maps


def _forms_in(resources, seen: set) -> list:
    """Form XObjects (groups of drawing commands) under these resources, nested ones included."""
    found = []
    xobjects = resources.get_object().get("/XObject") if resources is not None else None
    for ref in (xobjects.get_object() if xobjects is not None else {}).values():
        obj = ref.get_object()
        if obj.get("/Subtype") == "/Form" and id(obj) not in seen:
            seen.add(id(obj))
            found += [obj] + _forms_in(obj.get("/Resources"), seen)
    return found


def count_arabic_labels(pdf: Path) -> int:
    """ActualText labels with Arabic text still in the PDF: words that Chrome may copy backwards."""
    reader = PdfReader(str(pdf))
    streams, seen = [], set()
    for page in reader.pages:
        contents = page.get_contents()
        streams += [contents] if contents is not None else []
        streams += _forms_in(page.get("/Resources"), seen)
    labels = [m.group("text") for s in streams for m in FONT_OR_LABEL.finditer(s.get_data()) if m.group("text")]
    return sum(1 for text in labels if ARABIC.search(_decode_dst(text.decode("ascii"))))


def _fix_letter_order(writer: PdfWriter) -> int:
    """Drop needless labels and join the letters of every Arabic run. Returns the number of streams changed."""
    changed, seen, to_round = 0, set(), {}

    def fix(data: bytes, resources) -> bytes:
        data, _ = drop_letter_labels(data, _font_maps(resources))
        data, fonts_used = join_letters(data, _font_widths(resources))
        for name in fonts_used:
            glyph_font = _descendant_font(resources.get_object()["/Font"].get_object()["/" + name.decode("latin-1")].get_object())
            to_round[id(glyph_font)] = glyph_font
        return data

    for page in writer.pages:
        contents = page.get_contents()
        old = contents.get_data() if contents is not None else b""
        new = fix(old, page.get("/Resources"))
        if new != old:
            stream = StreamObject()
            stream.set_data(new)
            page[NameObject("/Contents")] = writer._add_object(stream.flate_encode())
            changed += 1
        for form in _forms_in(page.get("/Resources"), seen):
            old = form.get_data()
            new = fix(old, form.get("/Resources"))
            if new != old:
                form.set_data(new)
                changed += 1
    for glyph_font in to_round.values():  # last: every page needs the exact widths first
        _whole_widths(glyph_font)
    return changed


def fix_pdf(src: Path, dst: Path | None = None) -> int:
    """Rewrite presentation forms in every ToUnicode map and drop the labels that reverse Arabic words
    in Chrome. Returns the number of map entries changed."""
    dst = dst or src
    writer = PdfWriter(clone_from=str(src))
    changed = 0
    done: set = set()
    seen: set = set()
    for page in writer.pages:
        for font_ref in _fonts_in(page.get("/Resources"), seen):
            font = font_ref.get_object()
            tu_ref = font.get("/ToUnicode")
            if tu_ref is None:
                continue
            key = getattr(tu_ref, "idnum", None)
            if key is not None and key in done:
                continue
            if key is not None:
                done.add(key)
            stream = tu_ref.get_object()
            data = stream.get_data().decode("latin-1")
            mapping, _ = parse_cmap(data)
            fixed = {src_code: normalize_value(text) for src_code, text in mapping.items()}
            diff = sum(1 for k in mapping if mapping[k] != fixed[k])
            if not diff:
                continue
            changed += diff
            codespace_match = CODESPACE.search(data)
            codespace = codespace_match.group(0) if codespace_match else \
                "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange"
            new_stream = StreamObject()
            new_stream.set_data(build_cmap(fixed, codespace).encode("latin-1"))
            new_ref = writer._add_object(new_stream)
            font[NameObject("/ToUnicode")] = new_ref
    reordered = _fix_letter_order(writer)
    if changed or reordered or dst != src:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf", dir=str(Path(dst).parent)) as tmp:
            tmp_path = Path(tmp.name)
        try:
            with open(tmp_path, "wb") as fh:
                writer.write(fh)
            tmp_path.replace(dst)
        finally:
            if tmp_path.exists():
                tmp_path.unlink()
    return changed


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="Map Arabic presentation forms in a PDF text layer back to normal letters.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    if not args.pdf.is_file():
        print(f"pdf_text_fix: file not found: {args.pdf}", file=sys.stderr)
        return 1
    n = fix_pdf(args.pdf, args.out)
    print(f"pdf_text_fix: OK, {n} text-map entries normalized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
