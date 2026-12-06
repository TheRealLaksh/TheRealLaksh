"""Bento profile graphics: black DM Mono cards with one periwinkle accent.

    python scripts/bento.py          # draws everything into assets/bento

Motion budget: the hero types once per loop and each project screen cross-fades through three real
frames of its demo. Nothing else moves. With reduced motion every card is still fully readable.
Live numbers (stats.svg, activity.svg) are drawn by `mono.py stats` in the same style.
"""
import base64
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from typo import Face, txt, typed  # noqa: E402
from surface import DEFS as SDEFS, surface  # noqa: E402

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "assets", "bento")
FRAMES = os.path.join(HERE, "frames")
M, MB = Face("DMMono-Regular.ttf"), Face("DMMono-Medium.ttf")
ICONS = __import__("json").load(open(os.path.join(HERE, "icons.json")))

INK, LINE, PAPER, SOFT, GREY, DIM, ACC = "#000000", "#30363d", "#f0f6fc", "#c9d1d9", "#8b949e", "#6e7681", "#a8b8ff"
W = 1200

CSS = ("@keyframes breathe{0%,100%{opacity:.35}50%{opacity:1}}"
       "@keyframes growy{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
       "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
       "@keyframes flow{to{stroke-dashoffset:-60}}"
       "@keyframes twk{0%,100%{opacity:.15}50%{opacity:.95}}"
       "@keyframes sway{0%,100%{transform:translateX(-12px)}50%{transform:translateX(12px)}}"
       "@keyframes drift{0%,100%{transform:translateX(0)}50%{transform:translateX(46px)}}")


def doc(w, h, body, defs="", css="", label=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f'<title>{label}</title><style>{CSS}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{SDEFS}{defs}</defs>{body}</svg>')


def save(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)


_uid = [0]


def card(x, y, w, h, r=12):
    _uid[0] += 1
    return surface(x, y, w, h, r, f"c{_uid[0]}")


def dot(cx, cy, r=4, live=True):
    style = ' style="animation:breathe 2.4s ease-in-out infinite"' if live else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ACC}"{style}/>'


def wrap(text, width):
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return lines + ([cur] if cur else [])


def label(text, x, y, fill=GREY, size=13):
    return txt(M, text, size, x, y, fill)[0]


# ---------------------------------------------------------------------------- hero: the grayscale valley, typed name
def smooth(pts):
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        d += f"Q{pts[i][0]:.1f} {pts[i][1]:.1f} {mx:.1f} {my:.1f}"
    return d + f"L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"


def ridge(seed, base, amp, n=26):
    rnd = random.Random(seed)
    pts = []
    for i in range(n + 1):
        x = -40 + 1280 * i / n
        y = base - amp * (.55 + .45 * math.sin(i * .62 + seed)) * (.7 + .3 * math.sin(i * .21 + seed * 2)) - rnd.uniform(0, amp * .25)
        pts.append((x, y))
    return pts


ROLES = ["designs and builds web apps", "company websites, end to end", "freelance developer", "studying data science and AI"]


