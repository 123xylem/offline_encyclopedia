#!/usr/bin/env python3
"""Fetch curated UK pages into compact cache extracts. Stdlib only."""
from __future__ import annotations

import argparse
import hashlib
import html as htmlmod
import json
import re
import ssl
import time
import urllib.error
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "sources.json"
CACHE = HERE / "cache" / "extracts"
IMAGES = HERE / "images"
ATTR = IMAGES / "ATTRIBUTION.json"
UA = "UKFieldManualBuilder/1.0 (+local offline research; educational)"
MAX_CHARS = 4500
SLEEP_S = 0.35


class Extractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._skip = 0
        self._tag = None
        self.title = ""
        self.blocks = []
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
            return
        if self._skip:
            return
        if tag in {"p", "li", "h1", "h2", "h3", "h4", "td", "th", "blockquote"}:
            self._flush()
            self._tag = tag
        elif tag == "br":
            self._buf.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
            return
        if self._skip:
            return
        if tag == self._tag:
            self._flush()

    def handle_data(self, data):
        if self._skip:
            return
        if self._tag == "title" or self._tag in {
            "p", "li", "h1", "h2", "h3", "h4", "td", "th", "blockquote"
        }:
            self._buf.append(data)
        # Capture document title even without tracking start via default
        # (title handled below via start).

    def handle_starttag_title_fix(self, tag, attrs):
        pass

    def _flush(self):
        if not self._tag:
            self._buf = []
            return
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        tag = self._tag
        self._tag = None
        self._buf = []
        if not text or len(text) < 2:
            return
        if tag == "title":
            self.title = text
            return
        prefix = ""
        if tag in {"h1", "h2", "h3", "h4"}:
            prefix = "# " if tag == "h1" else "## " if tag == "h2" else "### "
        elif tag == "li":
            prefix = "- "
        self.blocks.append(prefix + text)


# Fix Extractor to track title
_orig_start = Extractor.handle_starttag


def _start(self, tag, attrs):
    if tag == "title" and not self._skip:
        self._flush()
        self._tag = "title"
        return
    _orig_start(self, tag, attrs)


Extractor.handle_starttag = _start


def slug(url: str) -> str:
    h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    base = re.sub(r"[^a-z0-9]+", "-", url.lower())[-40:].strip("-")
    return f"{base}-{h}"


def fetch(url: str) -> str:
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=40, context=ctx) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


def extract_text(html: str) -> tuple[str, str]:
    p = Extractor()
    try:
        p.feed(html)
        p.close()
    except Exception:
        pass
    # Deduplicate near-identical consecutive lines
    out = []
    prev = ""
    for b in p.blocks:
        if b == prev:
            continue
        # Drop tiny junk crumbs
        if len(b) < 12 and not b.startswith("#") and not b.startswith("-"):
            continue
        out.append(b)
        prev = b
    body = "\n".join(out)
    body = htmlmod.unescape(body)
    if len(body) > MAX_CHARS:
        body = body[:MAX_CHARS].rsplit("\n", 1)[0] + "\n…[truncated]"
    return p.title or "", body


def write_diagrams() -> list[dict]:
    IMAGES.mkdir(parents=True, exist_ok=True)
    diagrams = {
        "fire-triangle.svg": FIRE_TRIANGLE,
        "water-treatment.svg": WATER_STEPS,
        "grid-reference.svg": GRID_REF,
        "radio-receiver.svg": RADIO_BLOCK,
        "simple-circuit.svg": SIMPLE_CIRCUIT,
        "four-stroke.svg": FOUR_STROKE,
        "hypothermia-care.svg": HYPOTHERMIA,
        "uk-crop-calendar.svg": CROP_CAL,
    }
    meta = []
    for name, svg in diagrams.items():
        path = IMAGES / name
        path.write_text(svg, encoding="utf-8")
        meta.append({
            "file": name,
            "path": str(path.relative_to(HERE)),
            "license": "Project educational diagram (CC0-equivalent)",
            "created": date.today().isoformat(),
        })
    ATTR.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


