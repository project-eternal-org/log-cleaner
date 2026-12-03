#!/usr/bin/env python3
"""Log & Text Cleaner — clean messy text/log files and extract useful data.

Pure Python 3.9+ standard library. Runs 100% locally; no data leaves
your machine.

Usage:
  python3 logclean.py messy.log
  python3 logclean.py messy.log -o cleaned.txt --extract emails,urls,ips
  python3 logclean.py messy.log --collapse-spaces --sort --report report.md
"""
import argparse
import re
import sys
from pathlib import Path

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
SPACES_RE = re.compile(r"[ \t]{2,}")


def read_text(path):
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"error: cannot decode {path} as utf-8 or gb18030")


def valid_ip(s):
    return all(0 <= int(p) <= 255 for p in s.split("."))


def extract(lines, kinds):
    found = {k: [] for k in kinds}
    seen = {k: set() for k in kinds}
    for line in lines:
        if "emails" in kinds:
            for m in EMAIL_RE.findall(line):
                if m not in seen["emails"]:
                    seen["emails"].add(m); found["emails"].append(m)
        if "urls" in kinds:
            for m in URL_RE.findall(line):
                m = m.rstrip(".,;:!?")
                if m not in seen["urls"]:
                    seen["urls"].add(m); found["urls"].append(m)
        if "ips" in kinds:
            for m in IP_RE.findall(line):
                if valid_ip(m) and m not in seen["ips"]:
                    seen["ips"].add(m); found["ips"].append(m)
    return found


def clean(lines, keep_empty=False, keep_dupes=False, collapse=False, sort=False):
    stats = {"empty_removed": 0, "dupes_removed": 0}
    out, seen = [], set()
    for line in lines:
        line = line.rstrip()
        if collapse:
            line = SPACES_RE.sub(" ", line)
        if not keep_empty and line == "":
            stats["empty_removed"] += 1
            continue
        if not keep_dupes:
            if line in seen:
                stats["dupes_removed"] += 1
                continue
            seen.add(line)
        out.append(line)
    if sort:
        out.sort()
    return out, stats


def main(argv=None):
    p = argparse.ArgumentParser(description="Clean messy text/log files and extract emails, URLs, IPs.")
    p.add_argument("input", help="input text/log file")
    p.add_argument("-o", "--output", help="output file (default: <name>.cleaned.txt)")
    p.add_argument("--keep-empty", action="store_true", help="keep empty lines")
    p.add_argument("--keep-duplicates", action="store_true", help="keep duplicate lines")
    p.add_argument("--collapse-spaces", action="store_true", help="collapse multiple spaces/tabs to one")
    p.add_argument("--sort", action="store_true", help="sort output lines")
    p.add_argument("--extract", metavar="KINDS",
                   help="comma list: emails,urls,ips — writes <name>.<kind>.txt next to output")
    p.add_argument("--report", metavar="FILE", help="also write a Markdown summary report")
    args = p.parse_args(argv)

    in_path = Path(args.input)
    if not in_path.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 1
    out_path = Path(args.output) if args.output else in_path.with_name(in_path.stem + ".cleaned.txt")

    kinds = []
    if args.extract:
        kinds = [k.strip().lower() for k in args.extract.split(",") if k.strip()]
        bad = [k for k in kinds if k not in ("emails", "urls", "ips")]
        if bad:
            print(f"error: unknown extract kind(s): {', '.join(bad)} (use emails,urls,ips)", file=sys.stderr)
            return 2

    lines = read_text(in_path).splitlines()
    cleaned, stats = clean(lines, keep_empty=args.keep_empty,
                           keep_dupes=args.keep_duplicates,
                           collapse=args.collapse_spaces, sort=args.sort)
    out_path.write_text("\n".join(cleaned) + ("\n" if cleaned else ""), encoding="utf-8")

    found = extract(cleaned, kinds) if kinds else {}
    for kind, items in found.items():
        (out_path.parent / f"{out_path.stem}.{kind}.txt").write_text(
            "\n".join(items) + ("\n" if items else ""), encoding="utf-8")

    summary = [
        f"# Log Clean Report — {in_path.name}",
        "",
        f"- Lines in: {len(lines)}",
        f"- Lines out: {len(cleaned)}",
        f"- Empty lines removed: {stats['empty_removed']}",
        f"- Duplicate lines removed: {stats['dupes_removed']}",
    ]
    for kind in kinds:
        summary.append(f"- Extracted {kind}: {len(found[kind])}")
    text = "\n".join(summary) + "\n"
    print(text, end="")
    print(f"cleaned: {out_path}")
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
        print(f"report:  {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
