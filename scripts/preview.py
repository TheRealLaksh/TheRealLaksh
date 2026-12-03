"""Render README.md through GitHub's own markdown API and wrap it in a GitHub-like profile page.

    python scripts/preview.py      # writes _profile.html at the repo root (local only, not committed)
    python -m http.server 8770      # then open http://localhost:8770/_profile.html
"""
import json
import os
import subprocess

ROOT = os.path.join(os.path.dirname(__file__), "..")
md = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
html = subprocess.run(["gh", "api", "-X", "POST", "/markdown", "--input", "-"], input=json.dumps({"text": md, "mode": "markdown", "context": "TheRealLaksh/TheRealLaksh"}),
                      capture_output=True, text=True, encoding="utf-8", check=True).stdout
page = f"""<!doctype html><html data-color-mode="dark" data-dark-theme="dark"><head><meta charset="utf-8"><title>TheRealLaksh (preview)</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown-dark.css">
<style>
body{{margin:0;background:#0d1117;color:#e6edf3;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
.bar{{height:64px;background:#010409;border-bottom:1px solid #30363d;display:flex;align-items:center;padding:0 24px;gap:12px;font-size:14px}}
.bar b{{font-weight:600}} .tag{{margin-left:auto;font-size:12px;color:#8b949e;border:1px solid #30363d;border-radius:20px;padding:4px 10px}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px 32px;display:flex;gap:24px}}
.side{{width:296px;flex:none}} .ava{{width:296px;height:296px;border-radius:50%;background:#161b22;border:1px solid #30363d}}
.side h1{{font-size:24px;margin:16px 0 0}} .side p{{color:#8b949e;font-size:20px;font-weight:300;margin:0}}
.main{{flex:1;min-width:0}} .box{{border:1px solid #30363d;border-radius:6px;padding:24px}}
.box .crumb{{font-size:12px;color:#8b949e;margin-bottom:12px;font-family:ui-monospace,monospace}}
.markdown-body{{background:transparent}}
@media (max-width:1012px){{.side{{display:none}} .wrap{{padding:16px}}}}
</style></head><body>
<div class="bar"><b>TheRealLaksh</b><span style="color:#8b949e">/ README.md</span><span class="tag">local preview, rendered by GitHub's markdown API</span></div>
<div class="wrap"><div class="side"><div class="ava"></div><h1>Laksh Pradhwani</h1><p>TheRealLaksh</p></div>
<div class="main"><div class="box"><div class="crumb">TheRealLaksh / README.md</div><article class="markdown-body">{html}</article></div></div></div>
</body></html>"""
open(os.path.join(ROOT, "_profile.html"), "w", encoding="utf-8").write(page)
print("wrote _profile.html")