FIRE_TRIANGLE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 320" role="img" aria-label="Fire triangle">
  <rect width="480" height="320" fill="#f7f4ea"/>
  <polygon points="240,40 420,280 60,280" fill="#fff" stroke="#173447" stroke-width="3"/>
  <circle cx="240" cy="100" r="28" fill="#c45c26"/><text x="240" y="106" text-anchor="middle" fill="#fff" font-family="Georgia,serif" font-size="14">HEAT</text>
  <circle cx="140" cy="240" r="28" fill="#2d6875"/><text x="140" y="246" text-anchor="middle" fill="#fff" font-family="Georgia,serif" font-size="12">FUEL</text>
  <circle cx="340" cy="240" r="28" fill="#3a7d44"/><text x="340" y="246" text-anchor="middle" fill="#fff" font-family="Georgia,serif" font-size="11">OXYGEN</text>
  <text x="240" y="310" text-anchor="middle" fill="#173447" font-family="Georgia,serif" font-size="14">Remove any side to stop the fire</text>
</svg>
"""

WATER_STEPS = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 220" role="img" aria-label="Water treatment steps">
  <rect width="560" height="220" fill="#f7f4ea"/>
  <rect x="20" y="50" width="120" height="90" rx="8" fill="#fff" stroke="#173447"/>
  <rect x="160" y="50" width="120" height="90" rx="8" fill="#fff" stroke="#173447"/>
  <rect x="300" y="50" width="120" height="90" rx="8" fill="#fff" stroke="#173447"/>
  <rect x="440" y="50" width="100" height="90" rx="8" fill="#e7f0ef" stroke="#2d6875"/>
  <text x="80" y="100" text-anchor="middle" font-family="Georgia,serif" font-size="16" fill="#173447">1 Settle</text>
  <text x="220" y="100" text-anchor="middle" font-family="Georgia,serif" font-size="16" fill="#173447">2 Filter</text>
  <text x="360" y="100" text-anchor="middle" font-family="Georgia,serif" font-size="16" fill="#173447">3 Boil</text>
  <text x="490" y="100" text-anchor="middle" font-family="Georgia,serif" font-size="14" fill="#2d6875">Store</text>
  <text x="280" y="190" text-anchor="middle" font-family="Georgia,serif" font-size="14" fill="#173447">Clear looks are not enough — treat before drinking</text>
</svg>
"""

GRID_REF = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 360" role="img" aria-label="Grid reference">
  <rect width="480" height="360" fill="#f7f4ea"/>
  <g stroke="#9bbab8" stroke-width="1">
    <path d="M80 60 H400 M80 120 H400 M80 180 H400 M80 240 H400 M80 300 H400"/>
    <path d="M80 60 V300 M140 60 V300 M200 60 V300 M260 60 V300 M320 60 V300 M380 60 V300 M400 60 V300"/>
  </g>
  <rect x="200" y="180" width="60" height="60" fill="#2d6875" opacity=".25" stroke="#173447" stroke-width="2"/>
  <circle cx="230" cy="210" r="5" fill="#c45c26"/>
  <text x="90" y="50" font-family="Georgia,serif" font-size="13" fill="#173447">Northings ↑</text>
  <text x="300" y="340" font-family="Georgia,serif" font-size="13" fill="#173447">Eastings →  (read right, then up)</text>
  <text x="240" y="30" text-anchor="middle" font-family="Georgia,serif" font-size="16" fill="#173447">OS grid square example</text>
</svg>
"""

RADIO_BLOCK = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 180" role="img" aria-label="Radio receiver chain">
  <rect width="620" height="180" fill="#f7f4ea"/>
  <g font-family="Georgia,serif" font-size="13" fill="#173447">
    <rect x="20" y="50" width="90" height="60" rx="6" fill="#fff" stroke="#173447"/><text x="65" y="85" text-anchor="middle">Antenna</text>
    <rect x="140" y="50" width="90" height="60" rx="6" fill="#fff" stroke="#173447"/><text x="185" y="85" text-anchor="middle">Tuner</text>
    <rect x="260" y="50" width="100" height="60" rx="6" fill="#fff" stroke="#173447"/><text x="310" y="85" text-anchor="middle">Detector</text>
    <rect x="390" y="50" width="90" height="60" rx="6" fill="#fff" stroke="#173447"/><text x="435" y="85" text-anchor="middle">Audio</text>
    <rect x="510" y="50" width="90" height="60" rx="6" fill="#e7f0ef" stroke="#2d6875"/><text x="555" y="85" text-anchor="middle">Speaker</text>
  </g>
  <path d="M110 80 H140 M230 80 H260 M360 80 H390 M480 80 H510" stroke="#173447" stroke-width="2" marker-end="url(#a)"/>
  <defs><marker id="a" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z" fill="#173447"/></marker></defs>
  <text x="310" y="160" text-anchor="middle" font-family="Georgia,serif" font-size="13" fill="#173447">Power and earth must be sound before chasing signal faults</text>
</svg>
"""

