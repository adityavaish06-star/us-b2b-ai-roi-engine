#!/usr/bin/env python3
import datetime
import email.utils
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

BASE_URL = "https://us-b2b-ai-roi-engine.adityakasaudhan06.workers.dev"
PIN_IMAGE_URL = f"{BASE_URL}/pin-cover.jpg"
GUMROAD_CHECKOUT = "https://adityakasaudhan.gumroad.com/l/tmvrfh/LAUNCH29?wanted=true"


def clean_slug(slug: str) -> str:
    s = re.sub(r"[^a-z0-9-]+", "-", str(slug).lower()).strip("-")
    return s or "b2b-ai-roi-calculator"


def build_valid_rss(items: list) -> str:
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    rss_items = []
    for idx, item in enumerate(reversed(items[-15:])):
        slug = clean_slug(item.get("slug", f"tool-{idx}"))
        title = escape(str(item.get("title", "US B2B AI ROI Calculator")).strip())
        niche = str(item.get("niche", "fpa")).upper()
        desc = escape(
            f"Interactive {niche} ROI Calculator: {item.get('title', '')}. "
            "Model annual labor burn, payback period, and unlock the 2026 CFO AI Automation Vault."
        )
        link = f"{BASE_URL}/#{slug}"
        pub_str = email.utils.format_datetime(now_utc - datetime.timedelta(minutes=idx * 30), usegmt=True)
        guid = escape(f"{slug}-v2")
        rss_items.append(
            "    <item>\n"
            f"      <title>{title}</title>\n"
            f"      <link>{link}</link>\n"
            f"      <guid isPermaLink=\"false\">{guid}</guid>\n"
            f"      <pubDate>{pub_str}</pubDate>\n"
            f"      <description>{desc}</description>\n"
            f"      <enclosure url=\"{PIN_IMAGE_URL}\" length=\"106771\" type=\"image/jpeg\" />\n"
            f"      <media:content url=\"{PIN_IMAGE_URL}\" medium=\"image\" type=\"image/jpeg\" width=\"1000\" height=\"1500\" />\n"
            "    </item>"
        )

    last_build = email.utils.format_datetime(now_utc, usegmt=True)
    xml_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        "    <title>Vaish AI &amp; Finance Systems — US B2B AI ROI Engine</title>\n"
        f"    <link>{BASE_URL}/</link>\n"
        f'    <atom:link href="{BASE_URL}/rss.xml" rel="self" type="application/rss+xml" />\n'
        "    <description>Interactive US B2B AI Workflow &amp; FP&amp;A Cost-Savings Calculators and CFO Automation Toolkits.</description>\n"
        "    <language>en-us</language>\n"
        f"    <lastBuildDate>{last_build}</lastBuildDate>\n"
        + "\n".join(rss_items)
        + "\n  </channel>\n</rss>\n"
    )
    ET.fromstring(xml_doc.encode("utf-8"))
    return xml_doc


def self_heal_sitemap_and_links():
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{BASE_URL}/</loc>\n"
        f"    <lastmod>{today}</lastmod>\n"
        "    <changefreq>daily</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    ET.fromstring(sitemap_xml.encode("utf-8"))
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap_xml)

    if os.path.exists("index.html"):
        html = open("index.html", encoding="utf-8").read()
        if "lemonsqueezy.com" in html:
            html = re.sub(r"https://[^\s\"']*lemonsqueezy\.com[^\s\"']*", GUMROAD_CHECKOUT, html)
            with open("index.html", "w", encoding="utf-8") as f:
                f.write(html)


def main():
    db_path = "data/calculators.json"
    os.makedirs("data", exist_ok=True)
    try:
        existing = json.load(open(db_path, encoding="utf-8")) if os.path.exists(db_path) else []
        if not isinstance(existing, list):
            existing = []
    except Exception:
        existing = []

    existing_slugs = {clean_slug(x.get("slug", "")) for x in existing if isinstance(x, dict)}

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        from google import genai
        client = genai.Client(api_key=api_key)
        prompt = (
            "Generate 1 new unique US B2B Finance or AI Workflow ROI Calculator JSON object with keys: "
            "slug (kebab-case), title (string), niche (fpa, video, or dev), default_seats (int 2-25), "
            "default_hours (int 5-25), default_rate (int 45-120). Return ONLY valid JSON, no markdown."
        )
        try:
            resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            time.sleep(5)
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", resp.text.strip())
            new_item = json.loads(raw)
            if isinstance(new_item, dict) and "slug" in new_item and "title" in new_item:
                new_item["slug"] = clean_slug(new_item["slug"])
                if new_item["slug"] not in existing_slugs:
                    existing.append(new_item)
        except Exception as err:
            print("Gemini generation skipped/fallback:", err)

    with open(db_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2)

    rss_xml = build_valid_rss(existing)
    with open("rss.xml", "w", encoding="utf-8") as f:
        f.write(rss_xml)

    self_heal_sitemap_and_links()
    print(f"OK: {len(existing)} tools, validated rss.xml + sitemap.xml + index.html links.")


if __name__ == "__main__":
    main()
