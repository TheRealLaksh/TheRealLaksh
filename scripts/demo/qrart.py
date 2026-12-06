"""QR Art demo video: https://qrart.lakshpradhwani.com  ->  assets/demos/qrart.mp4 + assets/demos/qrart.jpg

QR Art blends any picture into a QR code that still scans. It has six code types, a picture drop zone with a strength slider,
an automatic scan check with Auto-tune, six style presets with fine controls, three save formats, and it all runs in the browser
(nothing is uploaded). This is a plain product walkthrough of the live site, in real time, with a visible pointer.

Run (one recorder at a time, the lock is shared with the other demo sessions):
    python scripts/demo/qrart.py

STORYBOARD (captions are small, bottom left, so the live code and its "Scans" chip stay clear; about 2 s per short caption)

  0:00  Title card: "QR Art", "Blend any picture into a QR code that still scans", "Made in your browser. Nothing is uploaded."
  A  Overview      the home page, scroll to the editor: preview and scan chip on the right, four numbered steps on the left.
  B  1. Content    the six code types, one click each: Link (the one used later), Text, Wi-Fi, Contact, Email, Phone. Invented
                   details are typed; the code redraws on every key. No password is entered. Back on Link, the link is typed:
                   lakshpradhwani.com (the site adds https:// itself, and says where people who scan it will go).
  C  2. Picture    "Remove picture" gives a plain code; "Use the sample" blends the built-in sample; then "Choose a picture"
                   opens the file chooser and loads a graphic made for this video (a sun over waves, drawn with Pillow, no real
                   photo). Picture strength is dragged down to 0 (plain code), up to 100, and back to 78; the scan chip is
                   read each time. "Black and white picture" is ticked and unticked.
  D  Scan check    (inside F) with Frame set to None the code can become hard to scan; the chip says so and Auto-tune is pressed.
  E  3. Style      the six presets, one click each, about 2.5 s each: Soft, Bold, Mono, Ocean, Sunset, Forest.
  F  Fine tuning   Dot size, Dot outline, Contrast, Roundness sliders; Dot shape (Round, Soft, Square); Corner eyes (Rounded,
                   Circle, Square); Ink Solid then Gradient (a second colour appears; the native colour picker is not opened);
                   Frame Card, Stamp (a caption field appears, text typed), None, and back to Card. "Reset" returns to Soft.
  G  4. Save it    the three file types (PNG, PNG HD, SVG) are selected to show their notes. Download is NOT clicked, so nothing
                   is saved from this demo.
  H  How it works  the site's own explanation page: why a picture does not break the code (error correction, dots at the
                   centre of each square, solid corner squares) and what the scan check does. 
  End card: "qrart.lakshpradhwani.com", "Free, private, no sign-up" (the repo is private, so no repo address)

House rules: invented sample data only, Laksh's own public site as the link, the analytics banner is pre-declined through the
site's own local storage key (so it never covers the page), nothing downloaded or submitted.
"""
import math
import os
import sys
import tempfile
from io import BytesIO

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from demokit import Demo  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

URL = "https://qrart.lakshpradhwani.com"
LINK = "lakshpradhwani.com"
ART_NAME = "sun-and-waves.png"

CAPTION_CSS = """
#__demo_cap{left:96px;transform:translateY(8px);max-width:430px;text-align:left;bottom:30px}
#__demo_cap.on{transform:translateY(0)}
::-webkit-scrollbar{width:0;height:0}
"""
CAPTION_JS = ("(() => { const add = () => { const s = document.createElement('style'); s.textContent = %r; document.documentElement.appendChild(s); };"
              " if (document.documentElement) add(); else addEventListener('DOMContentLoaded', add); })();") % CAPTION_CSS