SIMPLE_CIRCUIT = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 260" role="img" aria-label="Simple circuit">
  <rect width="480" height="260" fill="#f7f4ea"/>
  <path d="M80 80 H400 V180 H80 Z" fill="none" stroke="#173447" stroke-width="3"/>
  <rect x="70" y="110" width="30" height="40" fill="#fff" stroke="#173447"/><text x="85" y="210" text-anchor="middle" font-family="Georgia,serif" font-size="12">Battery</text>
  <line x1="200" y1="70" x2="200" y2="90" stroke="#173447" stroke-width="3"/>
  <line x1="190" y1="70" x2="210" y2="70" stroke="#173447" stroke-width="3"/>
  <text x="200" y="55" text-anchor="middle" font-family="Georgia,serif" font-size="12">Switch</text>
  <circle cx="340" cy="80" r="14" fill="#c45c26"/><text x="340" y="55" text-anchor="middle" font-family="Georgia,serif" font-size="12">Lamp</text>
  <text x="240" y="245" text-anchor="middle" font-family="Georgia,serif" font-size="14" fill="#173447">A complete loop is required for current to flow</text>
</svg>
"""

FOUR_STROKE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240" role="img" aria-label="Four stroke cycle">
  <rect width="640" height="240" fill="#f7f4ea"/>
  <g font-family="Georgia,serif" font-size="14" fill="#173447">
    <rect x="20" y="40" width="130" height="120" rx="8" fill="#fff" stroke="#173447"/><text x="85" y="100" text-anchor="middle">1 Intake</text>
    <rect x="170" y="40" width="130" height="120" rx="8" fill="#fff" stroke="#173447"/><text x="235" y="100" text-anchor="middle">2 Compress</text>
    <rect x="320" y="40" width="130" height="120" rx="8" fill="#fff" stroke="#173447"/><text x="385" y="100" text-anchor="middle">3 Power</text>
    <rect x="470" y="40" width="130" height="120" rx="8" fill="#e7f0ef" stroke="#2d6875"/><text x="535" y="100" text-anchor="middle">4 Exhaust</text>
  </g>
  <text x="320" y="210" text-anchor="middle" font-family="Georgia,serif" font-size="14" fill="#173447">Air + fuel in, spark, work out, spent gases leave</text>
</svg>
"""

HYPOTHERMIA = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 240" role="img" aria-label="Hypothermia care">
  <rect width="520" height="240" fill="#f7f4ea"/>
  <rect x="30" y="40" width="140" height="100" rx="8" fill="#fff" stroke="#173447"/>
  <rect x="190" y="40" width="140" height="100" rx="8" fill="#fff" stroke="#173447"/>
  <rect x="350" y="40" width="140" height="100" rx="8" fill="#e7f0ef" stroke="#2d6875"/>
  <text x="100" y="95" text-anchor="middle" font-family="Georgia,serif" font-size="15" fill="#173447">Shelter</text>
  <text x="260" y="95" text-anchor="middle" font-family="Georgia,serif" font-size="15" fill="#173447">Insulate</text>
  <text x="420" y="95" text-anchor="middle" font-family="Georgia,serif" font-size="15" fill="#2d6875">Get help</text>
  <text x="260" y="190" text-anchor="middle" font-family="Georgia,serif" font-size="13" fill="#173447">Remove wet layers · cover head · no alcohol · call 999 if severe</text>
