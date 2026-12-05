"""ResumeDeck card: one continuous take on the live app (no dissolves between shots, only the loop seam). Reshot 6 Dec 2026.

Story: type on the paper -> match -> check -> fix -> restyle.
  1. The camera pushes onto the paper and the name and the headline are retyped right there ("click any text to edit": the paper is the
     editor). The window is placed so it ends where the paper ends: no line of body text is cut at the frame edge.
  2. Review > Keywords: a job post is typed and the keyword-coverage ring reacts to every keyword; the missing one is added with the app's own button.
  3. Review > ATS check: the score settles on a real number and the real "columns get mixed together" problem shows up.
  4. One click on the app's own fix: the paper turns single column and the ring sweeps up and flips to Excellent.
  5. Pull back, Design tab: a quick flurry of the app's templates, then back to the start so the loop closes.

Everything on screen is the real site reacting to real key presses and clicks. Only fictional sample data is used (a made-up person at
example.com). Before filming, through the app's own localStorage keys, the site's default sample resume is replaced by that fictional one,
the app's dark theme is selected (its own theme setting) and its 20-second "download a backup" reminder is silenced (its own "last backup"
timestamp). The app's confirmation toasts are never in frame: the camera stays above them and the take waits, in real time, for the last
one to expire. Nothing is exported, shared or downloaded.

Pacing: each captured frame gets a fixed real-time budget (BUDGET) and the page's animation timeline is slowed with CDP
Animation.setPlaybackRate, so CSS motion (panel rise, ring sweep, hover fades) advances 1/12 s of film time per frame instead of
running 3 to 4 times too fast. Typing and the camera are script-driven per frame, so they are exact.
"""
import bisect
import json
import math
import sys
import time
from io import BytesIO

from PIL import Image

URL = "https://resumedeck.lakshpradhwani.com"
TITLE = "ResumeDeck"
DESC = "Free ATS resume builder for students and freshers: live preview, ATS check, text PDF. No account."

QUALITY = 72          # this card only (screens.py default is 60): dark UI shows WebP mottling at 60
FPS = 12
DISSOLVE = 5          # same as screens.py: the last frames melt into the first one
BUDGET = 0.34         # real seconds spent on each captured frame (film time per frame is 1/12 s)
OUT_W, OUT_H = 1424, 800
VW, VH = 1280, 720    # the real viewport (screens.py), captured at device scale 2

# ---------------------------------------------------------------------------- fictional sample resume
SEED = {
    "personal": {
        "name": "Alex Sample", "title": "Computer Science Student", "email": "alex.sample@example.com",
        "phone": "+1 555 010 0199", "location": "Sample City", "linkedin": "https://example.com/alex-sample",
        "portfolio": "https://example.com/", "github": "", "photoUrl": "",
        "summary": "Computer science student who builds small data tools and web apps. Comfortable with Python, SQL and React, and keen to join a team that ships useful software.",
    },
    "education": [
        {"id": 1, "institution": "Example University", "degree": "B.Sc. Computer Science", "year": "2023 – 2027",
         "details": "CGPA 3.8 out of 4.0. Coursework in data structures, databases and machine learning."},
        {"id": 2, "institution": "Sample High School", "degree": "Senior Secondary, Science", "year": "Completed 2023",
         "details": "Graduated with distinction. Captain of the robotics club."},
    ],
    "experience": [
        {"id": 1, "role": "Data Analyst Intern", "company": "Example Corp", "year": "Jun 2025 – Aug 2025",
         "details": "Built a sales dashboard that cut weekly reporting time by 40%. Cleaned 2M rows with pandas and SQL, and presented findings to the team every Friday."},
        {"id": 2, "role": "Web Developer Intern", "company": "Sample Studio", "year": "Jan 2025 – Mar 2025",
         "details": "Shipped a React booking page used by 300 customers. Wrote REST endpoints and unit tests, and cut page load time by half."},
        {"id": 3, "role": "Open-source Contributor", "company": "Example Data Library", "year": "2024 – Present",
         "details": "Fixed 12 issues, added CSV export, and reviewed pull requests from new contributors."},
    ],
    "skills": [
        {"name": "Python and pandas", "level": 90}, {"name": "SQL", "level": 85}, {"name": "React", "level": 80},
        {"name": "Git and GitHub", "level": 75}, {"name": "Data visualisation", "level": 70}, {"name": "REST APIs", "level": 70},
    ],
    "achievements": ["Finalist, Example University Hackathon 2025", "Dean's list, 2024 and 2025", "Open-source contributor to a small data library"],
    "community": ["Mentor at the Example University Coding Club", "Volunteer teacher for a weekend coding class"],
    "custom": {},
    "letter": {"recipient": "", "company": "", "role": "", "date": "", "body": "", "jobDescription": ""},
}
INIT = ("try { if (!sessionStorage.getItem('__seeded')) { localStorage.setItem('resumedeck_data', %s);"
        " localStorage.setItem('resumedeck_last_backup', String(Date.now())); localStorage.setItem('resumedeck_theme', 'dark');"
        " sessionStorage.setItem('__seeded', '1'); } } catch (e) {}" % json.dumps(json.dumps(SEED)))

