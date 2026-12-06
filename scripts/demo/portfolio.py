"""Portfolio demo (lakshpradhwani.com): a calm walkthrough of the whole live site, recorded with demokit.

    python scripts/demo/portfolio.py            -> assets/demos/portfolio.mp4 + portfolio.jpg
    python scripts/demo/portfolio.py --out DIR  -> same files in DIR (rehearsal takes)

STORYBOARD (real site, real clicks, real time; the page is the night valley because localStorage world-theme is set before load;
the visit counter request is blocked so filming does not inflate the visitor count; nothing is submitted, bought or downloaded;
no WhatsApp, e-mail, music, resume or "Visit site" links are clicked; about 6 minutes)

  0  Title card                      "Portfolio" / "A personal website you explore by scrolling" / stack line.
  1  The valley (home, night)        Hero scene with the plane banner, boats and lit windows. Click the ShiftsDeal label: the place
                                     card opens (role, what was built, what is next); close it. Click the Day button: the same valley
                                     by day. Switch back to Night.
  2  Fly in and the story            Scroll: the camera flies into the valley, a hill wipes up into "How I got here" with its sticky
                                     notes, then the journey title.
  3  The journey                     A pinned train scene, seven stops 2019 to 2026. At each stop the number card flips into the
                                     story card (the caption names the stop, shown once the card has finished flipping in); the
                                     progress pill at the bottom fills as the train moves. Stop 4 (internships) is passed without
                                     holding on its card, because that card lists the places he interned at.
  4  Work: the project crate         "Things I built": the box of six project cards. Open Helios (popup with year, role, status, stack
                                     and the live site / code buttons), step to the next project (CaliBridge), close. Filters: Live
                                     sites, Open source, All.
  5  Packages                        "Websites that work for your business": the three price cards slide past (from 30,000 / 55,000 /
                                     75,000 rupees, read from the page).
  6  The rest of the home page       The ResumeDeck section, "Everything I know, unwrapped" (the stack gift box opens), the work
                                     process path, the "Calm hands, busy head" board, and the contact keys.
  7  Ask Laksh's AI                  Open the chat, send the first suggestion ("What has Laksh built?"), read the answer with its
                                     project cards, then type a second question ("How much does a website cost?") and read the answer.
  8  Back to the packages, /hire     Nav "Work", then the link "See every package and what is included": the moonlit hire page,
                                     the three priced packages with what each includes, recent work, the FAQ (one question opened),
                                     the "Have a project in mind?" card. WhatsApp and e-mail are not clicked.
  9  Closing card                    lakshpradhwani.com.

Pacing: a short caption stays about 2.5 to 4 s; each state is held long enough to read.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import time  # noqa: E402
from demokit import Demo, OUT_DIR, _ease  # noqa: E402

URL = "https://lakshpradhwani.com"
STORAGE = {"cookies": [], "origins": [{"origin": URL, "localStorage": [{"name": "world-theme", "value": "night"}]}]}

WHEEL_GAIN = 0.889   # the page moves about 89 percent of the wheel distance (measured), so ask for a bit more

# scroll positions on the 1280x720 layout (found by scouting; the journey is one pinned scene, about 2000 px per stop)
STOP_START = [3600, 5600, 7600, 9600, 11600, 13700, 15700]
STOP_TITLES = ["Coimbatore", "Back to Varanasi", "On the range", "Internship season", "Building in public", "Masters' Union", "ShiftsDeal and Bestow"]
STOPS = [
    "Stop 1 of 7  |  2019  |  Coimbatore",
    "Stop 2 of 7  |  2024  |  Back to Varanasi",
    "Stop 3 of 7  |  2024 to 2025  |  On the range",
    "Stop 4 of 7  |  2025  |  Internship season",
    "Stop 5 of 7  |  December 2025  |  Building in public",
    "Stop 6 of 7  |  January 2026  |  Masters' Union",
    "Stop 7 of 7  |  August 2026  |  ShiftsDeal and Bestow",
]


class PDemo(Demo):
    """Demo with time-based pointer and scroll motion. The site is heavy (full-screen painted scenes at 1.5x), so every wheel or mouse
    event takes tens of milliseconds; the step-counted loops in demokit then run several times longer than asked. Here the motion is
    driven by the clock, so `secs` means seconds. Targets are measured only once the element has stopped moving (smooth scrolling)."""

    def _target(self, t):
        if isinstance(t, tuple):
            return t
        bb = None
        for _ in range(20):
            nb = t.first.bounding_box(timeout=8000)
            if bb and abs(nb["x"] - bb["x"]) < 1 and abs(nb["y"] - bb["y"]) < 1:
                break
            bb = nb
            self.page.wait_for_timeout(180)
        return nb["x"] + nb["width"] / 2, nb["y"] + nb["height"] / 2

    def move(self, target, secs=0.8):
        x1, y1 = self._target(target)
        x0, y0 = self.pos
        cx, cy = (x0 + x1) / 2 + (y1 - y0) * .08, (y0 + y1) / 2 - (x1 - x0) * .08
        t0 = time.time()
        while True:
            f = min(1.0, (time.time() - t0) / secs)
            t = _ease(f)
            self.page.mouse.move((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1)
            if f >= 1.0:
                break
            self.page.wait_for_timeout(8)
        self.pos = (x1, y1)

    def click(self, target, secs=0.8, after=0.5, **kw):
        self.move(target, secs)
        if not isinstance(target, tuple):  # the page may have settled while the pointer travelled: re-aim before pressing
            x, y = self._target(target)
            if abs(x - self.pos[0]) + abs(y - self.pos[1]) > 3:
                self.move((x, y), 0.3)
        self.wait(0.18)
        self.page.mouse.click(*self.pos, **kw)
        self.wait(after)

    def scroll(self, dy, secs=1.2, at=None):
        self.move(at if at is not None else (self.vw // 2, self.vh // 2), .5)
        done, t0 = 0.0, time.time()
        while True:
            f = min(1.0, (time.time() - t0) / secs)
            want = dy * _ease(f)
            if abs(want - done) >= 0.5:
                self.page.mouse.wheel(0, want - done)
                done = want
            if f >= 1.0:
                break
            self.page.wait_for_timeout(8)
        self.wait(.3)


def prepare(d):
    # the page counts every visit; do not add filming visits to the real counter
    d.context.route("**/api/visit*", lambda r: r.abort())


def sy(d):
    return d.page.evaluate("Math.round(window.scrollY)")


def settled_y(d, limit=3.0):
    """scrollY once the smooth scrolling has stopped moving."""
    last, t = None, 0.0
    while t < limit:
        cur = sy(d)
        if cur == last:
            return cur
        last = cur
        d.wait(0.25)
        t += 0.25
    return cur


def scroll_to(d, y, secs, at=None):
    """Scroll to page position y. The page's smooth scrolling lands short of the wheel distance, so correct until it is there."""
    d.scroll((y - settled_y(d, 1.0)) / WHEEL_GAIN, secs, at=at)
    rem = y - settled_y(d, 1.6)
    if abs(rem) > 90:
        d.scroll(rem / WHEEL_GAIN, 0.6, at=at)
        settled_y(d, 1.2)
    print(f"  scroll_to {y}: at {sy(d)}", flush=True)


