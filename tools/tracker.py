#!/usr/bin/env python3
"""Application tracker: one CSV file on your computer (my/tracker.csv by default).

Statuses, in order:
  lead        found, not checked yet
  checked     scored by /score (fit and eligibility checked)
  ready       tailored CV and letter are ready
  applied     YOU sent the application (this tool never sends anything)
  interview   at least one interview scheduled or done
  offer       written offer received
  signed      contract signed (go to /onboard)
  rejected | withdrawn | no_response | closed (posting expired) | skipped (not eligible or not a fit)

Commands:
  python tools/tracker.py add --company "X" --role "Y" --country SA [--city Riyadh] [--url URL]
                              [--source "LinkedIn"] [--status lead] [--score 78] [--notes "..."]
  python tools/tracker.py list [--status applied] [--open]
  python tools/tracker.py show ID
  python tools/tracker.py update ID [--status applied] [--date 2026-12-16] [--score N] [--notes "..."]
                                    [--contact "name, email"] [--next "..." --next-date 2026-12-20]
                                    [--followup]   (records that YOU sent a follow-up today or on --date)
  python tools/tracker.py due [--today 2026-12-16]   (follow-ups and next steps that are due)
Options for every command: --file PATH (default my/tracker.csv)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PRIVATE, utf8_console  # noqa: E402

FIELDS = ["id", "company", "role", "country", "city", "remote", "source", "url", "status", "score",
          "found_date", "applied_date", "followups", "last_followup", "contact", "next_action",
          "next_date", "notes", "updated"]
STATUSES = ["lead", "checked", "ready", "applied", "interview", "offer", "signed",
            "rejected", "withdrawn", "no_response", "closed", "skipped"]
FINAL = {"signed", "rejected", "withdrawn", "no_response", "closed", "skipped"}
FOLLOWUP_AFTER_DAYS = 7      # first nudge 7 days after applying
SECOND_FOLLOWUP_DAYS = 7     # second nudge 7 days after the first
MAX_FOLLOWUPS = 2            # then stop and mark no_response after NO_RESPONSE_DAYS
NO_RESPONSE_DAYS = 30


def today() -> dt.date:
    return dt.date.today()


def parse_date(value: str | None) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise SystemExit(f"Date must be YYYY-MM-DD, got: {value}")


def safe_cell(value) -> str:
    """Stop spreadsheet formula injection when the CSV is opened in Excel."""
    text = "" if value is None else str(value).replace("\r", " ").replace("\n", " ").strip()
    if text[:1] in ("=", "+", "-", "@", "\t"):
        text = "'" + text
    return text


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        for field in FIELDS:
            row.setdefault(field, "")
    return rows


def save(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    # utf-8-sig so Excel on Windows shows Arabic correctly
    with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: safe_cell(row.get(k, "")) for k in FIELDS})
    tmp.replace(path)


def next_id(rows: list[dict]) -> str:
    nums = [int(r["id"]) for r in rows if str(r.get("id", "")).isdigit()]
    return f"{(max(nums) + 1) if nums else 1:03d}"


def find(rows: list[dict], ident: str) -> dict:
    for row in rows:
        if row["id"] == ident or row["id"] == ident.zfill(3):
            return row
    raise SystemExit(f"No application with id {ident}. Run: python tools/tracker.py list")


def fmt_row(row: dict) -> str:
    score = f" score {row['score']}" if row.get("score") else ""
    where = ", ".join(x for x in (row.get("city"), row.get("country")) if x)
    return f"[{row['id']}] {row['status']:<11} {row['role']} | {row['company']} | {where}{score}"


def cmd_add(args, rows, path):
    if args.status not in STATUSES:
        raise SystemExit(f"Unknown status '{args.status}'. Use one of: {', '.join(STATUSES)}")
    for row in rows:
        if args.url and row.get("url") == args.url:
            print(f"Already tracked: {fmt_row(row)}")
            return 0
        if row["company"].casefold() == args.company.casefold() and row["role"].casefold() == args.role.casefold() \
                and row["status"] not in FINAL:
            print(f"Already tracked (same company and role, still open): {fmt_row(row)}")
            return 0
    row = {k: "" for k in FIELDS}
    row.update(id=next_id(rows), company=args.company, role=args.role, country=args.country.upper(),
               city=args.city or "", remote="yes" if args.remote else "", source=args.source or "",
               url=args.url or "", status=args.status, score=args.score or "",
               found_date=(parse_date(args.date) or today()).isoformat(), followups="0", notes=args.notes or "",
               updated=today().isoformat())
    rows.append(row)
    save(path, rows)
    print(f"Added: {fmt_row(row)}")
    return 0


def cmd_list(args, rows, path):
    shown = [r for r in rows if (not args.status or r["status"] == args.status)
             and (not args.open or r["status"] not in FINAL)]
    if not shown:
        print("No applications match." if rows else f"The tracker is empty ({path}).")
        return 0
    for row in shown:
        print(fmt_row(row))
    counts = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    print("Totals: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: STATUSES.index(kv[0]) if kv[0] in STATUSES else 99)))
    return 0


def cmd_show(args, rows, path):
    row = find(rows, args.id)
    for field in FIELDS:
        if row.get(field):
            print(f"{field:>13}: {row[field]}")
    return 0


def cmd_update(args, rows, path):
    row = find(rows, args.id)
    when_date = parse_date(args.date) or today()
    if when_date > today():
        raise SystemExit(f"The date {when_date} is in the future. Use the real date, YYYY-MM-DD.")
    when = when_date.isoformat()
    for field in ("company", "role", "city", "url", "source"):
        value = getattr(args, field, None)
        if value:
            row[field] = value.strip()
    if args.country:
        row["country"] = args.country.strip().upper()
    if args.status:
        if args.status not in STATUSES:
            raise SystemExit(f"Unknown status '{args.status}'. Use one of: {', '.join(STATUSES)}")
        row["status"] = args.status
        if args.status == "applied" and not row.get("applied_date"):
            row["applied_date"] = when
            found = parse_date(row.get("found_date"))
            if found and found > when_date:
                row["found_date"] = when
                print(f"Note: found date moved to {when}, because the application was sent before it was tracked.")
    if args.score is not None:
        row["score"] = args.score
    if args.contact:
        row["contact"] = args.contact
    if args.notes:
        row["notes"] = (row["notes"] + " | " if row.get("notes") else "") + f"{when}: {args.notes}"
    if args.next is not None:
        row["next_action"] = args.next
        row["next_date"] = (parse_date(args.next_date).isoformat() if args.next_date else "")
    if args.followup:
        row["followups"] = str(int(row.get("followups") or 0) + 1)
        row["last_followup"] = when
    row["updated"] = today().isoformat()
    save(path, rows)
    print(f"Updated: {fmt_row(row)}")
    return 0


def due_items(rows: list[dict], on: dt.date) -> list[tuple[str, dict, str]]:
    items = []
    for row in rows:
        status = row["status"]
        if row.get("next_date") and status not in FINAL:
            nd = parse_date(row["next_date"])
            if nd and nd <= on:
                items.append(("next step", row, row.get("next_action") or "planned step"))
        if status != "applied":
            continue
        applied = parse_date(row.get("applied_date"))
        if not applied:
            continue
        n = int(row.get("followups") or 0)
        last = parse_date(row.get("last_followup")) or applied
        days = (on - applied).days
        if n == 0 and days >= FOLLOWUP_AFTER_DAYS:
            items.append(("follow-up 1", row, f"applied {days} days ago, no reply recorded"))
        elif 0 < n < MAX_FOLLOWUPS and (on - last).days >= SECOND_FOLLOWUP_DAYS:
            items.append(("follow-up 2", row, f"first follow-up {(on - last).days} days ago"))
        elif n >= MAX_FOLLOWUPS and days >= NO_RESPONSE_DAYS:
            items.append(("close", row, f"{days} days and {n} follow-ups: mark no_response and move on"))
    return items


def cmd_due(args, rows, path):
    on = parse_date(args.today) or today()
    items = due_items(rows, on)
    if not items:
        print(f"Nothing due on {on.isoformat()}.")
        return 0
    for kind, row, why in items:
        print(f"{kind:<12} {fmt_row(row)} :: {why}")
    return 0


def main(argv=None) -> int:
    utf8_console()
    parser = argparse.ArgumentParser(description="Track job applications in a local CSV file.")
    parser.add_argument("--file", type=Path, default=PRIVATE / "tracker.csv")
    sub = parser.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--company", required=True)
    a.add_argument("--role", required=True)
    a.add_argument("--country", required=True, help="two-letter code, e.g. SA, AE, EG, or REMOTE")
    a.add_argument("--city")
    a.add_argument("--remote", action="store_true")
    a.add_argument("--source")
    a.add_argument("--url")
    a.add_argument("--status", default="lead")
    a.add_argument("--score")
    a.add_argument("--date", help="date found, YYYY-MM-DD (default today)")
    a.add_argument("--notes")
    l = sub.add_parser("list")
    l.add_argument("--status")
    l.add_argument("--open", action="store_true")
    s = sub.add_parser("show")
    s.add_argument("id")
    u = sub.add_parser("update")
    u.add_argument("id")
    u.add_argument("--status")
    u.add_argument("--date")
    u.add_argument("--score")
    u.add_argument("--contact")
    u.add_argument("--notes")
    u.add_argument("--next")
    u.add_argument("--next-date")
    u.add_argument("--followup", action="store_true")
    for field in ("--company", "--role", "--country", "--city", "--url", "--source"):
        u.add_argument(field, help="correct this field")
    d = sub.add_parser("due")
    d.add_argument("--today")
    for p in (a, l, s, u, d):
        p.add_argument("--file", type=Path, default=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    path = args.file
    rows = load(path)
    return {"add": cmd_add, "list": cmd_list, "show": cmd_show, "update": cmd_update, "due": cmd_due}[args.cmd](args, rows, path)


if __name__ == "__main__":
    sys.exit(main())