# A made-up job post typed live into the Keywords tab. The sample resume has Python, SQL and Git; it lacks Tableau and Excel.
JD_BURST = ["Data Analy", "st Intern. ", "Python, SQL", ", Tablea"]       # the first 40 characters, quickly (the check starts at 40)
JD_REST = ["u, E", "xce", "l a", "nd ", "Git", "."]                       # then the keywords land one by one: 100, 67, 50, 60


# ---------------------------------------------------------------------------- camera
# A pose is (zoom, left, top) of the visible window in viewport CSS pixels. Anchoring on the top-left keeps the left panel's padding
# in frame while the camera zooms, so the pull-back never slices the panel.
W_POSE = (1.0000, 0, 0)               # the whole app (poster frame)
A_POSE = (2.3000, 690, 118)           # the paper's main column (690 to 1246), name and headline on top: starts where the paper's sidebar ends
                                      # and stops just past the paper's right edge (1233), so no line of text is cut
B_POSE = (1.8930, 0, 252)             # the review / keyword ring on the left panel, a slice of the paper at the right (676 x 380)


def pchip(xs, ys):
    """Monotone cubic through keyframes with zero slope at both ends: smooth, no overshoot, holds stay perfectly still."""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = bisect.bisect_right(xs, x) - 1
        t = (x - xs[i]) / h[i]
        return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i]
                + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])
    return f


def make_camera(keys):
    fs = [k[0] for k in keys]
    z = pchip(fs, [math.log(k[1][0]) for k in keys])
    x = pchip(fs, [k[1][1] for k in keys])
    y = pchip(fs, [k[1][2] for k in keys])
    return lambda f: (math.exp(z(f)), x(f), y(f))


def crop(img, z, x0, y0):
    s = img.size[0] / VW
    w, h = VW / z, VH / z
    x0 = min(max(x0, 0), VW - w)
    y0 = min(max(y0, 0), VH - h)
    return img.resize((OUT_W, OUT_H), Image.LANCZOS, box=(x0 * s, y0 * s, (x0 + w) * s, (y0 + h) * s))   # sub-pixel, so slow moves do not step


# ---------------------------------------------------------------------------- prep
def PREP(page):
    """Replace the site's default sample resume by the fictional one (through the app's own storage), reload, settle."""
    page.add_init_script(INIT)
    page.reload(wait_until="domcontentloaded")
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.wait_for_selector("text=Alex Sample's resume", timeout=15000)
    page.add_style_tag(content="html,*{scroll-behavior:auto!important}::-webkit-scrollbar{display:none}")
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(1500)


