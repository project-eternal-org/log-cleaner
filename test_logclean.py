#!/usr/bin/env python3
"""Plain-assert tests for logclean.py. Run: python3 test_logclean.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
TOOL = HERE / "logclean.py"
SAMPLE = HERE / "sample_messy.log"


def run(*args):
    r = subprocess.run([sys.executable, str(TOOL), *args],
                       capture_output=True, text=True)
    assert r.returncode == 0, f"exit {r.returncode}: {r.stderr}"
    return r.stdout


def main():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        out = td / "cleaned.txt"
        report = td / "report.md"
        stdout = run(str(SAMPLE), "-o", str(out),
                     "--extract", "emails,urls,ips", "--report", str(report))
        lines = out.read_text(encoding="utf-8").splitlines()

        # dedupe keeps first occurrence and order; no duplicates remain
        assert len(lines) == len(set(lines)), lines
        assert lines[0].startswith("2026-12-03 08:00:01 INFO server started"), lines[0]
        # empty lines removed
        assert "" not in lines
        # trailing whitespace trimmed
        assert all(l == l.rstrip() for l in lines)
        # Chinese text preserved
        assert any("用户 张三" in l for l in lines)

        # extraction: exactly the planted unique values
        emails = (td / "cleaned.emails.txt").read_text(encoding="utf-8").splitlines()
        assert emails == ["alice@example.com", "support@company.cn",
                          "bob@test.org", "admin@company.cn"], emails
        urls = (td / "cleaned.urls.txt").read_text(encoding="utf-8").splitlines()
        assert urls == ["https://example.com/api/data?id=42",
                        "http://mirror.example.net/files/a.zip",
                        "https://backup.example.com/report/2026"], urls
        ips = (td / "cleaned.ips.txt").read_text(encoding="utf-8").splitlines()
        assert ips == ["192.168.1.10", "10.0.0.5", "172.16.0.3"], ips  # 999.1.1.1 rejected

        # report counts: sample has 24 lines in
        text = report.read_text(encoding="utf-8")
        assert "- Lines in: 24" in text, text
        assert "- Lines out: 16" in text, text
        assert "- Empty lines removed: 3" in text, text
        assert "- Duplicate lines removed: 5" in text, text
        assert "- Extracted emails: 4" in text, text
        assert "- Extracted urls: 3" in text, text
        assert "- Extracted ips: 3" in text, text
        assert "Lines in:" in stdout

        # --keep-duplicates / --keep-empty disable the defaults
        out2 = td / "c2.txt"
        run(str(SAMPLE), "-o", str(out2), "--keep-duplicates", "--keep-empty")
        lines2 = out2.read_text(encoding="utf-8").splitlines()
        assert "" in lines2
        assert lines2.count("2026-12-03 08:07:00 INFO health check passed") == 2

        # --collapse-spaces + --sort
        out3 = td / "c3.txt"
        run(str(SAMPLE), "-o", str(out3), "--collapse-spaces", "--sort")
        lines3 = out3.read_text(encoding="utf-8").splitlines()
        assert lines3 == sorted(lines3)
        assert any("multiple spaces here" in l for l in lines3)

        # gb18030 input decodes
        gb = td / "gb.log"
        gb.write_bytes("中文日志第一行\n中文日志第一行\n第二行\n".encode("gb18030"))
        out4 = td / "c4.txt"
        run(str(gb), "-o", str(out4))
        assert out4.read_text(encoding="utf-8").splitlines() == ["中文日志第一行", "第二行"]

        # missing input -> exit 1
        r = subprocess.run([sys.executable, str(TOOL), str(td / "nope.log")],
                           capture_output=True, text=True)
        assert r.returncode == 1 and "not found" in r.stderr

    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
