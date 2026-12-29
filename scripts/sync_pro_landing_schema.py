#!/usr/bin/env python3
"""Rewrite the JSON-LD in pro/index.html from its visible FAQ, so the two always match.

    python scripts/sync_pro_landing_schema.py YYYY-MM-DD
"""
import html
import json
import re
import sys
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "pro/index.html"
URL = "https://www.betlegendpicks.com/pro/"
START, END = "<!-- SCHEMA-START -->", "<!-- SCHEMA-END -->"

text = PAGE.read_text(encoding="utf-8")
plain = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
faqs = [(plain(q), plain(a)) for q, a in re.findall(r"<details><summary>(.*?)</summary><p>(.*?)</p></details>", text, re.S)]
assert faqs
desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', text).group(1))
blocks = [
    {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "BetLegend Pro", "url": URL,
     "description": desc, "applicationCategory": "SportsApplication", "operatingSystem": "Web",
     "image": URL + "pro-social-card.png", "dateModified": sys.argv[1],
     "offers": [
         {"@type": "Offer", "name": "Free", "price": "0", "priceCurrency": "USD"},
         {"@type": "Offer", "name": "Monthly", "price": "49.00", "priceCurrency": "USD"},
         {"@type": "Offer", "name": "Annual", "price": "399.00", "priceCurrency": "USD"}],
     "publisher": {"@type": "Organization", "name": "BetLegend", "url": "https://www.betlegendpicks.com/"}},
    {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
]
ld = "\n".join(f'<script type="application/ld+json">{json.dumps(b, ensure_ascii=False)}</script>' for b in blocks)
a, b = text.index(START) + len(START), text.index(END)
PAGE.write_text(text[:a] + "\n" + ld + "\n" + text[b:], encoding="utf-8", newline="\n")
print(len(faqs), "FAQ entries written")