def hero():
    H, LOOP = 380, 16
    rnd = random.Random(12)
    far, mid, near = ridge(3, 282, 70), ridge(9, 308, 42, 22), ridge(15, 342, 26, 18)
    left, right, centre = [], [], []
    for i in range(61):
        t = i / 60
        y = 272 + 120 * t
        cx = 600 + 150 * math.sin(2.35 * math.pi * t + .35) * (.12 + .88 * t ** .9)
        w = 3 + 160 * t ** 1.35
        left.append((cx - w / 2, y))
        right.append((cx + w / 2, y))
        centre.append((cx, y))
    river = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in left) + "L" + "L".join(f"{x:.1f} {y:.1f}" for x, y in reversed(right)) + "Z"
    ground = "M-10 306" + "".join(f"L{x:.1f} {y:.1f}" for x, y in near[1:-1]) + "L1210 310V390H-10Z"
    shimmer = "".join(
        '<path d="M' + "L".join(f"{cx + off * (3 + 160 * (k / 60) ** 1.35) / 2:.1f} {y:.1f}" for k, (cx, y) in enumerate(centre) if k > 8)
        + f'" fill="none" stroke="#fff" stroke-opacity="{.32 - abs(off) * .2:.2f}" stroke-width="1.1" stroke-dasharray="14 46" style="animation:flow {6 + i}s linear infinite"/>'
        for i, off in enumerate((-.55, -.2, .15, .5)))
    stars = "".join(f'<circle cx="{rnd.uniform(10, 1190):.0f}" cy="{rnd.uniform(8, 200):.0f}" r="{rnd.choice([.6, .8, 1.1]):.1f}" fill="#fff" opacity=".6" '
                    f'style="animation:twk {rnd.uniform(3, 7):.1f}s ease-in-out {rnd.uniform(0, 5):.1f}s infinite"/>' for _ in range(60))
    mist = "".join(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fff" opacity="{op}" style="animation:drift {dur}s ease-in-out {-d}s infinite"/>'
                   for cx, cy, rx, ry, op, dur, d in [(300, 290, 300, 16, .09, 28, 0), (820, 280, 340, 14, .08, 34, 9), (560, 318, 380, 18, .06, 40, 18)])

    name, size = "Laksh Pradhwani", 46
    cw = MB.width("M", size)
    nx = (W - len(name) * cw) / 2
    clip, t_name, cur = typed("n", MB, nx, 150, name, .6, .085, size, PAPER, ACC, LOOP, keep_cursor=True)
    start = .6 + len(name) * .085 + .5
    each = (LOOP - start) / len(ROLES)
    kt = "0;.12;.82;.94;1"
    roles = "".join(
        f'<g opacity="0">{txt(M, role, 20, 600, 196, SOFT, 0, "m")[0]}'
        f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="{kt}" dur="{each:.2f}s" begin="loop.begin+{start + k * each:.2f}s"/>'
        f'<animateTransform attributeName="transform" type="translate" values="0 8;0 0;0 0;0 -6;0 -6" keyTimes="{kt}" dur="{each:.2f}s" begin="loop.begin+{start + k * each:.2f}s"/></g>'
        for k, role in enumerate(ROLES))
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030304"/><stop offset=".42" stop-color="#18181b"/>'
        '<stop offset=".66" stop-color="#5d5d63"/><stop offset=".76" stop-color="#a9a9ae"/><stop offset="1" stop-color="#7d7d83"/></linearGradient>'
        '<linearGradient id="far" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#36363b"/><stop offset="1" stop-color="#85858a"/></linearGradient>'
        '<linearGradient id="mid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d1d21"/><stop offset="1" stop-color="#47474c"/></linearGradient>'
        '<linearGradient id="riv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f4f6"/><stop offset=".55" stop-color="#b4b4b9"/><stop offset="1" stop-color="#58585d"/></linearGradient>'
        '<radialGradient id="vig" cx=".5" cy=".45" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".7"/></radialGradient>'
        '<radialGradient id="halo" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
        '<filter id="blur"><feGaussianBlur stdDeviation="14"/></filter>'
        '<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="3"/>'
        '<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .5 -.17"/></filter>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="14"/></clipPath>' + clip)
    body = (
        f'<animate id="loop" attributeName="opacity" from="1" to="1" dur="{LOOP}s" begin="0s;loop.end"/>'
        f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#sky)"/>{stars}'
        f'<g style="animation:sway 26s ease-in-out infinite"><path d="{smooth(far)}L1240 400H-40Z" fill="url(#far)"/></g>'
        f'<g style="animation:sway 19s ease-in-out -6s infinite reverse"><path d="{smooth(mid)}L1240 400H-40Z" fill="url(#mid)"/></g>'
        f'<path d="{ground}" fill="#0a0a0b"/><path d="{river}" fill="url(#riv)"/>{shimmer}'
        f'<g filter="url(#blur)">{mist}</g>'
        f'<ellipse cx="600" cy="168" rx="380" ry="90" fill="url(#halo)"/>'
        f'{t_name}{cur}{roles}'
        f'<rect width="{W}" height="{H}" fill="url(#vig)"/><rect width="{W}" height="{H}" filter="url(#grain)" opacity=".4"/></g>'
        f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{LINE}" stroke-width="1.5"/>')
    return doc(W, H, body, defs, label="Laksh Pradhwani: designs and builds web apps and company websites, end to end")


# ---------------------------------------------------------------------------- link badges
BADGES = [("linkedin", "LinkedIn", None, "in"), ("email", "Email", "gmail", None), ("instagram", "Instagram", "instagram", None), ("website", "Website", None, "www")]


def badge(name, icon, mono):
    w, h = 150, 40
    t = txt(MB, name, 14, 46, 25.5, PAPER)[0]
    ic = (f'<g transform="translate(16 12) scale(.67)"><path d="{ICONS[icon]}" fill="{PAPER}"/></g>' if icon
          else txt(MB, mono, 14, 25, 25.5, PAPER, 0, "m")[0])
    return doc(w, h, card(0, 0, w, h, 8) + ic + t, label=name)


# ---------------------------------------------------------------------------- section headings
def heading(title, aside=""):
    h = 70
    body = txt(MB, title, 24, 2, 40, PAPER)[0]
    if aside:
        body += txt(M, aside, 13, W - 2, 40, GREY, 0, "r")[0]
    body += f'<rect x="0" y="{h - 14}" width="{W}" height="1.5" fill="{LINE}"/><rect x="0" y="{h - 15}" width="{MB.width(title, 24) + 4:.0f}" height="3" rx="1.5" fill="{ACC}"/>'
    return doc(W, h, body, label=title)


# ---------------------------------------------------------------------------- intro bento: about + now
ABOUT = ("I design and build web apps and company websites, end to end: the interface, the backend and the admin "
         "panel the client keeps. I work freelance, mostly through Bestow, and I ship my own products, like ResumeDeck, "
         "QR Art and PDFEdit. I'm studying data science and AI, and moving towards ML engineering.")
NOW = [("freelance", "Company sites with CMS admin panels"),
       ("wrecking ball", "Robot finals at Techfest IIT Bombay"),
       ("pdfedit", "Retype any PDF's text in the browser"),
       ("shiftsdeal", "Tech head: payments and bookings")]


def intro():
    H, LW, GAP = 300, 770, 20
    RW = W - LW - GAP
    b = card(0, 0, LW, H) + label("about", 32, 46)
    for i, ln in enumerate(wrap(ABOUT, 76)):
        b += txt(M, ln, 15.5, 32, 92 + i * 29, PAPER if i == 0 else SOFT)[0]
    b += f'<rect x="32" y="{H - 66}" width="{LW - 64}" height="1" fill="{LINE}"/>'
    b += txt(M, "Open to freelance projects", 13.5, 32, H - 32, GREY)[0]
    b += txt(MB, "lakshpradhwani.com/hire", 13.5, LW - 32, H - 32, ACC, 0, "r")[0]
    x0 = LW + GAP
    b += card(x0, 0, RW, H) + label("now", x0 + 30, 46)
    for i, (k, v) in enumerate(NOW):
        y = 94 + i * 52
        b += dot(x0 + 34, y - 5, 3.6, live=False)
        b += txt(MB, k, 15, x0 + 50, y, PAPER)[0] + txt(M, v, 12.5, x0 + 50, y + 20, GREY)[0]
    return doc(W, H, b, label="About Laksh and what he is working on now")


# ---------------------------------------------------------------------------- stack bento
STACK = [
    ("Interfaces", [("html5", "HTML"), ("css", "CSS"), ("javascript", "JavaScript"), ("typescript", "TypeScript"), ("react", "React"), ("nextdotjs", "Next.js"),
                    ("tailwindcss", "Tailwind"), ("vite", "Vite"), ("threedotjs", "Three.js"), ("gsap", "GSAP"), ("framer", "Framer Motion"), ("figma", "Figma")]),
    ("Backend and data", [("nodedotjs", "Node.js"), ("express", "Express"), ("python", "Python"), ("django", "Django"), ("postgresql", "PostgreSQL"), ("prisma", "Prisma"),
                          ("mysql", "MySQL"), ("mongodb", "MongoDB"), ("supabase", "Supabase"), ("firebase", "Firebase"), ("redis", "Redis"), ("razorpay", "Razorpay")]),
    ("Data science and AI", [("numpy", "NumPy"), ("pandas", "pandas"), ("scikitlearn", "scikit-learn"), ("googlegemini", "Gemini"), ("claude", "Claude")]),
    ("Shipping", [("git", "Git"), ("github", "GitHub"), ("docker", "Docker"), ("vercel", "Vercel"), ("netlify", "Netlify"), ("linux", "Linux")]),
]


def chips(items, x0, y0, maxw):
    out, x, y = "", x0, y0
    for icon, name in items:
        w = MB.width(name, 13) + 50
        if x + w > x0 + maxw:
            x, y = x0, y + 44
        out += (f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1:.1f}" height="35" rx="8" fill="#0d1117" stroke="{LINE}"/>'
                f'<g transform="translate({x + 14} {y + 10.5}) scale(.6)"><path d="{ICONS[icon]}" fill="{SOFT}"/></g>'
                + txt(MB, name, 13, x + 38, y + 22.5, PAPER)[0])
        x += w + 8
    return out, y + 36 - y0