# ------------------------------------------------------------------------------------------------ the picture (made here)
def make_art(path, n=1000):
    """A sun with a halo over three waves: flat, bold colours that blend well into a QR code. Never a real photo."""
    s = 2
    w = n * s
    im = Image.new("RGB", (w, w))
    d = ImageDraw.Draw(im)
    top, bot = (252, 240, 222), (255, 214, 170)
    for y in range(w):
        t = y / (w - 1)
        d.line([(0, y), (w, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bot)))
    k = n / 1200 * s
    c = lambda v: int(v * k)
    for r, col in ((400, "#ffe08a"), (310, "#ff6a4d"), (190, "#ff8a5c")):
        d.ellipse([c(600 - r), c(500 - r), c(600 + r), c(500 + r)], fill=col)
    d.ellipse([c(130), c(430), c(290), c(590)], fill="#6f4cff")
    d.ellipse([c(920), c(300), c(1040), c(420)], fill="#ff9ec7")
    for col, y0, amp, ph in (("#1b7f95", 760, 55, 1.1), ("#29b3a8", 880, 50, 2.3), ("#17356f", 1000, 45, .4)):
        pts = [(c(x), c(y0 + amp * math.sin(x / 120 + ph) + 18 * math.sin(x / 47 + ph * 2))) for x in range(0, 1220, 10)]
        d.polygon(pts + [(w, w), (0, w)], fill=col)
    for x, y, r in ((250, 880, 14), (470, 820, 10), (700, 905, 12), (900, 850, 14), (1020, 960, 10), (360, 1000, 12)):
        d.ellipse([c(x - r), c(y - r), c(x + r), c(y + r)], fill="#fff4d6")
    im.resize((n, n), Image.LANCZOS).save(path, "PNG")


# ------------------------------------------------------------------------------------------------ helpers
def thumb_xy(d, sel, value):
    """Page position of a range input's handle at `value`."""
    bb = d.page.locator(sel).bounding_box()
    mn, mx = float(d.page.get_attribute(sel, "min")), float(d.page.get_attribute(sel, "max"))
    x = bb["x"] + 10 + (bb["width"] - 20) * (value - mn) / (mx - mn)
    return x, bb["y"] + bb["height"] / 2


def drag_slider(d, sel, v_from, v_to, secs=1.6):
    """Grab the handle where it is, glide to the new value and let go (a real mouse drag)."""
    d.move(thumb_xy(d, sel, v_from), 0.7)
    d.page.mouse.down()
    d.wait(0.15)
    steps = 45
    x0 = thumb_xy(d, sel, v_from)[0]
    x1, y1 = thumb_xy(d, sel, v_to)
    for i in range(1, steps + 1):
        t = i / steps
        t = t * t * (3 - 2 * t)
        d.page.mouse.move(x0 + (x1 - x0) * t, y1)
        d.page.wait_for_timeout(int(secs * 1000 / steps))
    d.pos = (x1, y1)
    d.wait(0.15)
    d.page.mouse.up()
    d.wait(0.5)


def bring(d, sel, top=110, secs=1.1):
    """Scroll so the element's top sits `top` px from the top of the window."""
    bb = d.page.locator(sel).first.bounding_box()
    dy = bb["y"] - top
    room = d.page.evaluate("document.documentElement.scrollHeight - innerHeight - scrollY")
    dy = min(dy, room - 2)          # never wheel past the end of the page (that leaves stale tiles in the screencast)
    if abs(dy) > 8:
        d.scroll(dy, secs)


def say(d, text, hold=2.4):
    d.caption(text)
    d.wait(hold)


def seg(d, group, value, hold=1.3):
    d.click(d.page.locator(f"#{group} button[data-v='{value}']"), after=hold)


def type_field(d, sel, text, clear=False, hold=1.2):
    d.type_into(d.page.locator(sel), text, clear=clear)
    d.wait(hold)


# ------------------------------------------------------------------------------------------------ the walkthrough
class QDemo(Demo):
    """Demo with a slightly brisker pointer (still easy to follow)."""

    def click(self, target, secs=0.6, after=0.3, **kw):
        super().click(target, secs, after, **kw)

    def move(self, target, secs=0.6):
        super().move(target, secs)


