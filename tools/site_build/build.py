#!/usr/bin/env python3
"""Build the static Vercel site from the dashboard page, its CSV files and the two model pages.

Usage: python3 build.py <page.html> <datasets.json> <data_dir> <model_il.html> <model_global.html> <out_dir>
"""
import html, json, os, re, shutil, sys
from datetime import datetime, timezone

page_path, ds_path, data_dir, il_path, gl_path, out = sys.argv[1:7]
HERE = os.path.dirname(os.path.abspath(__file__))

LINKS = {
    "https://claude.ai/artifact/UJ51e6pZSsjtN2EsxkR28o": "/models/il/",
    "https://claude.ai/artifact/HPyWkNRbSkBGsUHFBpUKeb": "/models/global/",
    "https://claude.ai/artifact/PgSxEZkiHAdrJQpFFsnCC8": "/markets/",
}

def relink(text):
    for a, b in LINKS.items():
        text = text.replace(a, b)
    return text

def unwrap(doc):
    """Model pages are stored inside an artifact wrapper document: keep the inner document."""
    i = doc.find("<!DOCTYPE html>")
    if i < 0:
        return doc
    inner = doc[i:]
    j = inner.rfind("</html>")
    return inner[: j + len("</html>")] + "\n"

def wrap_scripts(page):
    """Each dashboard script runs in its own scope, as in the Data viewer."""
    def rep(m):
        attrs, body = m.group(1), m.group(2)
        if "src=" in attrs:
            return m.group(0)
        return f"<script{attrs}>(function(){{\n{body}\n}})();</script>"
    return re.sub(r"<script([^>]*)>(.*?)</script>", rep, page, flags=re.S)

os.makedirs(out, exist_ok=True)
datasets = json.load(open(ds_path))
page = open(page_path).read()
manifest = {k: v["source"]["name"] for k, v in datasets.items() if v.get("source", {}).get("kind") == "file"}

# data files
os.makedirs(f"{out}/markets/data", exist_ok=True)
missing = []
for k, name in manifest.items():
    src = os.path.join(data_dir, name)
    if not os.path.exists(src):
        missing.append(name)
        continue
    shutil.copyfile(src, f"{out}/markets/data/{name}")
if missing:
    sys.exit("missing data files: " + ", ".join(missing))

# sources list
def fmt_at(s):
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
        return d.strftime("%b %-d, %Y %H:%M UTC")
    except Exception:
        return s or ""

rows = []
for k, v in sorted(datasets.items(), key=lambda kv: kv[1].get("title", kv[0]).lower()):
    if k not in manifest:
        continue
    upd = (v.get("updated") or {}).get("at", "")
    rows.append(
        f'<li><b>{html.escape(v.get("title", k))}</b>'
        + (f' — {html.escape(v.get("description", ""))}' if v.get("description") else "")
        + (f' <span class="ss-upd">Updated {html.escape(fmt_at(upd))}</span>' if upd else "")
        + f' <a href="data/{html.escape(manifest[k])}">CSV</a></li>'
    )
sources = (
    '<details class="ss-sources" id="site-sources"><summary>Sources and data files</summary><ul>'
    + "".join(rows)
    + "</ul></details>"
)

build_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
shim = open(os.path.join(HERE, "dash-shim.js")).read()
css = open(os.path.join(HERE, "dash-site.css")).read()
title = html.escape(json.load(open(ds_path + ".meta")).get("title", "Markets dashboard")) if os.path.exists(ds_path + ".meta") else "US &amp; Israel Markets Dashboard"

markets = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<script src="/markets/d3.min.js"></script>
<style>{css}</style>
<script>window.DASH_SITE={{build:"{build_id}",files:{json.dumps(manifest)}}};</script>
<script>{shim}</script>
</head>
<body>
<header class="ss-bar"><a href="/" class="ss-home">← Home</a><a href="/models/il/">המודל השקלי</a><a href="/models/global/">המודל הדולרי</a></header>
<div id="dash-root">
{relink(wrap_scripts(page))}
</div>
<footer class="ss-foot">{sources}<p>For information only, not investment advice. Figures are end-of-day and may be revised.</p></footer>
<script>dash.__start();</script>
</body>
</html>
"""
open(f"{out}/markets/index.html", "w").write(markets)

for src, dst in ((il_path, "models/il"), (gl_path, "models/global")):
    os.makedirs(f"{out}/{dst}", exist_ok=True)
    open(f"{out}/{dst}/index.html", "w").write(relink(unwrap(open(src).read())))

shutil.copyfile(os.path.join(HERE, "home.html"), f"{out}/index.html")
shutil.copyfile(os.path.join(HERE, "d3.min.js"), f"{out}/markets/d3.min.js")
json.dump({"cleanUrls": True, "trailingSlash": True,
           "headers": [{"source": "/markets/data/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=300"}]}]},
          open(f"{out}/vercel.json", "w"), indent=2)
print("built", out, "files:", len(manifest))
