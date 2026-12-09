#!/usr/bin/env python3
"""Check that search and AI crawlers can fetch a site, and say who blocks them when they can't.

Usage: python3 crawler_check.py [url ...] [--config seo.config.yaml]
  urls default to the config's site.base_url (plus site.extra_live_hosts as https://<host>/).
For each user agent prints the HTTP status; a 403/503 is labelled with the likely blocker from the
response headers (Cloudflare, Vercel, Akamai, ...). robots.txt rules for each bot are reported too.
"""
import sys
import urllib.error
import urllib.request
import urllib.robotparser

from seo_config import load_config, positional

BOTS = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "OAI-SearchBot": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
    "GPTBot": "Mozilla/5.0 (compatible; GPTBot/1.1; +https://openai.com/gptbot)",
    "ClaudeBot": "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "PerplexityBot": "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
}


def blocker(h):
    h = {k.lower(): v for k, v in h.items()}
    if "cf-ray" in h or "cloudflare" in h.get("server", "").lower():
        return "Cloudflare (bot rules / AI crawler blocking; check Security -> Events)"
    if "x-vercel-id" in h:
        return "Vercel (firewall / attack challenge mode)"
    if "akamai" in h.get("server", "").lower():
        return "Akamai"
    return "origin server"


def fetch(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    try:
        r = urllib.request.urlopen(req, timeout=20)
        return r.status, dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers)
    except Exception as e:  # noqa: BLE001
        return type(e).__name__, {}


def main():
    cfg = load_config()
    urls = positional() or [cfg["site"]["base_url"]] + [f"https://{h}/" for h in cfg["site"].get("extra_live_hosts", [])]
    bad = 0
    for url in urls:
        print(f"\n{url}")
        rp = urllib.robotparser.RobotFileParser(url.rstrip("/") + "/robots.txt")
        try:
            rp.read()
        except Exception:  # noqa: BLE001
            rp = None
        for name, ua in BOTS.items():
            code, h = fetch(url, ua)
            allowed = rp.can_fetch(name, url) if rp else None
            note = "" if code == 200 else f"  <- blocked by {blocker(h)}" if code in (401, 403, 429, 503) else ""
            robots = "" if allowed in (True, None) else "  robots.txt disallows"
            bad += code != 200 or allowed is False
            print(f"  {code!s:>4}  {name:14}{note}{robots}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