</svg>
"""

CROP_CAL = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 260" role="img" aria-label="UK crop calendar">
  <rect width="640" height="260" fill="#f7f4ea"/>
  <text x="320" y="30" text-anchor="middle" font-family="Georgia,serif" font-size="16" fill="#173447">UK outdoor seasons (indicative)</text>
  <g font-family="Georgia,serif" font-size="12" fill="#173447">
    <text x="20" y="70">Potatoes</text><rect x="120" y="55" width="200" height="20" fill="#2d6875" opacity=".7"/>
    <text x="20" y="110">Beans</text><rect x="180" y="95" width="180" height="20" fill="#3a7d44" opacity=".7"/>
    <text x="20" y="150">Brassicas</text><rect x="150" y="135" width="260" height="20" fill="#173447" opacity=".55"/>
    <text x="20" y="190">Winter salads</text><rect x="80" y="175" width="120" height="20" fill="#c45c26" opacity=".55"/><rect x="420" y="175" width="120" height="20" fill="#c45c26" opacity=".55"/>
  </g>
  <text x="120" y="240" font-family="Georgia,serif" font-size="11" fill="#536975">Mar</text>
  <text x="220" y="240" font-family="Georgia,serif" font-size="11" fill="#536975">May</text>
  <text x="320" y="240" font-family="Georgia,serif" font-size="11" fill="#536975">Jul</text>
  <text x="420" y="240" font-family="Georgia,serif" font-size="11" fill="#536975">Sep</text>
  <text x="520" y="240" font-family="Georgia,serif" font-size="11" fill="#536975">Nov</text>
</svg>
"""


def harvest_pages(refresh: bool = False) -> dict:
    data = json.loads(SOURCES.read_text(encoding="utf-8"))
    CACHE.mkdir(parents=True, exist_ok=True)
    results = {"fetched": 0, "cached": 0, "failed": [], "files": []}
    for page in data.get("pages", []):
        url = page["url"]
        sid = page.get("id") or slug(url)
        out = CACHE / f"{sid}.json"
        if out.exists() and not refresh:
            results["cached"] += 1
            results["files"].append(str(out.relative_to(HERE)))
            continue
        try:
            html = fetch(url)
            title, body = extract_text(html)
            payload = {
                "id": sid,
                "chapter": page.get("chapter"),
                "label": page.get("label"),
                "url": url,
                "fetched": date.today().isoformat(),
                "title": title,
                "extract": body,
                "chars": len(body),
            }
            out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            results["fetched"] += 1
            results["files"].append(str(out.relative_to(HERE)))
            print(f"OK  {sid} ({len(body)} chars)")
            time.sleep(SLEEP_S)
        except Exception as e:
            # Keep a stub so chapter writing can continue
            stub = {
                "id": sid,
                "chapter": page.get("chapter"),
                "label": page.get("label"),
                "url": url,
                "fetched": date.today().isoformat(),
                "title": page.get("label") or sid,
                "extract": f"[fetch failed: {e}]\nUse known public UK facts for this topic and re-check the live page.",
                "chars": 0,
                "error": str(e),
            }
            out.write_text(json.dumps(stub, ensure_ascii=False, indent=2), encoding="utf-8")
            results["failed"].append({"id": sid, "error": str(e)})
            print(f"FAIL {sid}: {e}")
            time.sleep(SLEEP_S)
    return results


def main():
    ap = argparse.ArgumentParser(description="Harvest curated UK sources into cache/")
    ap.add_argument("--refresh", action="store_true", help="Re-download even if cache exists")
    ap.add_argument("--diagrams-only", action="store_true", help="Only write local SVG diagrams")
    args = ap.parse_args()
    print("Writing educational diagrams…")
    meta = write_diagrams()
    print(f"  {len(meta)} diagrams in images/")
    if args.diagrams_only:
        return
    print("Harvesting pages…")
    res = harvest_pages(refresh=args.refresh)
    print(
        f"Done. fetched={res['fetched']} cached={res['cached']} "
        f"failed={len(res['failed'])} files={len(res['files'])}"
    )
    summary = HERE / "cache" / "harvest-summary.json"
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(
        json.dumps({**res, "date": date.today().isoformat()}, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