def stack():
    CW, GAP = (W - 20) / 2, 20
    inner = CW - 60
    parts, heights = [], []
    for name, items in STACK:
        c, h = chips(items, 30, 66, inner)
        parts.append((name, c))
        heights.append(h + 96)
    rows = [max(heights[0], heights[1]), max(heights[2], heights[3])]
    body, y = "", 0
    for r in range(2):
        for c in range(2):
            name, ch = parts[r * 2 + c]
            x = c * (CW + GAP)
            body += f'<g transform="translate({x:.1f} {y})">{card(0, 0, CW, rows[r])}{label(name, 30, 44)}{ch}</g>'
        y += rows[r] + GAP
    return doc(W, y - GAP, body, label="Stack: " + ", ".join(n for _, items in STACK for _, n in items))


# ---------------------------------------------------------------------------- project cards
PROJECTS = [
    dict(key="portfolio", title="Portfolio", url="lakshpradhwani.com", run="4:03",
         desc="My own site: a night-valley journey, Three.js scenes, a /hire page with real packages and an AI chat assistant.",
         stack="React, React Three Fiber, Framer Motion"),
    dict(key="resumedeck", title="ResumeDeck", url="resumedeck.lakshpradhwani.com", run="4:15",
         desc="A free resume builder made for applicant tracking systems: live preview, ATS check, text PDF and share links.",
         stack="React, jsPDF, pdf.js"),
    dict(key="namma", title="Namma Space", url="namma-space-claudus.pages.dev", run="1:16",
         desc="Techfest IIT Bombay 2026: one phone video of a room becomes a 3D space you can walk, search and get directions in.",
         stack="JavaScript, Python, 3D web viewer"),
    dict(key="qrart", title="QR Art", url="qrart.lakshpradhwani.com", run="2:32",
         desc="Blends any picture into a QR code that still scans. Six colour styles, adjustable dots, all in the browser.",
         stack="JavaScript, runs entirely in the browser"),
    dict(key="pdfedit", title="PDFEdit", url="pdfedit.lakshpradhwani.com", run="2:52",
         desc="Retype a PDF's own text in the same font, Hindi included, then annotate or white out. Nothing is uploaded.",
         stack="TypeScript, React, MuPDF, HarfBuzz, Tesseract"),
    dict(key="helios", title="Helios", url="musicplayerlaksh.netlify.app", run="3:01",
         desc="A music player whose whole interface takes its colours from the cover, with a live waveform and ambience.",
         stack="HTML, CSS, JavaScript"),
]


