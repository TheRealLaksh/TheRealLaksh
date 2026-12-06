"""PDFEdit product demo: a calm walkthrough of https://pdfedit.lakshpradhwani.com (repo TheRealLaksh/pdfedit).

Recorded 6 Dec 2026 with demokit on the live site, in real time, with real clicks. Nothing is uploaded or downloaded (the app works on
the device, and no Download button is ever pressed). Every document is invented: the app's own "Try a sample" page, and files made
below by make_assets() (a form, an invoice pack, a scanned page, a notice picture).

Run:   python scripts/demo/pdfedit.py                      -> assets/demos/pdfedit.mp4 + pdfedit.jpg
       python scripts/demo/pdfedit.py --only sample,form --out C:/some/scratch     (test a few chapters, no repo files touched)
Needs: playwright (chromium), pymupdf, Pillow, ffmpeg on PATH.

STORYBOARD (small plain captions, about 2 s each; 4 min 17 s in all, 1920x1080, no sound)
  0. Title card (3 s)                    "PDFEdit": edit the text of any PDF in your browser; free, no sign-in, never uploaded.
  1. Landing (10 s)                      Heading, "Processed on your device. Your file is never uploaded."
  2. Sample document (50 s)              "Try a sample"; retype the blue heading (font, size, colour kept); retype the Hindi line;
                                         Undo and Redo; Find and replace "April" -> "May".
  3. Mark-up tools (60 s)                Zoom out; Add text; Highlight; Draw freehand; Rectangle, Ellipse, Arrow; Whiteout;
                                         Redact (asks "Permanently remove everything under this area?", then removes it).
  4. Sign and picture (25 s)             Sign (type a name, place it on the line); Image tool places a small invented "PAID" stamp.
  5. Forms (25 s)                        More > Open another file (the app asks about unsaved changes: Discard); choose a PDF with
                                         form fields; fill name, list and tick box in the Forms panel.
  6. Pages, merge, stamps (40 s)         3-page order pack; Pages panel: turn right/left, move earlier; Add pages (merge a second PDF);
                                         Split options shown, not run; Watermark "DRAFT"; page numbers.
  7. Export options (15 s)               Download panel: reduce size, flatten, password protect; page images (PNG/JPEG, dpi), plain text.
                                         Shown only: no Download button is pressed.
  8. Scanned page (25 s)                 Choose an image-only PDF; "Recognise text on this page" (on the device); retype a line.
  9. Text inside a picture (30 s)        Close document, choose a PNG notice: the image editor finds 3 text areas; change one (font
                                         and background matched); hold the eye button to see the original.
 10. Closing card (3.5 s)                "pdfedit.lakshpradhwani.com" and the GitHub address.

Test takes: PDFEDIT_DEMO_DEV=1 skips the shared filming-slot lock and GPU flags (this site needs neither); a final take never sets it.
"""
import argparse
import os
import random
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from demokit import Demo, OUT_DIR  # noqa: E402

URL = "https://pdfedit.lakshpradhwani.com"

# ---------------------------------------------------------------------------------------------------------------- invented files
CERT_FONT = "Georgia,serif"


def _pack_page(title, rows, note):
    body = "".join(f"<tr><td>{a}</td><td class=r>{b}</td><td class=r>{c}</td></tr>" for a, b, c in rows)
    return (f"<section style='break-after:page;height:250mm'><div class=hd><b>Hillview Supplies</b><span>Order pack, sample</span></div>"
            f"<h2>{title}</h2><p class=m>{note}</p><table><tr><th>Item</th><th class=r>Qty</th><th class=r>Amount (Rs)</th></tr>{body}</table></section>")


