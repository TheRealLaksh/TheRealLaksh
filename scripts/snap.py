"""Freeze an animated SVG at given seconds and save a contact sheet (dev tool for previews).

    python scripts/snap.py assets/cine/credits.svg 0.3 1.2 2.8 5 6.7 9 out.png [width]
"""
import os
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

svg, times, out = sys.argv[1], [float(t) for t in sys.argv[2:-1] if t.replace(".", "").isdigit()], sys.argv[-1]
width = 1200
shots = []
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": width, "height": 1000})
    page.goto("file:///" + os.path.abspath(svg).replace("\\", "/"))
    page.wait_for_timeout(300)
    for t in times:
        page.evaluate("""t => { document.getAnimations().forEach(a => { a.pause(); a.currentTime = t * 1000; });
                         const s = document.documentElement; if (s.pauseAnimations) { s.pauseAnimations(); s.setCurrentTime(t); } }""", t)
        page.wait_for_timeout(60)
        f = f"{out}.{t}.png"
        page.locator("svg").first.screenshot(path=f)
        shots.append(f)
    b.close()
ims = [Image.open(f) for f in shots]
w = max(i.width for i in ims)
scale = min(1, 900 / w)
ims = [i.resize((int(i.width * scale), int(i.height * scale))) for i in ims]
sheet = Image.new("RGB", (ims[0].width, sum(i.height + 8 for i in ims)), "#444")
y = 0
for i in ims:
    sheet.paste(i, (0, y))
    y += i.height + 8
sheet.save(out)
for f in shots:
    os.remove(f)
print("saved", out)