def frame_uri(key, n):
    with open(os.path.join(FRAMES, f"{key}-{n}.webp"), "rb") as f:
        return "data:image/webp;base64," + base64.b64encode(f.read()).decode()


def project(p, i, screen=True):
    """screen=False leaves the screen black: livecards.py films the demo into it."""
    CW, CH, PAD = 590, 520, 16
    SW = CW - 2 * PAD
    SH = SW * 9 / 16
    BAR = 34
    cyc = 12
    css = ("@keyframes f2{0%,30%{opacity:0}36%,64%{opacity:1}70%,100%{opacity:0}}"
           "@keyframes f3{0%,63%{opacity:0}69%,94%{opacity:1}100%{opacity:0}}")
    y_img = PAD + BAR
    imgs = (f'<image href="{frame_uri(p["key"], 1)}" x="{PAD}" y="{y_img}" width="{SW}" height="{SH:.1f}" preserveAspectRatio="xMidYMid slice"/>'
            f'<image href="{frame_uri(p["key"], 2)}" x="{PAD}" y="{y_img}" width="{SW}" height="{SH:.1f}" preserveAspectRatio="xMidYMid slice" opacity="0" '
            f'style="animation:f2 {cyc}s ease-in-out {-i * 2}s infinite"/>'
            f'<image href="{frame_uri(p["key"], 3)}" x="{PAD}" y="{y_img}" width="{SW}" height="{SH:.1f}" preserveAspectRatio="xMidYMid slice" opacity="0" '
            f'style="animation:f3 {cyc}s ease-in-out {-i * 2}s infinite"/>')
    defs = (f'<clipPath id="scr"><path d="M{PAD} {PAD + 8}a8 8 0 0 1 8 -8H{PAD + SW - 8}a8 8 0 0 1 8 8V{y_img + SH:.1f}H{PAD}Z"/></clipPath>'
            f'<linearGradient id="sh" x1="0" y1="0" x2="0" y2="1"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></linearGradient>')
    bar = (f'<rect x="{PAD}" y="{PAD}" width="{SW}" height="{BAR}" fill="#0d1117"/>'
           + "".join(f'<circle cx="{PAD + 18 + k * 15}" cy="{PAD + BAR / 2}" r="4.2" fill="{LINE}"/>' for k in range(3))
           + f'<rect x="{PAD + 70}" y="{PAD + 8}" width="{SW - 140}" height="{BAR - 16}" rx="9" fill="{INK}" stroke="{LINE}"/>'
           + txt(M, p["url"], 11.5, PAD + SW / 2, PAD + BAR / 2 + 4, GREY, 0, "m")[0]
           + dot(PAD + SW - 46, PAD + BAR / 2, 3.4) + txt(M, "live", 11, PAD + SW - 14, PAD + BAR / 2 + 4, ACC, 0, "r")[0])
    if not screen:
        imgs = ""
    screen = f'<g clip-path="url(#scr)">{bar}{imgs}' + (f'<rect x="{PAD}" y="{y_img}" width="{SW}" height="{SH:.1f}" fill="url(#sh)"/>' if imgs else "") + '</g>'
    screen += f'<path d="M{PAD + .5} {y_img + SH:.1f}V{PAD + 8}a8 8 0 0 1 8 -8H{PAD + SW - 8.5}a8 8 0 0 1 8 8V{y_img + SH:.1f}Z" fill="none" stroke="{LINE}"/>'
    ty = y_img + SH + 46
    text = txt(MB, p["title"], 24, 30, ty, PAPER)[0]
    text += txt(M, f'demo {p["run"]}', 13, CW - 30, ty, ACC, 0, "r")[0]
    for k, ln in enumerate(wrap(p["desc"], 62)[:2]):
        text += txt(M, ln, 13.5, 30, ty + 30 + k * 22, SOFT)[0]
    text += f'<rect x="30" y="{CH - 52}" width="{CW - 60}" height="1" fill="{LINE}"/>'
    text += txt(M, p["stack"], 12.5, 30, CH - 24, GREY)[0]
    return doc(CW, CH, card(0, 0, CW, CH) + screen + text, defs, css, label=f'{p["title"]}: {p["desc"]}')