def cap(d, text, secs, at="top"):
    d.caption(text, at=at)   # top: the site's own nav and chat button sit at the bottom
    d.wait(secs)


def named(d, pattern):
    return d.page.get_by_role("button", name=re.compile(pattern, re.I)).first


def crate_button(d, name):
    return d.page.locator("button").filter(has_text=re.compile(rf"^\s*0\d\s*{name}\s*$")).first


def wait_reply(d, quiet=2.2, first=3.0, limit=30):
    """Wait until the chat panel text stops changing (the reply has finished arriving)."""
    d.wait(first)
    last, still, t = None, 0.0, first
    while t < limit:
        cur = d.page.evaluate("document.body.innerText.length")
        still = still + 0.5 if cur == last else 0.0
        last = cur
        if still >= quiet:
            return
        d.wait(0.5)
        t += 0.5


def bring_into_view(d, locator, y=380):
    """Scroll with the wheel until the element sits near height y of the viewport."""
    for _ in range(3):
        bb = locator.first.bounding_box(timeout=8000)
        if bb and abs(bb["y"] - y) < 60:
            return
        d.scroll((bb["y"] - y) / WHEEL_GAIN, 1.4)


def wait_card(d, title, limit=6.0):
    """Wait until the story card with this title has finished flipping in: its heading fully opaque, on screen and not moving."""
    js = """t => { const e = [...document.querySelectorAll('#journey h2,#journey h3,#journey h4')].find(x => x.innerText.trim() === t);
      if (!e) return null; let o = 1, n = e; while (n && n !== document.body) { o *= parseFloat(getComputedStyle(n).opacity); n = n.parentElement; }
      const r = e.getBoundingClientRect(); return [Math.round(o * 100) / 100, Math.round(r.left), Math.round(r.top)]; }"""
    last, t, ok = None, 0.0, 0
    while t < limit:
        cur = d.page.evaluate(js, title)
        if cur and cur[0] >= 0.97 and 0 < cur[1] < 1200 and 0 < cur[2] < 700 and cur == last:
            ok += 1
            if ok >= 2:
                print(f"  card '{title}' ready after {t:.1f}s {cur}", flush=True)
                return
        else:
            ok = 0
        last = cur
        d.wait(0.35)
        t += 0.35
    print(f"  card '{title}' NOT ready after {limit}s, last {last}", flush=True)