PACK_HTML = """<html><head><meta charset="utf-8"><style>
@page{size:A4;margin:16mm}
body{font-family:'Segoe UI',Arial,sans-serif;color:#1d2433;font-size:12pt}
.hd{display:flex;justify-content:space-between;border-bottom:2px solid #1d2433;padding-bottom:3mm}
h2{font-size:24pt;margin:12mm 0 3mm}.m{color:#5b6577;margin:0 0 8mm}
table{border-collapse:collapse;width:100%}th{background:#eceef4;text-align:left}th,td{padding:3.4mm 3mm;border-bottom:1px solid #c9ceda}.r{text-align:right}
</style></head><body>""" + _pack_page("Invoice 1001, North Wing", [("Garden hose, 20 m", 2, "1,300.00"), ("Pruning shears", 4, "2,000.00"),
    ("Seed trays", 10, "950.00"), ("Total", "", "4,250.00")], "Prepared for the Riverside Garden Club. Invented sample data.") \
    + _pack_page("Invoice 1002, South Wing", [("Watering cans", 6, "1,800.00"), ("Gloves, pairs", 12, "1,440.00"), ("Plant labels", 50, "250.00"),
    ("Total", "", "3,490.00")], "Prepared for the Riverside Garden Club. Invented sample data.") \
    + _pack_page("Delivery note", [("Pallet A", 1, ""), ("Pallet B", 1, ""), ("Pallet C", 1, "")], "Leave at the garden gate. Invented sample data.") + "</body></html>"

EXTRA_HTML = """<html><head><meta charset="utf-8"><style>
@page{size:A4;margin:16mm}
body{font-family:'Segoe UI',Arial,sans-serif;color:#1d2433;font-size:12pt}
.hd{display:flex;justify-content:space-between;border-bottom:2px solid #1d2433;padding-bottom:3mm}
h2{font-size:24pt;margin:12mm 0 3mm}.m{color:#5b6577}
</style></head><body><div class=hd><b>Hillview Supplies</b><span>Order pack, sample</span></div><h2>Terms of delivery</h2>
<p class=m>Goods are delivered on weekdays between 9 am and 5 pm. Invented sample data.</p></body></html>"""

SCAN_HTML = """<html><head><meta charset="utf-8"><style>
body{margin:0;width:794px;height:1123px;background:#fbfaf5;font-family:'Times New Roman',serif;color:#222;position:relative}
.w{position:absolute;left:90px;right:90px;top:100px}h1{font-size:34px;margin:0 0 14px}p{font-size:21px;line-height:1.55;margin:0 0 6px}
.r{margin-top:34px;border-top:1px solid #444;padding-top:18px}
</style></head><body><div class=w><h1>Meeting Minutes, Garden Club</h1>
<p>Held on Saturday 12 April at the club house.</p><p>Present: Asha, Ben, Chitra and Dev (all invented).</p>
<div class=r><p>The committee agreed to open the new plots on 1 May.</p><p>Membership for the new year will cost Rs 1,200.</p>
<p>Compost will be delivered every second Monday.</p><p>Next meeting: Saturday 10 May at 10 am.</p></div></div></body></html>"""

NOTICE_HTML = """<html><head><meta charset="utf-8"><style>
body{margin:0;width:900px;height:560px;background:linear-gradient(135deg,#2f6b4f,#1f4d3a);font-family:'Segoe UI',Arial,sans-serif;color:#fff;
display:flex;flex-direction:column;justify-content:center;padding-left:70px;box-sizing:border-box}
h1{font-size:60px;margin:0 0 14px;font-weight:700}p{font-size:32px;margin:6px 0;color:#e7f1ea}
</style></head><body><h1>Garden Open Day</h1><p>Saturday 12 April, 10 am</p><p>Entry free for all members</p></body></html>"""


