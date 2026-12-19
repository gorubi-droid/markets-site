#!/usr/bin/env python3
"""Put the ALMA Wealth Management logo and favicon on the built site pages.

Run after every site build:  python3 brand/apply.py <site root>
Idempotent: a page that already carries the logo is left as it is.
"""
import os
import re
import sys

ICON = '<link rel="icon" type="image/svg+xml" href="/brand/alma-icon-aa.svg">'
ALT = "ALMA Wealth Management"


def add_icon(s):
    if "alma-icon-aa.svg" in s:
        return s
    m = re.search(r"</title>\s*", s)
    return s[: m.end()] + ICON + "\n" + s[m.end():] if m else s


def add_css(s, css):
    i = s.find("</style>")
    return s[:i] + css + "\n" + s[i:] if i >= 0 else s


def home(s):
    if "alma-logo-primary.svg" in s:
        return s, True
    s = add_css(s, ".brand{display:block;margin:0 0 32px}.brand img{width:240px;max-width:70%;height:auto;display:block}")
    m = re.search(r"<main[^>]*>\s*", s)
    if not m:
        return s, False
    tag = f'<a class="brand" href="/" aria-label="{ALT}"><img src="/brand/alma-logo-primary.svg" alt="{ALT} — Global Vision · Tailored Legacy"></a>\n'
    return s[: m.end()] + tag + s[m.end():], True


def markets(s):
    if "ss-brand" in s:
        return s, True
    s = add_css(s, ".ss-brand{display:flex;align-items:center;margin-right:12px}.ss-brand img{height:34px;width:auto;display:block}")
    m = re.search(r'<header class="ss-bar">', s)
    if not m:
        return s, False
    tag = f'<a href="/" class="ss-brand" aria-label="{ALT} — home"><img src="/brand/alma-logo-horizontal.svg" alt="{ALT}"></a>'
    return s[: m.end()] + tag + s[m.end():], True


def model(s):
    if "alma-brand" in s:
        return s, True
    s = add_css(s, ".alma-brand{display:inline-block;margin-bottom:18px}.alma-brand img{height:38px;width:auto;display:block}")
    m = re.search(r'<nav class="topnav"', s)
    if not m:
        return s, False
    tag = f'<a class="alma-brand" href="/" aria-label="{ALT} — home"><img src="/brand/alma-logo-horizontal.svg" alt="{ALT}"></a>\n  '
    return s[: m.start()] + tag + s[m.start():], True


def main(root):
    pages = {"index.html": home, "markets/index.html": markets,
             "models/il/index.html": model, "models/global/index.html": model}
    ok = True
    for rel, fn in pages.items():
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            print(f"brand: {rel} missing")
            ok = False
            continue
        with open(p, encoding="utf-8") as f:
            s = f.read()
        new, found = fn(add_icon(s))
        if not found:
            print(f"brand: no place for the logo in {rel}")
            ok = False
        if new != s:
            with open(p, "w", encoding="utf-8") as f:
                f.write(new)
            print(f"brand: logo added to {rel}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