# ---------------------------------------------------------------------------- the take
def film(page):
    cdp = page.context.new_cdp_session(page)
    cdp.send("Animation.enable")
    rate = round((1 / FPS) / BUDGET, 4)
    cdp.send("Animation.setPlaybackRate", {"playbackRate": rate})
    pauses = []                                              # real-time waits (toast expiry) that must not distort the pacing maths

    # ---- tiny helpers
    def center(loc, dx=.5, dy=.5, ymax=None):
        bb = loc.bounding_box(timeout=4000)
        y = bb["y"] + bb["height"] * dy
        return bb["x"] + bb["width"] * dx, (min(y, ymax) if ymax else y)

    def click(loc, **kw):
        def go():
            x, y = center(loc, **kw)
            page.mouse.click(x, y)
        return go

    def press(key, n=1):
        def go():
            for _ in range(n):
                page.keyboard.press(key)
        return go

    def typ(s):
        return lambda: page.keyboard.type(s)

    def panel_scroll(v):
        return lambda: page.evaluate(
            "(v) => { const el = [...document.querySelectorAll('.scroll-quiet')].find(e => e.getBoundingClientRect().x === 0"
            " && e.getBoundingClientRect().width < 450 && e.scrollHeight > e.clientHeight); if (el) el.scrollTop = v; }", v)

    def toast_gone():                                        # the app's toasts last 3.5 s (6 s with Undo); wait it out between frames
        t = time.perf_counter()
        try:
            page.wait_for_selector("div[role=status]", state="detached", timeout=9000)
        except Exception:
            pass
        pauses.append(time.perf_counter() - t)

    def ats_settled():                                       # the ring first shows a provisional 98 until the app has read the paper (350 ms)
        t = time.perf_counter()
        try:
            page.wait_for_function("() => { const e = document.querySelector('[role=img][aria-label^=\"ATS score\"]');"
                                   " return !!e && /Good/.test(e.getAttribute('aria-label')); }", timeout=3000)
        except Exception:
            pass
        pauses.append(time.perf_counter() - t)

    tab = lambda name: page.get_by_role("tab", name=name)
    ats_sub = page.get_by_role("button", name="ATS check", exact=True)
    fix = page.get_by_role("button", name="Use a single-column template")
    keywords = page.get_by_role("button", name="Keywords", exact=True)
    add_tableau = page.get_by_role("button", name="Add Tableau to Skills")
    card = lambda name: page.locator("button", has_text=name).first
    modern = page.locator("button", has_text="Modern").filter(has_text="rail").first

    # ---- the plan: actions land on frame numbers, the camera follows keyframes
    acts = {}
    f = 0

    def do(*fns):
        acts.setdefault(f, []).extend(fns)

    def hover(loc, lead=2, **kw):                            # the pointer arrives a little before the click, so hover styles read
        def go():
            x, y = center(loc, **kw)
            page.mouse.move(x, y)
        acts.setdefault(max(0, f - lead), []).append(go)

    paper = lambda text: (lambda: page.evaluate(                       # right end of a text line on the paper (x > 440), css px
        "(t) => { const el = [...document.querySelectorAll('*')].find(e => e.children.length === 0 && e.textContent.trim() === t"
        " && e.getBoundingClientRect().x > 440); const b = el.getBoundingClientRect(); return [b.right - 3, b.top + b.height / 2]; }", text))

    def paper_click(text, hover_only=False):
        def go():
            x, y = paper(text)()
            (page.mouse.move if hover_only else page.mouse.click)(x, y)
        return go

    f += 11; acts.setdefault(f - 2, []).append(paper_click("Alex Sample", hover_only=True))
    do(paper_click("Alex Sample"), press("End"))             # click the name on the paper itself: the caret is in it
    f += 1; do(press("Backspace", 3))
    f += 1; do(press("Backspace", 3))                        # "Alex " is left
    for ch in "Sample":                                      # retype the last name, one key per frame
        f += 1; do(typ(ch))
    f += 2; acts.setdefault(f - 1, []).append(paper_click("Computer Science Student", hover_only=True))
    do(paper_click("Computer Science Student"), press("End"))
    f += 1; do(press("Backspace", 4))
    f += 1; do(press("Backspace", 3))                        # "Computer Science " is left
    f += 1; do(typ("Stu"))
    f += 1; do(typ("den"))
    f += 1; do(typ("t"))
    f += 5                                                   # let the result sit for a moment
    t_review = f
    hover(tab("Review")); do(click(tab("Review")), click(keywords))   # Review opens straight on the Keywords sub-tab (the camera starts moving down)
    f += 1; do(click(page.locator("textarea").first, dx=.3, dy=.3))
    for chunk in JD_BURST:
        f += 1; do(typ(chunk))
    for chunk in JD_REST:
        f += 1; do(typ(chunk))
    f += 4                                                   # read the coverage
    for i in range(1, 4):                                    # bring the missing list into view (eased, script driven)
        e = i / 3
        e = e * e * (3 - 2 * e)
        f += 1; do(panel_scroll(round(150 * e)))
    f += 1; hover(add_tableau, lead=1); do(click(add_tableau))   # add the missing keyword to Skills with the app's own button
    f += 7
    do(panel_scroll(0), click(ats_sub), ats_settled)         # ATS check: the real score and the real problem
    f += 12
    hover(fix); do(click(fix))                               # the app's own one-click fix
    f += 8                                                   # the paper turns single column, the score follows, a short hold
    t_design = f
    do(toast_gone, panel_scroll(0), click(tab("Design")))    # wait out the toast (camera is above it), reset the panel, open Design
    f += 8                                                   # the camera pulls back while the templates appear
    for name, hold in (("Leafy", 4), ("Nordic", 4), ("Executive", 4)):
        hover(card(name), lead=1, ymax=690)
        do(lambda n=name: page.mouse.click(*center(card(n), ymax=690)))
        f += hold
    hover(modern, lead=1); do(click(modern))                 # back to the template we started with
    f += 3
    do(click(tab("Content")), panel_scroll(0), lambda: page.mouse.move(2, 2))   # the panel rises while the last frames melt into the first
    f += 5
    total = f + 1

    camera = make_camera([                                   # keyframes; equal neighbours make a perfectly still hold
        (0, W_POSE), (3, W_POSE), (11, A_POSE), (t_review, A_POSE), (t_review + 9, B_POSE),
        (t_design, B_POSE), (t_design + 8, W_POSE), (total - 1, W_POSE),
    ])

    # ---- shoot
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
            except Exception as e:                           # keep filming, but say so
                print(f"  [resumedeck] frame {k}: action failed: {str(e)[:160]}", file=sys.stderr)
        paint()
        img = grab()
        stamps.append(time.perf_counter())
        out.append(crop(img, *camera(k)))
        if len(stamps) > 1:                                  # keep film-time speed right even if a frame overran
            gap = stamps[-1] - stamps[-2] - sum(pauses[n_pause:])
            gaps.append(gap)
            cdp.send("Animation.setPlaybackRate", {"playbackRate": round((1 / FPS) / max(BUDGET, gap), 4)})
        left = t_frame + sum(pauses[n_pause:]) + BUDGET - time.perf_counter()
        if left > 0:
            time.sleep(left)
    slow = [(i + 1, round(g * 1000)) for i, g in enumerate(gaps) if g > BUDGET * 1.4]
    print(f"  [resumedeck] slow frames (index, ms): {slow}", file=sys.stderr)
    print(f"  [resumedeck] {total} frames in {time.perf_counter() - t0:.1f}s (waited {sum(pauses):.1f}s for toasts), capture gap mean "
          f"{sum(gaps) / len(gaps) * 1000:.0f} ms, max {max(gaps) * 1000:.0f} ms, playback rate {rate}", file=sys.stderr)

    # ---- the take must end where it began (template, panel, theme), otherwise the loop seam would show a jump
    state = page.evaluate("() => ({ label: (document.body.innerText.match(/A4 . [^.]*? . click any text/) || [''])[0], "
                          "panel: !!document.body.innerText.match(/Your resume/), dark: document.documentElement.classList.contains('dark') })")
    print(f"  [resumedeck] final state: {state}", file=sys.stderr)

    # ---- loop seam: the last frames melt into the first one (the take ends where it began, so this is subtle)
    first = out[0]
    for j in range(DISSOLVE + 1):
        i = len(out) - DISSOLVE - 1 + j
        out[i] = Image.blend(out[i], first, (j + 1) / (DISSOLVE + 2))
    return out
