"""PDFEdit card, filmed 6 Dec 2026 (replaces Vaultara). One continuous take on the live app at https://pdfedit.lakshpradhwani.com.

Story: open -> retype a name -> retype a Hindi line -> undo both -> close.
  1. The landing page ("Edit the text in any PDF", "Processed on your device") and a click on Choose file.
  2. A made-up certificate (generated below, "Alex Sample", Sample document, not real) opens. A click on Zoom out.
  3. Tap the name, retype it key by key: the new letters keep the page's own serif font.
  4. The page scrolls to the Hindi line; it is retyped (Devanagari is shaped properly). The app's own note says which font it used.
  5. Two clicks on Undo bring the original text back, then Close document and the app's "Continue where you left off" banner is
     discarded (trash icon), so the take ends on the same landing page it began on and the loop has no jump.

Private: the PDF is made here, with Chromium's print-to-PDF, from invented text; nothing real is opened, uploaded, downloaded or
exported (Download is never touched, and the app processes files on the device anyway).

Pacing: like shots/resumedeck.py. Typing, scroll and the virtual camera are script-driven per frame; every captured frame gets a fixed
real-time budget (BUDGET) and CSS animation is slowed with CDP Animation.setPlaybackRate, so the app's own motion plays at film speed.
"""
import math
import os
import sys
import tempfile
import time
from io import BytesIO

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from resumedeck import make_camera  # noqa: E402  (pchip camera keyframes, shared)

URL = "https://pdfedit.lakshpradhwani.com"
TITLE = "PDFEdit"
DESC = "Retype the text of any PDF, in any script, in your browser. It keeps the font. Nothing is uploaded."
PREP = None

FPS = 12
DISSOLVE = 5
BUDGET = 0.34
OUT_W, OUT_H = 1424, 800
VW, VH = 1280, 720

NEW_NAME = "Anita Sharma"                      # only letters the certificate's own Georgia subset already has
NEW_HINDI = "यह प्रमाणपत्र अनीता शर्मा को दिया जाता है"

W_POSE = (1.0, 0, 0)
HERO = (1.45, 250, 70)                         # landing card: heading, buttons, "never uploaded"
N_POSE = (1.6, 263, 185)                       # the name line and its toolbar
H_POSE = (1.6, 260, 140)                       # the Hindi line, name above it; stops above the toast at the bottom left

HTML = """<html><head><meta charset="utf-8"><style>
@page{size:A4;margin:0}
html,body{margin:0;overflow:hidden}body{width:210mm;height:296mm;font-family:Georgia,serif;color:#1d2433;background:#fffdf8}
.f{margin:14mm;border:2px solid #1d2433;height:calc(296mm - 28mm - 6px);text-align:center;position:relative}
.f2{margin:3mm;border:1px solid #9aa3b5;height:calc(100% - 6mm - 2px);padding-top:34mm}
h1{font-size:33pt;margin:0 0 6mm;letter-spacing:1px}
.s{font-size:15pt;color:#5b6577;margin:4mm 0}
.n{font-size:34pt;margin:10mm 0 4mm}
.h{font-family:'Nirmala UI',sans-serif;font-size:20pt;margin:10mm 0}
.c{font-size:18pt;margin:6mm 0}
.d{position:absolute;bottom:22mm;left:0;right:0;font-size:12pt;color:#5b6577}
</style></head><body><div class="f"><div class="f2">
<h1>Certificate of Completion</h1>
<div class="s">This certificate is proudly presented to</div>
<div class="n">Alex Sample</div>
<div class="c">for completing Introduction to Design</div>
<div class="h">यह प्रमाणपत्र अलेक्स सैंपल को दिया जाता है</div>
<div class="d">Issued 6 December 2026 &nbsp;&middot;&nbsp; Sample document, not real</div>
</div></div></body></html>"""


def make_pdf(page):
    path = os.path.join(tempfile.gettempdir(), "pdfedit-sample-certificate.pdf")
    ctx = page.context.browser.new_context()
    try:
        p = ctx.new_page()
        p.set_content(HTML)
        p.pdf(path=path, format="A4", print_background=True, prefer_css_page_size=True)
    finally:
        ctx.close()
    return path


def crop(img, pose):
    z, x0, y0 = pose
    s = img.size[0] / VW
    w, h = VW / z, VH / z
    x0 = min(max(x0, 0), VW - w)
    y0 = min(max(y0, 0), VH - h)
    return img.resize((OUT_W, OUT_H), Image.LANCZOS, box=(x0 * s, y0 * s, (x0 + w) * s, (y0 + h) * s))


