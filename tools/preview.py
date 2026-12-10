"""Build preview.html: README.md rendered by GitHub's markdown API, light then dark, at GitHub's width.

Generated parts are filled in for the preview only:
- the bonsai: the local run in profile/bonsai, if present
- isocalendar: metrics' own example image (labelled, not yours) until the workflow has run
- Lately and habits: tools/activity.py run on your real public events
Run: python tools/preview.py
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import activity  # noqa: E402

EXAMPLES = {
    "profile/metrics/isocalendar.svg": "https://cdn.jsdelivr.net/gh/lowlighter/metrics@examples/metrics.plugin.isocalendar.svg",
}


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


md = (ROOT / "README.md").read_text(encoding="utf-8")
os.environ.setdefault("GITHUB_TOKEN", gh("auth", "token").strip())  # local only: avoids the anonymous rate limit
md = re.sub(f"{activity.START}.*?{activity.END}", lambda _: f"{activity.START}\n{activity.render()}\n{activity.END}", md, flags=re.S)
body = gh("api", "markdown", "-f", f"text={md}", "-f", "mode=gfm", "-f", "context=rohan3412/rohan3412")
body = re.sub(r'https://github.com/rohan3412/rohan3412/(?:raw|blob)/[^/]+/', "", body)
for local, example in EXAMPLES.items():
    if not (ROOT / local).exists():
        body = re.sub(rf'(<a [^>]*>)?<img([^>]*)src="{re.escape(local)}"([^>]*)>(</a>)?',
                      rf'<figure class="ex"><img\2src="{example}"\3><figcaption>example from metrics, not yours yet</figcaption></figure>', body)


def themed(html, dark):
    def pick(m):
        block = m.group(0)
        src = re.search(r'srcset="([^"]+)"', block).group(1) if dark else re.search(r'<img[^>]*src="([^"]+)"', block).group(1)
        return re.sub(r'src="[^"]+"', f'src="{src}"', re.search(r"<img[^>]*>", block).group(0))
    return re.sub(r"<picture>.*?</picture>", pick, html, flags=re.S)


page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Profile README preview</title>
<style>
body{{margin:0;font:16px/1.5 -apple-system,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}}
.theme{{padding:32px 0}}.light{{background:#fff;color:#1f2328}}.dark{{background:#0d1117;color:#e6edf3}}
.box{{max-width:798px;margin:0 auto;padding:24px;border:1px solid #d1d9e0;border-radius:6px}}.dark .box{{border-color:#3d444d}}
.label{{max-width:848px;margin:0 auto 8px;font-size:12px;opacity:.6}}
a{{color:#0969da;text-decoration:none}}.dark a{{color:#4493f8}}
h3{{font-size:1.25em;margin:0 0 16px}}p,ul,ol{{margin:0 0 16px}}ul,ol{{padding-left:2em}}
code{{font-size:85%;padding:.2em .4em;border-radius:6px;background:rgba(129,139,152,.12)}}
img{{max-width:100%}}figure.ex{{margin:0 0 16px;outline:1px dashed rgba(128,128,128,.5)}}
figure.ex figcaption{{font-size:11px;opacity:.5;padding:2px 6px}}
</style></head><body>
<div class="theme light"><div class="label">light theme · GitHub README width</div><div class="box">{themed(body, False)}</div></div>
<div class="theme dark"><div class="label">dark theme</div><div class="box">{themed(body, True)}</div></div>
</body></html>"""
(ROOT / "preview.html").write_text(page, encoding="utf-8")
print(ROOT / "preview.html")