# ---------------------------------------------------------------------------- journey: one rail, six stops
JOURNEY = [("2025.06", "Hotel Kavana", "IT infrastructure intern: networks, POS, automation"),
           ("2025.08", "IIT Madras", "AI and algorithmic problem solving"),
           ("2025.08", "MoreYeahs", "Web developer: built GigX, a Django gig platform"),
           ("2025.10", "Unified Mentor", "Full-stack developer: four production apps"),
           ("2026.08", "ShiftsDeal", "Tech head: payments, bookings, new features"),
           ("2026.09", "Bestow", "Freelance: company sites with CMS admin panels")]


def journey():
    H, n = 196, len(JOURNEY)
    colw = (W - 64) / n
    rail_y = 40
    b = card(0, 0, W, H)
    b += f'<rect x="32" y="{rail_y}" width="{W - 64}" height="1.5" fill="{LINE}"/>'
    for i, (when, where, what) in enumerate(JOURNEY):
        x = 32 + i * colw
        now = i >= n - 2
        b += (dot(x + 5, rail_y + .75, 5, live=False) if now else f'<circle cx="{x + 5}" cy="{rail_y + .75}" r="5" fill="{INK}" stroke="{GREY}" stroke-width="1.5"/>')
        b += txt(M, when, 12.5, x, rail_y + 36, ACC if now else DIM)[0]
        b += txt(MB, where, 15.5, x, rail_y + 64, PAPER)[0]
        for k, ln in enumerate(wrap(what, 22)[:3]):
            b += txt(M, ln, 12, x, rail_y + 88 + k * 19, SOFT if now else GREY)[0]
    return doc(W, H, b, label="Journey: " + ", ".join(f"{w} {p}" for w, p, _ in JOURNEY))