def run():
    import time
    art = os.path.join(tempfile.mkdtemp(prefix="qrart-art-"), ART_NAME)
    make_art(art)
    consent_off = {"cookies": [], "origins": [{"origin": URL, "localStorage": [{"name": "qrart.consent.v1", "value": "no"}]}]}
    with QDemo("qrart", URL, context_kwargs={"storage_state": consent_off}) as d:
        p = d.page
        t0 = time.time()
        mark = lambda name: print(f"  [{time.time() - t0:6.1f}s] {name}", flush=True)
        d.context.add_init_script(CAPTION_JS)
        p.evaluate(CAPTION_JS)
        types = p.locator("#types")

        d.title("QR Art", "Blend any picture into a QR code that still scans", "Made in your browser. Nothing is uploaded.", secs=3.0)

        mark("A overview")
        say(d, "QR Art: the whole tool is on one page", 2.2)
        d.scroll(140, 1.0)
        say(d, "The code redraws live on the right, with a scan check beside it", 2.8)

        mark("B content types")
        bring(d, "#h-content", 60, 0.9)
        d.caption("Step 1: what should the code say? Six types")
        d.wait(1.5)
        for name, field, text, cap in (
                ("Text", "#f-text", "Hello from QR Art", "Text: anything you want people to read"),
                ("Wi-Fi", "#f-ssid", "Studio Guest", "Wi-Fi: phones join the network when they scan"),
                ("Contact", "#f-first", "Ada", "Contact: phones offer to save a contact card"),
                ("Email", "#f-to", "hello@example.com", "Email: opens a ready-to-send message"),
                ("Phone", "#f-number", "+91 98765 43210", "Phone: dials the number")):
            d.caption(cap)
            d.click(types.get_by_text(name, exact=True))
            d.type_into(p.locator(field), text, per_char=0.045)
            if name == "Contact":
                d.type_into(p.locator("#f-last"), "Lovelace", per_char=0.045)
            d.wait(0.8)
        d.caption("Link: the most common one. We will use this")
        d.click(types.get_by_text("Link", exact=True))
        d.wait(1.0)
        d.type_into(p.locator("#f-url"), LINK, clear=True, per_char=0.05)
        d.caption("Type a link. https:// is added for you")
        d.wait(2.2)

        mark("C picture")
        bring(d, "#h-picture", 70, 1.0)
        d.caption("Step 2: pick a picture. First, none at all")
        d.click(p.locator("#clearImg"))
        d.wait(1.8)
        d.caption("An ordinary QR code, and it scans")
        d.wait(1.0)
        d.caption("The built-in sample, blended into the code")
        d.click(p.locator("#sample"))
        d.wait(1.8)
        d.caption("Choose your own picture. It stays on your device")
        with p.expect_file_chooser() as fc:
            d.click(p.locator("#drop"))
        fc.value.set_files(art)
        p.wait_for_function(f"document.getElementById('dropTitle').textContent === '{ART_NAME}'", timeout=8000)
        d.wait(2.0)
        bring(d, "#image", 190, 0.9)
        d.caption("Picture strength sets how much of the picture shows")
        d.wait(1.2)
        drag_slider(d, "#image", 78, 0, 1.4)
        d.caption("At 0 it is a plain code again")
        d.wait(1.3)
        drag_slider(d, "#image", 0, 100, 1.8)
        d.caption("At 100 the picture is strongest, and the check still reads it")
        d.wait(2.2)
        drag_slider(d, "#image", 100, 78, 1.2)
        d.caption("Black and white picture: a calmer look")
        d.click(p.locator("#gray"))
        d.wait(2.0)
        d.click(p.locator("#gray"))
        d.wait(0.6)

        mark("E styles")
        bring(d, "#h-style", 70, 1.0)
        d.caption("Step 3: choose a style. Six presets")
        d.wait(1.6)
        names = {"bold": "Bold: large dark dots", "mono": "Mono: black and white, square dots",
                 "ocean": "Ocean: deep blue ink with a gradient", "sunset": "Sunset: plum to rust gradient",
                 "forest": "Forest: green ink", "soft": "Soft: the default"}
        for key in ("bold", "mono", "ocean", "sunset", "forest", "soft"):
            d.caption(names[key])
            d.click(p.locator(f"#presets button[data-preset='{key}']"), after=0.2)
            d.wait(2.0)
        d.click(p.locator("#presets button[data-preset='ocean']"), after=0.3)

        mark("F fine tuning")
        bring(d, "#dot", 60, 0.9)
        d.caption("Every setting can be tuned by hand. Dot size: smaller dots show more picture")
        drag_slider(d, "#dot", 66, 40, 1.1)
        d.wait(1.3)
        d.caption("Dot outline: a light edge that helps scanners")
        drag_slider(d, "#halo", 14, 26, 1.0)
        d.wait(1.1)
        bring(d, "#contrast", 60, 0.8)
        d.caption("Contrast and roundness: how bold and how round the dots are")
        drag_slider(d, "#contrast", 52, 85, 1.0)
        drag_slider(d, "#round", 50, 95, 1.0)
        d.wait(1.2)
        bring(d, "#shape", 110, 0.9)
        d.caption("Dot shape and corner eyes: Round, Soft or Square, Rounded, Circle or Square")
        seg(d, "shape", "square", 0.9)
        seg(d, "shape", "soft", 0.8)
        seg(d, "eyes", "square", 0.9)
        seg(d, "eyes", "rounded", 1.0)
        bring(d, "#inkMode", 250, 0.9)
        d.caption("Ink: one colour, or a gradient between two")
        seg(d, "inkMode", "solid", 1.2)
        seg(d, "inkMode", "gradient", 1.4)
        bring(d, "#style", 300, 0.9)
        d.caption("Frame: a stamp with your own caption")
        seg(d, "style", "stamp", 0.7)
        d.type_into(p.locator("#caption"), "Scan me", per_char=0.06)
        d.wait(1.3)
        d.caption("Or a card, or no frame at all")
        seg(d, "style", "bare", 0.6)
        d.wait(1.2)
        mark("scan check / auto-tune")
        chip = p.inner_text("#status").strip()
        d.caption("The scan check says " + ("Hard to scan" if chip != "Scans" else "Scans") + ". Auto-tune fixes it for you"
                  if chip != "Scans" else "Auto-tune adjusts the settings until the scan check passes")
        d.wait(1.6)
        d.click(p.locator("#tune"), after=0.4)
        d.caption("Auto-tune lowered the picture strength a little, and it scans again")
        d.wait(3.0)
        bring(d, "#style", 300, 0.8)
        seg(d, "style", "card", 0.8)
        bring(d, "#h-style", 70, 0.9)
        d.caption("Reset puts the style back to Soft")
        d.click(p.locator("#resetStyle"), after=0.4)
        d.wait(2.0)

        mark("G save")
        bring(d, "#h-save", 90, 1.0)
        d.caption("Step 4: save it as a PNG, a high-resolution PNG, or an SVG for print")
        seg(d, "format", "png2", 1.6)
        seg(d, "format", "svg", 1.8)
        seg(d, "format", "png", 0.8)
        d.caption("Download saves to your device. Nothing is sent anywhere")
        d.wait(2.8)
        d.no_caption()

        mark("H how it works")
        d.scroll(-3000, 1.2)
        d.click(p.locator(".nav a", has_text="How it works"), after=0.5)
        p.wait_for_load_state("domcontentloaded")
        d.wait(1.0)
        d.caption("How it works: the site explains why a picture does not break the code")
        d.wait(2.4)
        d.scroll(420, 1.4)
        d.caption("Error correction lets a scanner read past the picture")
        d.wait(2.8)
        d.scroll(400, 1.4)
        d.caption("A software scan check runs after every change")
        d.wait(2.8)
        d.no_caption()
        mark("end")
        d.end("QR Art", "qrart.lakshpradhwani.com", "Free, private, no sign-up")


if __name__ == "__main__":
    run()