def make_assets(out):
    """Write the invented documents into `out`; returns {name: path}."""
    import pymupdf
    from PIL import Image, ImageChops, ImageFilter
    from playwright.sync_api import sync_playwright
    os.makedirs(out, exist_ok=True)
    P = lambda n: os.path.join(out, n)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chromium")
        p = b.new_context(viewport={"width": 794, "height": 1123}).new_page()
        p.set_content(PACK_HTML)
        p.pdf(path=P("order-pack.pdf"), format="A4", print_background=True, prefer_css_page_size=True)
        p.set_content(EXTRA_HTML)
        p.pdf(path=P("terms.pdf"), format="A4", print_background=True, prefer_css_page_size=True)
        p.set_content(SCAN_HTML)
        p.wait_for_timeout(300)
        p.screenshot(path=P("scan_raw.png"))
        p.set_viewport_size({"width": 900, "height": 560})
        p.set_content(NOTICE_HTML)
        p.wait_for_timeout(300)
        p.screenshot(path=P("notice.png"))
        b.close()
    # a small round "PAID" stamp, used with the Image tool
    st = Image.new("RGBA", (110, 110), (0, 0, 0, 0))
    from PIL import ImageDraw, ImageFont
    dr = ImageDraw.Draw(st)
    dr.ellipse((4, 4, 106, 106), outline=(31, 107, 79, 255), width=5)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 32)
    except OSError:
        f = ImageFont.load_default()
    dr.text((55, 55), "PAID", font=f, fill=(31, 107, 79, 255), anchor="mm")
    st.save(P("stamp.png"))
    # a scanned look: slight tilt, grain, soft focus; saved as a picture-only PDF
    img = Image.open(P("scan_raw.png")).convert("L").rotate(0.6, fillcolor=245, resample=Image.BICUBIC)
    img = ImageChops.add(img, Image.effect_noise(img.size, 14), scale=1, offset=-128).filter(ImageFilter.GaussianBlur(0.6))
    img.save(P("scan.jpg"), quality=78)
    doc = pymupdf.open()
    doc.new_page(width=595, height=842).insert_image(pymupdf.Rect(0, 0, 595, 842), filename=P("scan.jpg"))
    doc.save(P("scanned-minutes.pdf"))
    doc.close()
    # a fillable form
    doc = pymupdf.open()
    pg = doc.new_page(width=595, height=842)
    pg.insert_text((60, 90), "Plot application form", fontsize=24, fontname="helv")
    pg.insert_text((60, 118), "Riverside Garden Club. Invented sample form.", fontsize=11, fontname="helv", color=(.35, .38, .45))
    for y, t in ((176, "Full name"), (226, "Email"), (276, "Preferred plot"), (326, "Water connection"), (376, "Notes")):
        pg.insert_text((60, y), t, fontsize=12, fontname="helv")

    def widget(kind, rect, name, **kw):
        w = pymupdf.Widget()
        w.field_type, w.rect, w.field_name = kind, pymupdf.Rect(*rect), name
        w.border_color, w.fill_color, w.text_fontsize = (.55, .58, .66), (.93, .94, 1), 12
        for k, v in kw.items():
            setattr(w, k, v)
        pg.add_widget(w)
    widget(pymupdf.PDF_WIDGET_TYPE_TEXT, (210, 160, 520, 184), "Full name")
    widget(pymupdf.PDF_WIDGET_TYPE_TEXT, (210, 210, 520, 234), "Email")
    widget(pymupdf.PDF_WIDGET_TYPE_COMBOBOX, (210, 260, 520, 284), "Preferred plot", choice_values=["North bed", "South bed", "Orchard row", "Herb corner"])
    widget(pymupdf.PDF_WIDGET_TYPE_CHECKBOX, (210, 312, 228, 330), "Water connection")
    widget(pymupdf.PDF_WIDGET_TYPE_TEXT, (210, 360, 520, 440), "Notes", text_flags=pymupdf.PDF_TX_FIELD_IS_MULTILINE)
    doc.save(P("plot-form.pdf"))
    doc.close()
    return {n: P(n) for n in ("order-pack.pdf", "terms.pdf", "scanned-minutes.pdf", "plot-form.pdf", "notice.png", "stamp.png")}


