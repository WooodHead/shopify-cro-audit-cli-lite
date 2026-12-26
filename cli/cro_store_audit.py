#!/usr/bin/env python3
"""
Zero-dependency E-Commerce / Shopify Storefront CRO HTML Auditor (Python 3 stdlib only).

Usage:
  python3 cro_store_audit.py --url https://example-store.com [--out report.md] [--json-out report.json]
  python3 cro_store_audit.py --html-file fixtures/sample-pdp-good.html [--base-url https://example-store.com]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


class _StoreParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.viewport = ""
        self.title_parts: list[str] = []
        self.in_title = False
        self.h1_count = 0
        self.img_total = 0
        self.img_missing_alt = 0
        self.img_lazy = 0
        self.img_eager_high = 0
        self.jsonld_blocks: list[str] = []
        self.in_jsonld = False
        self.jsonld_buf: list[str] = []
        self.links: list[str] = []
        self.button_texts: list[str] = []
        self.in_btn = False
        self.btn_buf: list[str] = []
        self.text_parts: list[str] = []
        self.skip_text = False
        self.script_count = 0
        self.has_search_input = False

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attrs = {k.lower(): (v or "").strip() for k, v in attrs_list}
        if t in ("script", "style", "noscript"):
            if t == "script":
                self.script_count += 1
                if "ld+json" in attrs.get("type", "").lower():
                    self.in_jsonld = True
                    self.jsonld_buf = []
            self.skip_text = True
        elif t == "title":
            self.in_title = True
        elif t == "meta" and attrs.get("name", "").lower() == "viewport":
            self.viewport = attrs.get("content", "")
        elif t == "h1":
            self.h1_count += 1
        elif t == "img":
            self.img_total += 1
            if not attrs.get("alt"):
                self.img_missing_alt += 1
            if attrs.get("loading", "").lower() == "lazy":
                self.img_lazy += 1
            if attrs.get("fetchpriority", "").lower() == "high":
                self.img_eager_high += 1
        elif t == "a":
            href = attrs.get("href", "")
            if href:
                self.links.append(href.lower())
        elif t == "input":
            itype = attrs.get("type", "").lower()
            name = (attrs.get("name", "") + " " + attrs.get("placeholder", "")).lower()
            if itype == "search" or "search" in name:
                self.has_search_input = True
        elif t == "button":
            self.in_btn = True
            self.btn_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            if t == "script" and self.in_jsonld:
                self.jsonld_blocks.append("".join(self.jsonld_buf).strip())
                self.in_jsonld = False
            self.skip_text = False
        elif t == "title":
            self.in_title = False
        elif t == "button" and self.in_btn:
            self.button_texts.append(" ".join("".join(self.btn_buf).split()).lower())
            self.in_btn = False

    def handle_data(self, data: str) -> None:
        if self.in_jsonld:
            self.jsonld_buf.append(data)
        if self.in_title:
            self.title_parts.append(data)
        if self.in_btn:
            self.btn_buf.append(data)
        if not self.skip_text:
            self.text_parts.append(data)


def audit_html(html: str, label: str = "page", http_status: int = 200) -> dict[str, Any]:
    p = _StoreParser()
    p.feed(html)
    body_text = " ".join(" ".join(p.text_parts).split()).lower()
    all_links = " ".join(p.links)
    all_btns = " ".join(p.button_texts)

    has_product_schema = False
    has_offer_schema = False
    has_review_schema = False
    for raw in p.jsonld_blocks:
        try:
            obj = json.loads(raw)
        except Exception:
            continue
        dump = json.dumps(obj).lower()
        if '"product"' in dump:
            has_product_schema = True
        if '"offer"' in dump or '"offers"' in dump:
            has_offer_schema = True
        if '"aggregaterating"' in dump or '"review"' in dump:
            has_review_schema = True

    checks = []

    def add(name: str, ok: bool, detail: str, fix: str, weight: int = 10) -> None:
        checks.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail, "fix": "—" if ok else fix, "weight": weight})

    add("HTTP 2xx reachable", 200 <= http_status < 300, f"Status {http_status}", "Fix server response code before driving paid traffic", 10)
    add("Mobile viewport meta", "width=device-width" in p.viewport.lower(), p.viewport or "Missing", "Add <meta name='viewport' content='width=device-width, initial-scale=1'>", 10)
    add("Single primary <h1>", p.h1_count == 1, f"{p.h1_count} <h1> found", "Use one clear semantic <h1> for the product/offer title", 8)
    add("Add to Cart / Buy CTA detected", any(k in all_btns or k in body_text for k in ("add to cart", "add to bag", "buy now", "checkout")), "CTA label check", "Render an explicit high-contrast 'Add to Cart' button", 12)
    add("Site search field present", p.has_search_input or "search" in all_links, "Search control check", "Expose a visible search bar or icon in header", 8)
    add("Product + Offer JSON-LD schema", has_product_schema and has_offer_schema, f"Product={has_product_schema}, Offer={has_offer_schema}", "Add Product + Offer structured data for Google Shopping rich results", 10)
    add("Review / rating trust signal", has_review_schema or bool(re.search(r"\breview(s)?\b|\brated\b", body_text)), "Schema or visible review text", "Show verified buyer star summary beside product title", 8)
    add("Shipping & Return policy links", ("shipping" in all_links or "shipping" in body_text) and ("return" in all_links or "refund" in all_links or "return" in body_text), "Policy presence check", "Place 30-day return & ETA shipping summary near Add to Cart", 10)
    add("Express pay / wallet signal", any(k in body_text for k in ("apple pay", "shop pay", "paypal", "google pay", "klarna", "visa")), "Payment trust signal", "Display clean payment badges near buy box/footer", 6)
    add("Image alt text coverage", p.img_total > 0 and p.img_missing_alt == 0, f"{p.img_total} imgs, {p.img_missing_alt} missing alt", "Populate descriptive alt text for accessibility and Google Images", 8)
    add("Hero LCP priority hint", p.img_eager_high >= 1, f"{p.img_eager_high} img(s) with fetchpriority='high'", "Set fetchpriority='high' on hero/main PDP image (never lazy)", 5)
    add("Script bloat check (<= 18 scripts)", p.script_count <= 18, f"{p.script_count} <script> tags", "Audit and strip unused Shopify app script tags", 5)

    earned = sum(c["weight"] for c in checks if c["status"] == "PASS")
    total_w = sum(c["weight"] for c in checks)
    score = round(100 * earned / total_w) if total_w else 0
    return {"target": label, "score": score, "passed": sum(1 for c in checks if c["status"] == "PASS"), "failed": sum(1 for c in checks if c["status"] == "FAIL"), "checks": checks}


def to_markdown(res: dict[str, Any]) -> str:
    lines = [
        f"# E-Commerce CRO Readiness Audit — {res['target']}",
        "",
        f"- **Score:** `{res['score']} / 100`",
        f"- **Counts:** {res['passed']} pass · {res['failed']} fail",
        "",
        "| Check | Status | Detail | Recommended Fix |",
        "| --- | --- | --- | --- |",
    ]
    for c in res["checks"]:
        lines.append(f"| {c['check']} | {c['status']} | {c['detail']} | {c['fix']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Zero-dependency E-Commerce CRO HTML auditor")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--url", help="Live storefront URL to audit")
    src.add_argument("--html-file", help="Offline HTML file path")
    ap.add_argument("--out", help="Optional Markdown output path")
    ap.add_argument("--json-out", help="Optional JSON output path")
    args = ap.parse_args()

    if args.html_file:
        p = Path(args.html_file)
        res = audit_html(p.read_text(encoding="utf-8", errors="ignore"), label=p.name, http_status=200)
    else:
        req = urllib.request.Request(args.url, headers={"User-Agent": "WindSeed-CRO-Audit/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                res = audit_html(r.read().decode("utf-8", errors="ignore"), label=args.url, http_status=r.status)
        except urllib.error.HTTPError as e:
            res = audit_html("", label=args.url, http_status=e.code)

    md = to_markdown(res)
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
