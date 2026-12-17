#!/usr/bin/env python3
"""Make the text layer of a browser-printed PDF read as normal Arabic letters.

Browsers write Arabic glyphs into the PDF text map (ToUnicode) as "presentation
forms" (U+FB50..U+FDFF, U+FE70..U+FEFF): the initial, medial and final shapes
of each letter. People see the right letters, but an ATS that copies the text
gets look-alike characters that do not match a normal search for the same
word. This tool rewrites each font's ToUnicode map so every presentation form
maps to its normal letter(s) (Unicode NFKC). The drawing of the page is not
touched: only the hidden text map changes.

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
    from pypdf.generic import DictionaryObject, NameObject, StreamObject
except ImportError:  # pragma: no cover
    sys.exit("pypdf is missing. Run: python -m pip install pypdf")

# Latin ligatures (U+FB00..FB06, e.g. "fi") and Arabic presentation forms both go back to plain letters.
PRESENTATION = re.compile("[\uFB00-\uFB06\uFB50-\uFDFF\uFE70-\uFEFF]")
HEX = r"<([0-9A-Fa-f]*)>"
BFCHAR_BLOCK = re.compile(r"beginbfchar(.*?)endbfchar", re.S)
BFRANGE_BLOCK = re.compile(r"beginbfrange(.*?)endbfrange", re.S)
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


def fix_pdf(src: Path, dst: Path | None = None) -> int:
    """Rewrite presentation forms in every ToUnicode map. Returns the number of entries changed."""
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
    if changed or dst != src:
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