# ---------------------------------------------------------------------------------------------------------------- helpers
class Ctx:
    def __init__(self, d, files):
        self.d, self.files, self.page = d, files, d.page

    # buttons
    def btn(self, name, exact=True):
        return self.page.get_by_role("button", name=name, exact=exact)

    def line(self, text):
        """The accessibility overlay over a text line of the page (real mouse click at its centre, as a person would)."""
        return self.page.get_by_role("button", name=re.compile(r"^Edit: " + re.escape(text)))

    def cap(self, text, hold=None):
        """Caption on screen for a readable moment (about 2 s), then gone, so it never covers what is being done."""
        self.d.caption(text)
        self.d.wait(hold if hold is not None else max(1.3, min(2.0, 0.8 + len(text) * 0.03)))
        self.d.no_caption()

    def say(self, text, min_secs=1.9):
        """A caption that stays on while the action it describes happens; the previous one is never cut short of min_secs."""
        left = getattr(self, "_say_until", 0) - time.time()
        if left > 0:
            self.d.wait(left)
        self.d.caption(text)
        self._say_until = time.time() + min_secs

    def hush(self):
        left = getattr(self, "_say_until", 0) - time.time()
        if left > 0:
            self.d.wait(left)
        self.d.no_caption()

    def box(self, loc):
        return loc.first.bounding_box(timeout=8000)

    def drag(self, p0, p1, secs=0.9, lead=0.8):
        d = self.d
        d.move(p0, lead)
        d.wait(0.15)
        self.page.mouse.down()
        d.move(p1, secs)
        self.page.mouse.up()
        d.wait(0.5)

    def freehand(self, pts, secs=0.35):
        d = self.d
        d.move(pts[0], 0.8)
        d.wait(0.15)
        self.page.mouse.down()
        for pt in pts[1:]:
            d.move(pt, secs)
        self.page.mouse.up()
        d.wait(0.5)

    def tool(self, label):
        self.d.click(self.btn(label), secs=0.7, after=0.6)

    def retype(self, line_text, new, lead=0.6):
        d = self.d
        d.click(self.line(line_text), after=0.5)
        d.press("Control+A", 0.3)
        d.type(new)
        d.wait(0.5)
        d.press("Enter", 1.0)

    def toast_gone(self, timeout=0):
        """Let a toast be read for a moment, then close it with its own x (they otherwise linger for several seconds)."""
        self.d.wait(1.3)
        x = self.page.get_by_role("button", name="Dismiss notice")
        if x.count():
            self.d.click(x.first, secs=0.4, after=0.25)

    def choose(self, key, wait_for=None, settle=2.0):
        """Click through the app's own file chooser (the chooser is answered with our invented file)."""
        with self.page.expect_file_chooser() as fc:
            self.d.click(self.btn("Choose file", exact=False), after=0.2)
        fc.value.set_files(self.files[key])
        if wait_for:
            self.page.wait_for_selector(wait_for, state="attached", timeout=30000)
        self.d.wait(settle)

    def more(self, item):
        self.d.click(self.btn("More"), after=0.5)
        self.d.click(self.page.get_by_text(item, exact=True), after=0.6)

    def open_other(self, key, wait_for=None, settle=2.0):
        """More menu > Open another file, answered with our invented file."""
        self.d.click(self.btn("More"), after=0.5)
        with self.page.expect_file_chooser() as fc:
            self.d.click(self.page.get_by_text("Open another file", exact=True), after=0.2)
        fc.value.set_files(self.files[key])
        self.d.wait(0.9)
        discard = self.page.get_by_role("button", name="Discard changes")
        if discard.count():                       # the app asks before it drops edits that were not downloaded
            self.d.wait(1.6)
            self.d.click(discard, after=0.5)
        if wait_for:
            self.page.wait_for_selector(wait_for, state="attached", timeout=40000)
        self.d.wait(settle)

    def close_document(self):
        """More > Close document; the app offers a draft on the landing page, which is deleted again (trash icon)."""
        self.more("Close document")
        self.d.wait(0.9)
        discard = self.page.get_by_role("button", name="Discard changes")
        if discard.count():
            self.d.wait(1.2)
            self.d.click(discard, after=0.8)
        self.d.wait(1.0)
        draft = self.page.get_by_role("button", name="Delete draft")
        if draft.count():
            self.d.click(draft, after=0.7)
            for label in ("Delete", "Delete draft", "Discard"):
                dlg = self.page.get_by_role("dialog")
                if dlg.count() and dlg.get_by_role("button", name=label, exact=True).count():
                    self.d.click(dlg.get_by_role("button", name=label, exact=True), after=0.6)
                    break
            self.toast_gone(6)

    def dismiss_notice(self):
        try:
            self.d.click(self.btn("Dismiss notice"), secs=0.6, after=0.3)
        except Exception:
            pass


# ---------------------------------------------------------------------------------------------------------------- chapters
def ch_landing(c):
    d = c.d
    d.title("PDFEdit", "Edit the text of any PDF in your browser.", "Free, no sign-in, and your file never leaves your device.")
    c.cap("Open a PDF or a photo, change its text, save it", 2.2)
    d.move(c.page.get_by_text("Processed on your device. Your file is never uploaded."), 1.0)
    c.cap("Everything runs on your device. Nothing is uploaded.", 2.4)
    c.cap("Open, retype any line, then save or share", 2.0)


