#!/usr/bin/env python3
"""Assemble chapters_part1/2 into manual.json and report word count."""
from pathlib import Path
import json, re, importlib.util

HERE = Path(__file__).resolve().parent

def load_mod(name):
    path = HERE / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def words(s):
    return len(re.findall(r"\b[\w’'-]+\b", s, flags=re.UNICODE))

def main():
    p1 = load_mod("chapters_part1")
    p2 = load_mod("chapters_part2")
    chapters = list(p1.CHAPTERS_PART1) + list(p2.CHAPTERS_PART2)
    assert len(chapters) == 20, len(chapters)
    doc = {
        "title": "UK Survival & Civilisation Restart Manual",
        "version": "3.0",
        "chapters": chapters,
    }
    out = HERE / "manual.json"
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    total = 0
    print(f"Wrote {out}")
    for i, c in enumerate(chapters, 1):
        n = words(c["title"] + " " + c["text"])
        total += n
        print(f"  {i:02d} {n:5d}  {c['title']}")
    print(f"TOTAL {total} words")
    if total < 20000:
        raise SystemExit(f"Need >= 20000 words, got {total}")

if __name__ == "__main__":
    main()