def run(out_dir):
    failed = None
    with PDemo("portfolio", URL, out_dir=out_dir, context_kwargs={"storage_state": STORAGE}, pre_goto=prepare) as d:
        p = d.page
        try:
            _body(d, p)
        except Exception as e:  # keep the partial take so it can be inspected
            import traceback
            traceback.print_exc()
            failed = e
    if failed:
        raise SystemExit(1)


def _body(d, p):
    d.title("Portfolio", "A personal website you explore by scrolling", "React  |  Vite  |  Tailwind  |  Framer Motion  |  Lenis", secs=2.8)

    # 1 --- the valley
    d.wait(1.2)
    cap(d, "The home page is an illustrated valley with a plane, boats and lit windows", 3.2)
    d.no_caption()
    cap(d, "The labels are places from the story. Click one to read about it", 0.8)
    d.click(named(d, r"^ShiftsDeal: Tech Head"), secs=1.0, after=1.4)
    cap(d, "Each place opens a card: the role, what was built, what is next", 4.4)
    d.no_caption()
    d.click(p.get_by_role("button", name="Close", exact=True).first, secs=0.8, after=1.2)
    cap(d, "The whole scene switches between night and day", 0.6)
    d.click(p.get_by_role("button", name="Switch to day mode"), secs=0.9, after=2.6)
    d.no_caption()
    d.click(p.get_by_role("button", name=re.compile("night", re.I)).first, secs=0.8, after=1.6)

    # 2 --- fly in and story
    cap(d, "Scrolling flies the camera into the valley", 0.6)
    d.scroll(1500, 4.0)
    d.no_caption()
    cap(d, "How it started: a short story with notes that move", 0.6)
    scroll_to(d, 2100, 2.2)
    d.wait(2.4)
    d.no_caption()
    scroll_to(d, 3150, 2.2)

    # 3 --- the journey
    cap(d, "The journey: scroll to ride a train through seven stops", 2.6)
    d.no_caption()
    for i, (s, text) in enumerate(zip(STOP_START, STOPS)):
        if i == 3:
            # the internship card lists the places he interned at: name the stop and ride straight through to the next one
            d.caption(text, at="top")
            d.scroll((STOP_START[4] + 750 - sy(d)) / WHEEL_GAIN, 4.6)
            d.no_caption()
            continue
        scroll_to(d, s + 750, 1.0 if i == 4 else (3.4 if i else 2.6))
        wait_card(d, STOP_TITLES[i])
        d.wait(0.5)
        cap(d, text, 3.4)
        d.no_caption()

    # 4 --- work crate
    scroll_to(d, 19100, 4.0)
    d.wait(2.0)
    cap(d, "Selected work: a box of six projects", 2.6)
    d.no_caption()
    d.click(crate_button(d, "Helios"), secs=1.0, after=1.2)
    cap(d, "Each project opens with its year, role, status, stack and links", 3.8)
    d.no_caption()
    d.click(p.get_by_role("button", name="Next project"), secs=0.9, after=2.4)
    d.click(p.get_by_role("button", name="Close", exact=True).first, secs=0.9, after=1.2)
    cap(d, "Filter by live sites or open source", 0.6)
    d.click(p.get_by_role("button", name="Live sites", exact=True), secs=0.9, after=1.6)
    d.click(p.get_by_role("button", name="Open source", exact=True), secs=0.7, after=1.8)
    d.click(p.get_by_role("button", name="All", exact=True), secs=0.7, after=1.0)
    d.no_caption()

    # 5 --- packages
    scroll_to(d, 19800, 3.0)
    cap(d, "Services: three packages with starting prices in rupees", 1.5)
    scroll_to(d, 21000, 3.8)
    d.no_caption()

    # 6 --- rest of home
    scroll_to(d, 21700, 2.4)
    cap(d, "His own product: the resume builder this site's resume link uses", 2.4)
    d.wait(0.6)
    d.no_caption()
    scroll_to(d, 23700, 3.4)
    cap(d, "The stack: seventeen tools, unwrapped from a gift box", 2.4)
    d.no_caption()
    scroll_to(d, 24150, 2.0)
    d.wait(1.0)
    d.wait(2.0)
    scroll_to(d, 25950, 3.6)
    cap(d, "How he works: listen first, ship the smallest useful thing", 2.4)
    d.no_caption()
    scroll_to(d, 26950, 3.2)
    cap(d, "About: the person off the clock", 2.0)
    d.no_caption()
    scroll_to(d, 28800, 2.6)
    cap(d, "Contact: quick links and keyboard shortcuts", 2.6)
    d.no_caption()

    # 7 --- AI chat
    cap(d, "Ask Laksh's AI: a chat assistant that answers about his work", 0.8)
    d.click(p.get_by_role("button", name="Chat with Laksh's AI"), secs=1.0, after=1.8)
    d.no_caption()
    d.click(p.get_by_role("button", name="What has Laksh built?"), secs=1.0, after=0.4)
    cap(d, "It answers from his own content", 0.2)
    wait_reply(d)
    d.wait(1.8)
    d.scroll(300, 1.8, at=(1050, 300))
    d.wait(2.6)
    d.no_caption()
    d.type_into(p.get_by_role("textbox", name="Your message"), "How much does a website cost?")
    d.wait(0.5)
    d.press("Enter", after=0.3)
    wait_reply(d)
    d.wait(3.0)
    d.click(p.get_by_role("button", name="Close chat").first, secs=0.9, after=1.2)

    # 8 --- back to the packages, then /hire
    cap(d, "Back to the services to open the full hire page", 0.6)
    d.click(p.get_by_role("link", name="Work", exact=True), secs=1.0, after=3.0)
    scroll_to(d, 20400, 2.8)
    d.no_caption()
    d.wait(1.0)
    d.click(p.get_by_role("link", name=re.compile("See every package")), secs=1.1, after=2.6)
    d.wait(1.0)
    cap(d, "The hire page: what he builds, what it costs, how to start", 3.8)
    d.no_caption()
    d.scroll(720, 2.8)
    cap(d, "Three packages, each with what is included", 2.8)
    d.scroll(300, 1.6)
    d.wait(3.0)
    d.no_caption()
    d.scroll(760, 3.0)
    cap(d, "Recent work, linked to the live sites", 3.2)
    d.no_caption()
    faq = p.get_by_text("What does it cost?")
    bring_into_view(d, faq)
    d.click(faq, secs=1.0, after=0.6)
    cap(d, "Common questions answered in plain words", 3.6)
    d.no_caption()
    d.scroll(900, 2.8)
    cap(d, "Ending with a short brief by message or e-mail", 3.0)
    d.no_caption()

    # 9 --- end
    d.end("lakshpradhwani.com", "Illustrated valley  |  Train journey  |  Project crate  |  Hire page  |  AI assistant", secs=4.0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DIR)
    run(ap.parse_args().out)