def ch_sample(c):
    d = c.d
    c.say("Try a sample: a made-up receipt with a form, in four scripts")
    d.click(c.btn("Try a sample", exact=False), after=0.2)
    c.page.wait_for_selector("button:has-text('Edit: Riverside Garden Club')", state="attached", timeout=30000)
    d.wait(1.7)
    c.dismiss_notice()
    c.say("Tap a line and retype it: font, size and colour are kept")
    c.retype("Tap this line", "Welcome back to the garden")
    d.wait(1.2)
    # Hindi, already on the page: the Devanagari line is retyped and shaped properly
    c.line("यह पंक्ति").first.scroll_into_view_if_needed()
    d.wait(0.4)
    c.say("Hindi, Arabic, Tamil and other scripts are shaped correctly")
    c.retype("यह पंक्ति", "यह रसीद अलेक्स सैंपल के लिए है")
    c.toast_gone(6)
    d.wait(0.7)
    c.say("Undo and redo every step")
    d.click(c.btn("Undo"), after=0.7)
    d.click(c.btn("Redo"), after=1.0)
    # find and replace
    c.say("Find and replace across the document")
    d.click(c.btn("Find and replace"), after=0.4)
    d.click(c.page.get_by_placeholder("Find…"), after=0.3)
    d.type("April")
    d.wait(0.5)
    d.click(c.page.get_by_placeholder("Replace with…"), after=0.3)
    d.type("May")
    d.wait(0.4)
    d.click(c.btn("All"), after=1.1)
    c.toast_gone(6)
    d.click(c.btn("Close panel"), after=0.4)
    c.hush()

def _scroll_top(c, y=0):
    c.page.evaluate("y => { const e = document.querySelector('.pv-scroll'); if (e) e.scrollTop = y; }", y)
    c.d.wait(0.5)


def ch_tools(c):
    d, P = c.d, c.page
    _scroll_top(c, 0)
    c.say("Zoom in and out to see the whole page")
    d.click(c.btn("Zoom out"), after=0.6)
    d.click(c.btn("Zoom out"), after=0.8)
    names = {"sub": "Spring membership", "thank": "Thank you for renewing", "bring": "Bring your own", "amt900": "900.00",
             "tot": "Total paid", "totamt": "2,640.00", "a1200": "1,200.00", "hindi": "यह रसीद", "head": "Welcome back"}
    B = {}
    for k, t in names.items():
        try:
            B[k] = c.box(c.line(t))
        except Exception as e:
            print("  [pdfedit] no line", k, str(e)[:60], file=sys.stderr)
    # add text
    c.say("Add your own text, with a font, size and colour")
    c.tool("Add text")
    s = B["sub"]
    d.click((s["x"] + s["width"] + 70, s["y"] + s["height"] / 2), after=0.5)
    d.type("Paid in full")
    d.wait(0.7)
    d.click(c.btn("Done"), secs=0.5, after=0.6)
    # highlight
    c.say("Highlight a line")
    c.tool("Highlight")
    t = B["thank"]
    c.drag((t["x"] - 2, t["y"] + t["height"] / 2), (t["x"] + t["width"] + 2, t["y"] + t["height"] / 2), 0.7)
    d.wait(0.6)
    # draw
    c.say("Draw freehand")
    c.tool("Draw")
    h = B["head"]
    y = h["y"] + h["height"] + 4
    xs = [h["x"] + i * (h["width"] / 8) for i in range(9)]
    c.freehand([(x, y + (5 if i % 2 else -3)) for i, x in enumerate(xs)], 0.1)
    d.wait(0.7)
    # shapes
    c.say("Rectangles, ellipses, lines and arrows")
    c.tool("Rectangle")
    t, ta = B["tot"], B["totamt"]
    c.drag((t["x"] - 10, t["y"] - 8), (ta["x"] + ta["width"] + 10, ta["y"] + ta["height"] + 8), 0.7)
    d.wait(0.5)
    c.tool("Ellipse")
    a = B["amt900"]
    c.drag((a["x"] - 16, a["y"] - 9), (a["x"] + a["width"] + 16, a["y"] + a["height"] + 9), 0.6)
    c.tool("Arrow")
    hi = B["hindi"]
    c.drag((hi["x"] + hi["width"] + 140, hi["y"] - 34), (hi["x"] + hi["width"] + 10, hi["y"] + hi["height"] / 2), 0.6)
    d.wait(0.7)
    # whiteout
    c.say("Whiteout covers anything on the page")
    c.tool("Whiteout")
    b = B["bring"]
    c.drag((b["x"] + b["width"] - 95, b["y"] - 1), (b["x"] + b["width"] + 4, b["y"] + b["height"] + 1), 0.6)
    d.wait(0.8)
    # redact
    c.say("Redact removes what is underneath for good")
    c.tool("Redact")
    a = B["a1200"]
    c.drag((a["x"] - 5, a["y"] - 3), (a["x"] + a["width"] + 5, a["y"] + a["height"] + 3), 0.6)
    d.wait(0.7)
    d.click(P.locator("button:has-text('Redact')").last, secs=0.5, after=1.1)
    d.click(c.btn("Done"), secs=0.5, after=0.4)
    c.hush()