def film(page):
    pdf = make_pdf(page)
    cdp = page.context.new_cdp_session(page)
    cdp.send("Animation.enable")
    rate = round((1 / FPS) / BUDGET, 4)
    cdp.send("Animation.setPlaybackRate", {"playbackRate": rate})
    pauses = []

    def center(loc):
        bb = loc.first.bounding_box(timeout=4000)
        return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2

    def hover(loc):
        return lambda: page.mouse.move(*center(loc))

    def click(loc):
        return lambda: page.mouse.click(*center(loc))

    def press(key):
        return lambda: page.keyboard.press(key)

    def insert(s):
        return lambda: page.keyboard.insert_text(s)

    def scroll_to(y):
        return lambda: page.evaluate(f"() => {{ const e = document.querySelector('.pv-scroll'); if (e) e.scrollTop = {y:.0f}; }}")

    def timed(fn):
        def go():
            t = time.perf_counter()
            fn()
            pauses.append(time.perf_counter() - t)
        return go

    def open_file():
        with page.expect_file_chooser() as fc:
            page.get_by_role("button", name="Choose file").click()
        fc.value.set_files(pdf)
        page.wait_for_selector("button:has-text('Edit: Alex Sample')", state="attached", timeout=30000)
        page.wait_for_timeout(1800)

    def toast_gone():
        try:
            page.wait_for_function("() => !/saved draft was deleted|Some letters are not/.test(document.body.innerText)", timeout=12000)
        except Exception:
            page.wait_for_timeout(5000)

    def discard_banner():
        page.get_by_role("button", name="Delete draft").click(timeout=3000)
        page.wait_for_timeout(600)
        for label in ("Delete", "Delete draft", "Discard", "Remove", "Yes"):   # in case the app asks to confirm
            try:
                dlg = page.get_by_role("dialog")
                if dlg.count():
                    dlg.get_by_role("button", name=label, exact=True).click(timeout=800)
                    break
            except Exception:
                pass

    choose = page.get_by_role("button", name="Choose file")
    zoom_out = page.get_by_role("button", name="Zoom out", exact=True)
    name_line = page.get_by_role("button", name="Edit: Alex Sample")
    hindi_line = page.get_by_role("button", name="Edit: यह")
    undo = page.get_by_role("button", name="Undo", exact=True)
    close = page.get_by_role("button", name="Close document")

    acts = {}
    f = 0

    def do(*fns, at=None):
        acts.setdefault(f if at is None else at, []).extend(fns)

    f = 11; do(hover(choose))
    f = 13; do(timed(open_file))                       # the certificate opens (unfilmed load time is not film time)
    f = 18; do(hover(zoom_out))
    f = 20; do(click(zoom_out))
    f = 25; do(hover(name_line))
    f = 26; do(click(name_line))
    f = 27; do(press("Control+A"))
    chunks = ["A", "ni", "ta", " S", "ha", "rm", "a"]
    for c in chunks:
        f += 1; do(insert(c))
    f += 2; do(press("Enter"))                         # commit: the new name sits in the page
    f += 6                                             # hold
    t_scroll = f
    for i in range(1, 8):                              # bring the Hindi line up (eased, script driven)
        e = i / 7
        e = e * e * (3 - 2 * e)
        f += 1; do(scroll_to(154 * e))
    f += 3; do(hover(hindi_line))
    f += 1; do(click(hindi_line))
    f += 1; do(press("Control+A"))
    step = 3
    for i in range(0, len(NEW_HINDI), step):
        f += 1; do(insert(NEW_HINDI[i:i + step]))
    f += 2; do(press("Enter"))
    f += 9                                             # hold on the result (the toast is below the frame)
    t_back = f
    do(timed(toast_gone))                              # wait out the app's own toast, then pull the camera back
    f += 9; do(hover(undo))
    f += 2; do(click(undo))                            # Hindi back
    f += 6; do(click(undo))                            # name back
    f += 6; do(hover(close))
    f += 2; do(click(close))                           # app asks nothing; "Continue where you left off" appears
    f += 4; do(hover(page.get_by_role("button", name="Delete draft")))
    f += 3; do(timed(discard_banner))                  # the app's own trash icon: the file is not kept on this device
    f += 3; do(timed(toast_gone))                      # the "draft was deleted" note must be gone before the loop closes
    f += 1; do(lambda: page.mouse.move(2, 2))
    f += 5
    total = f + 1

    camera = make_camera([
        (0, W_POSE), (2, W_POSE), (9, HERO), (13, HERO), (18, W_POSE), (22, W_POSE), (26, N_POSE),
        (t_scroll, N_POSE), (t_scroll + 8, H_POSE), (t_back, H_POSE), (t_back + 9, W_POSE), (total - 1, W_POSE),
    ])

    grab = lambda: Image.open(BytesIO(page.screenshot(type="jpeg", quality=94))).convert("RGB")
    paint = lambda: page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    out, stamps, gaps = [], [], []
    t0 = time.perf_counter()
    for k in range(total):
        t_frame = time.perf_counter()
        n_pause = len(pauses)
        for fn in acts.get(k, []):
            try:
                fn()
            except Exception as e:
                print(f"  [pdfedit] frame {k}: action failed: {str(e)[:200]}", file=sys.stderr)
        paint()
        img = grab()
        stamps.append(time.perf_counter())
        out.append(crop(img, camera(k)))
        if len(stamps) > 1:
            gap = stamps[-1] - stamps[-2] - sum(pauses[n_pause:])
            gaps.append(gap)
            cdp.send("Animation.setPlaybackRate", {"playbackRate": round((1 / FPS) / max(BUDGET, gap), 4)})
        left = t_frame + sum(pauses[n_pause:]) + BUDGET - time.perf_counter()
        if left > 0:
            time.sleep(left)
    print(f"  [pdfedit] {total} frames in {time.perf_counter() - t0:.1f}s (unfilmed waits {sum(pauses):.1f}s), "
          f"slow frames {[(i + 1, round(g * 1000)) for i, g in enumerate(gaps) if g > BUDGET * 1.4]}", file=sys.stderr)

    # the take ends on the landing page it began on; the last frames melt into the first one
    first = out[0]
    for j in range(DISSOLVE + 1):
        i = len(out) - DISSOLVE - 1 + j
        out[i] = Image.blend(out[i], first, (j + 1) / (DISSOLVE + 2))
    return out