# ---------------------------------------------------------------------------- footer
def footer():
    LOOP, size = 12, 16
    word = "thanks for stopping by"
    x = 600 - len(word) * M.width("M", size) / 2
    clip, t, cur = typed("f", M, x, 58, word, .6, .08, size, GREY, ACC, LOOP, keep_cursor=True)
    body = (f'<animate id="loop" attributeName="opacity" from="1" to="1" dur="{LOOP}s" begin="0s;loop.end"/>'
            f'<rect x="0" y="14" width="{W}" height="1.5" fill="{LINE}"/>{t}{cur}')
    return doc(W, 92, body, clip, label="Thanks for stopping by")


def main():
    save("hero.svg", hero())
    for key, name, icon, mono in BADGES:
        save(f"badge-{key}.svg", badge(name, icon, mono))
    save("h-projects.svg", heading("Projects", "six live apps, each with a recorded demo"))
    save("h-stack.svg", heading("Stack", f"{sum(len(i) for _, i in STACK)} tools I ship with"))
    save("h-journey.svg", heading("Journey", "2025 to now"))
    save("h-numbers.svg", heading("Numbers", "public activity, refreshed twice a day"))
    save("h-demos.svg", heading("Demos", "full walkthroughs, playing at 1.5x"))
    save("intro.svg", intro())
    save("stack.svg", stack())
    for i, p in enumerate(PROJECTS):
        save(f"p-{p['key']}.svg", project(p, i))
    save("journey.svg", journey())
    save("footer.svg", footer())
    print("bento assets built")


if __name__ == "__main__":
    main()