def ch_sign(c):
    d, P = c.d, c.page
    _scroll_top(c, 5000)
    c.tool("Edit text")
    try:
        sig = c.box(c.line("Signature (use Sign"))
    except Exception:
        sig = {"x": 300, "y": 400, "width": 300, "height": 20}
    c.cap("Sign: type, draw or upload a signature")
    c.tool("Sign")
    d.click(c.btn("Type"), secs=0.5, after=0.4)
    d.click(P.locator("input.sh-input:not(.sh-page-input)").first, after=0.3)
    d.type("Alex Sample")
    d.wait(0.9)
    d.click(c.btn("Use signature", exact=False), after=0.6)
    d.click((sig["x"] + 110, sig["y"] - 38), after=1.3)
    c.cap("Add a picture too")
    try:
        c.tool("Edit text")
        foot = c.box(c.line("A made-up document"))
        with P.expect_file_chooser(timeout=8000) as fc:
            c.tool("Image")
        fc.value.set_files(c.files["stamp.png"])
        d.wait(0.7)
        d.click((foot["x"] + 520, foot["y"] - 90), after=1.4)
    except Exception as e:
        print("  [pdfedit] image step skipped:", repr(e)[:120], file=sys.stderr)
    d.click(c.btn("Select"), secs=0.5, after=0.4)


def ch_form(c):
    d, P = c.d, c.page
    c.say("Open another file: choose a PDF")
    c.open_other("plot-form.pdf", wait_for="button:has-text('Edit: Plot application form')")
    c.dismiss_notice()
    c.say("Forms are filled in a simple panel")
    d.click(c.btn("Forms"), after=0.7)
    ins = P.locator("input.sh-input:not(.sh-page-input)")
    d.click(ins.nth(0), after=0.3)
    d.type("Alex Sample")
    sel = P.locator("select").first
    d.move(sel, 0.8)
    sel.select_option(label="Orchard row")
    d.wait(0.5)
    d.click(P.locator("input[type=checkbox]").first, after=0.6)
    d.wait(1.2)
    d.click(c.btn("Close panel"), after=0.4)
    c.hush()

def ch_pages(c):
    d, P = c.d, c.page
    c.say("A three-page order pack")
    c.open_other("order-pack.pdf", wait_for="button:has-text('Edit: Invoice 1001')")
    c.say("Pages: turn and reorder")
    d.click(c.btn("Pages"), after=0.7)
    d.click(P.get_by_role("button", name="Page 2", exact=True), after=0.5)
    d.click(c.btn("Turn right"), after=0.9)
    d.click(c.btn("Turn left"), after=0.5)
    d.click(c.btn("Earlier"), after=0.7)
    c.say("Add pages from another PDF to merge files")
    d.click(c.btn("Add pages"), after=0.6)
    with P.expect_file_chooser() as fc:
        d.click(P.get_by_role("button", name="PDF", exact=True), after=0.2)
    fc.value.set_files(c.files["terms.pdf"])
    d.wait(1.4)
    c.say("Split into separate files (shown, not run)")
    d.click(c.btn("Split"), after=1.3)
    d.click(c.btn("Split"), after=0.5)
    d.click(c.btn("Close panel"), after=0.4)
    # watermark and numbers
    c.say("Watermarks and page numbers")
    c.more("Watermark and numbers")
    d.click(P.get_by_placeholder("Draft", exact=False), after=0.3)
    d.type("DRAFT")
    d.wait(0.4)
    d.click(c.btn("Add watermark"), after=1.1)
    d.click(c.btn("Page numbers"), after=0.7)
    d.click(P.get_by_role("button", name=re.compile(r"^Add page numbers", re.I)).last, after=1.1)
    d.wait(0.4)
    d.click(c.btn("Close panel"), after=0.4)
    c.hush()

def ch_export(c):
    d, P = c.d, c.page
    c.say("Export options: smaller file, flatten, password (not downloaded)")
    d.click(c.btn("Download options"), after=0.8)
    d.click(P.get_by_label("Flatten", exact=False).first, secs=0.5, after=0.6)
    d.click(P.get_by_label("Protect with a password", exact=False).first, secs=0.5, after=1.1)
    c.say("Or save the pages as images, or just the text")
    d.click(c.btn("JPEG"), secs=0.5, after=0.5)
    d.scroll(400, 0.8, at=(1100, 400))
    d.wait(0.9)
    d.click(c.btn("Close panel"), after=0.4)
    c.hush()

def ch_scan(c):
    d, P = c.d, c.page
    c.say("A scanned page is just a picture")
    c.open_other("scanned-minutes.pdf", wait_for="button:has-text('Recognise text on this page')")
    d.wait(1.2)
    c.say("Recognise text reads it on your device")
    d.click(c.btn("Recognise text on this page", exact=False), after=0.5)
    P.wait_for_selector("button:has-text('Edit: Membership for the new year')", state="attached", timeout=60000)
    d.wait(1.6)
    c.say("Now its lines can be retyped like any other")
    c.retype("Membership for the new year", "Membership for the new year will cost Rs 1,500.")
    d.wait(1.4)
    c.hush()

def ch_image(c):
    d, P = c.d, c.page
    c.say("Photos and screenshots too: choose a picture")
    c.close_document()
    c.choose("notice.png", wait_for="text=pieces of text found")
    d.wait(1.2)
    c.say("Text inside a picture is found; edit it and the font is matched")
    d.click(P.get_by_role("button", name="Saturday 12 April, 10 am", exact=True), after=1.4)
    d.click(P.get_by_label("New text (changes the picture)"), after=0.3)
    d.press("Control+A", 0.3)
    d.type("Sunday 13 April, 11 am")
    d.wait(1.0)
    d.click(c.btn("Done"), after=1.4)
    c.say("Hold the eye button to compare with the original")
    eye = c.btn("Hold to see the original", exact=False)
    d.move(eye, 0.8)
    P.mouse.down()
    d.wait(1.2)
    P.mouse.up()
    d.wait(0.9)
    c.hush()

CHAPTERS = {
    "landing": ch_landing,
    "sample": ch_sample,
    "tools": ch_tools,
    "sign": ch_sign,
    "form": ch_form,
    "pages": ch_pages,
    "export": ch_export,
    "scan": ch_scan,
    "image": ch_image,
}


T0 = time.time()


def run(only=None, out=None):
    files = make_assets(os.path.join(tempfile.gettempdir(), "pdfedit-demo-files"))
    names = only or list(CHAPTERS)
    dev = bool(os.environ.get("PDFEDIT_DEMO_DEV"))      # test takes: no filming-slot lock, no GPU flags (this site needs neither)
    if dev:
        import contextlib
        import demokit
        demokit.gpu_lock = lambda: contextlib.nullcontext()
    with Demo("pdfedit", URL, out_dir=out or OUT_DIR, gpu=not dev) as d:
        _click, _type = d.click, d.type
        d.click = lambda t, secs=0.4, after=0.25, **kw: _click(t, secs, after, **kw)      # slightly brisker than demokit's defaults
        d.type = lambda text, per_char=0.055: _type(text, per_char)
        c = Ctx(d, files)
        for n in names:
            print("  [pdfedit] chapter", n, f"(t={time.time() - T0:.0f}s)", flush=True)
            try:
                CHAPTERS[n](c)
            except Exception as e:
                print("  [pdfedit] chapter failed:", n, repr(e)[:300], flush=True)
                try:
                    d.page.screenshot(path=os.path.join(out or tempfile.gettempdir(), f"fail-{n}.png"))
                except Exception:
                    pass
                if not dev:
                    raise
        d.end("pdfedit.lakshpradhwani.com", "github.com/TheRealLaksh/pdfedit")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated chapter keys")
    ap.add_argument("--out", help="output folder (default assets/demos)")
    a = ap.parse_args()
    run(a.only.split(",") if a.only else None, a.out)
