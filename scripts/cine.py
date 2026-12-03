"""Cinematic profile README graphics (v3, Dec 2026): the profile plays like a film.

    GITHUB_TOKEN=... python scripts/cine.py data   # refresh scripts/cine-data.json from the GitHub API (public data only)
    python scripts/cine.py                         # draw every SVG in assets/cine from cine-data.json

Pieces: credits.svg (opening titles, hero), holo.svg (about card), rain.svg (commit rain + counter),
scene-*.svg (section slates), end.svg (rolling end credits). Live project screens are recorded by screens.py.
Everything is self-contained: text is drawn as outlines or with a subset font embedded as base64.
"""
import base64
import datetime as dt
import io
import json
import math
import os
import random
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from typo import FONTS, Face, txt  # noqa: E402

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "assets", "cine")
DATA = os.path.join(HERE, "cine-data.json")
LOGIN = "TheRealLaksh"

A = Face("Anton-Regular.ttf")
S = Face("InstrumentSerif-Italic.ttf")
M = Face("DMMono-Regular.ttf")
MB = Face("DMMono-Medium.ttf")

WHITE, SOFT, GREY, DIM, LINE = "#f0f6fc", "#c9d1d9", "#8b949e", "#6e7681", "#30363d"


# ---------------------------------------------------------------------------- svg helpers
def doc(w, h, body, defs="", css="", label="", radius=12):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f'<style>{css}</style><defs>{defs}<clipPath id="frame"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath></defs>'
            f'<g clip-path="url(#frame)">{body}</g>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{radius - .75}" fill="none" stroke="{LINE}" stroke-width="1.5"/></svg>')


def save(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  {name:<18} {len(content.encode()) / 1024:6.1f} KB")


def cap(face, size):
    return face.font["OS/2"].sCapHeight / face.upm * size


class Timeline:
    """Keyframes on one shared clock, so a whole scene loops together. pts: [(seconds, 'css'), ...]."""

    def __init__(self, length):
        self.T, self.css, self.n = length, [], 0

    def __call__(self, pts, ease="cubic-bezier(.25,.8,.25,1)"):
        self.n += 1
        name = f"k{self.n}"
        pts = sorted(pts, key=lambda p: p[0])
        if pts[0][0] > 0:
            pts = [(0, pts[0][1])] + pts
        if pts[-1][0] < self.T:
            pts = pts + [(self.T, pts[-1][1])]
        body = "".join(f"{100 * p[0] / self.T:.3f}%{{{p[1]}{';animation-timing-function:' + p[2] if len(p) > 2 else ''}}}" for p in pts)
        self.css.append(f"@keyframes {name}{{{body}}}")
        return f"animation:{name} {self.T}s {ease} infinite both"

    def fade(self, t_in, t_out, ramp=.5, extra_in="", extra_out=""):
        """Visible between t_in and t_out with soft edges."""
        return self([(t_in, f"opacity:0;{extra_in}"), (t_in + ramp, "opacity:1"), (t_out - ramp, "opacity:1"), (t_out, f"opacity:0;{extra_out}")], "ease-in-out")


def noise_png(n=160, seed=7, sd=70):
    from PIL import Image
    rnd = random.Random(seed)
    img = Image.new("L", (n, n))
    img.putdata([int(max(0, min(255, rnd.gauss(128, sd)))) for _ in range(n * n)])
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


GRAIN_CSS = ("@keyframes grain{0%{transform:translate(0,0)}20%{transform:translate(-61px,27px)}40%{transform:translate(33px,-59px)}"
             "60%{transform:translate(-77px,-41px)}80%{transform:translate(53px,43px)}100%{transform:translate(0,0)}}"
             "@keyframes flick{0%,100%{opacity:1}6%{opacity:.9}8%{opacity:1}41%{opacity:.96}43%{opacity:1}77%{opacity:.93}79%{opacity:1}}"
             "@keyframes dust{0%{transform:translate(0,0);opacity:0}15%{opacity:var(--o)}85%{opacity:var(--o)}100%{transform:translate(var(--dx),var(--dy));opacity:0}}"
             "@keyframes twk{0%,100%{opacity:.15}50%{opacity:1}}")


def grain_defs(op=.07):
    return (f'<pattern id="grain" width="160" height="160" patternUnits="userSpaceOnUse"><image width="160" height="160" href="data:image/png;base64,{noise_png()}"/></pattern>'), op


def grain_layer(w, h, op=.07):
    return f'<rect x="-160" y="-160" width="{w + 320}" height="{h + 320}" fill="url(#grain)" opacity="{op}" style="animation:grain .6s steps(1) infinite"/>'


def vignette(w, h, strength=.85):
    return (f'<radialGradient id="vig" cx=".5" cy=".48" r=".72"><stop offset=".55" stop-color="#000" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="#000" stop-opacity="{strength}"/></radialGradient>'), f'<rect width="{w}" height="{h}" fill="url(#vig)"/>'


def dust(n, w, h, seed=4, box=None):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = box or (0, 0, w, h)
    out = ""
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        r = rnd.choice([.6, .8, 1, 1.3, 1.8])
        dur = rnd.uniform(9, 20)
        out += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" style="--o:{rnd.uniform(.25, .7):.2f};--dx:{rnd.uniform(-60, 90):.0f}px;'
                f'--dy:{rnd.uniform(-90, -20):.0f}px;animation:dust {dur:.1f}s linear {-rnd.uniform(0, dur):.1f}s infinite"/>')
    return out


def embed_font(filename, text, family):
    """Subset a font to the given characters and embed it as a base64 WOFF @font-face rule."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    font = TTFont(os.path.join(FONTS, filename))
    opts = subset.Options()
    opts.flavor = "woff"
    opts.layout_features = []
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(set(text + " "))))
    sub.subset(font)
    font.flavor = "woff"
    buf = io.BytesIO()
    font.save(buf)
    return f"@font-face{{font-family:{family};src:url(data:font/woff;base64,{base64.b64encode(buf.getvalue()).decode()}) format('woff')}}"


# ---------------------------------------------------------------------------- data (public only)
QUERY = """query($login:String!){user(login:$login){createdAt
  repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){totalCount nodes{name languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
  }}"""

# Personal public repos whose commit messages may rain on the profile (client and other people's repos stay out).
RAIN_REPOS = ["namma-space-r1", "pdfedit", "ResumeDeck", "Portfolio-V1", "Helios-Music-Player", "fetchathon-3-agent", "Vaultara-GovDoc",
              "mercatora", "Callender-Events", "Aura-PA", "Kalavrndam", "mp3-downloader", "Indias-Got-Latent", "stranger-things",
              "code-and-canvas-blog", "ai-era-infographic", "TheRealLaksh"]
SKIP = re.compile(r"^(chore|merge|revert|vault backup|wip\b|initial commit|update readme\.md$|create readme|add files via upload)|"
                  r"bestow client|handoff|secret|identity|@|https?://|claude", re.I)


def _extra_block():
    """Words to keep off the profile (client names) must not be written into this public repo: they come from the CINE_BLOCK
    environment variable (an optional repo secret in the Action) or from the local, git-ignored file scripts/.cine-block."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cine-block")
    raw = os.environ.get("CINE_BLOCK") or (open(path, encoding="utf-8").read() if os.path.exists(path) else "")
    return re.compile(raw.strip(), re.I) if raw.strip() else None


BLOCK = _extra_block()


def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json",
                                          "User-Agent": "profile-cine", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def public_calendar():
    """The contribution graph exactly as visitors see it (respects the private-contributions setting)."""
    req = urllib.request.Request(f"https://github.com/users/{LOGIN}/contributions", headers={"User-Agent": "profile-cine"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    total = int(re.search(r"([\d,]+)\s+contributions?\s+in the last year", html).group(1).replace(",", ""))
    dates = dict(re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-\d+-\d+)"', html))
    dates = {v: k for k, v in dates.items()}
    counts = {}
    for cell, n in re.findall(r'for="(contribution-day-component-\d+-\d+)"[^>]*>(\d[\d,]*|No) contribution', html):
        if cell in dates:
            counts[dates[cell]] = 0 if n == "No" else int(n.replace(",", ""))
    return total, sorted([k, v] for k, v in counts.items())


def fetch_data():
    u = api("https://api.github.com/graphql", {"query": QUERY, "variables": {"login": LOGIN}})
    if "errors" in u:
        raise SystemExit(u["errors"])
    u = u["data"]["user"]
    total, days = public_calendar()
    sizes = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    langs = [k for k, _ in sorted(sizes.items(), key=lambda kv: -kv[1])][:4]
    commits, seen = [], set()
    for repo in RAIN_REPOS:
        kept = 0
        try:
            rows = api(f"https://api.github.com/repos/{LOGIN}/{repo}/commits?author={LOGIN}&per_page=40")
        except Exception as e:  # repo renamed or empty: skip it
            print("  skip", repo, e)
            continue
        for c in rows:
            msg = c["commit"]["message"].split("\n")[0].strip().rstrip(".")
            key = msg.lower()
            if len(msg) < 8 or SKIP.search(msg) or (BLOCK and BLOCK.search(msg)) or key in seen or kept >= 12:
                continue
            seen.add(key)
            kept += 1
            if len(msg) > 46:
                msg = msg[:46].rsplit(" ", 1)[0].rstrip(",;:")
            commits.append({"repo": repo, "msg": msg, "date": c["commit"]["author"]["date"][:10]})
    commits.sort(key=lambda c: c["date"], reverse=True)
    data = {"built": dt.date.today().isoformat(), "since": u["createdAt"][:4], "repos": u["repositories"]["totalCount"],
            "contributions": total, "langs": langs, "days": days, "commits": commits[:120]}
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    print(f"data: {data['contributions']} contributions, {data['repos']} repos, {len(commits)} commits, langs {langs}")


# ---------------------------------------------------------------------------- 1. opening credits (hero)
def credits(d):
    W, H, T = 1200, 500, 32.0
    tl = Timeline(T)
    n = d["contributions"]
    cx, cy = W / 2, H / 2
    body = ""

    # film leader 3-2-1
    lead = (f'<rect width="{W}" height="{H}" fill="#121212"/>'
            f'<circle cx="{cx}" cy="{cy}" r="58" fill="none" stroke="#2a2a2a" stroke-width="116" pathLength="1" stroke-dasharray="1" '
            f'transform="rotate(-90 {cx} {cy})" style="{tl([(0, "stroke-dashoffset:1"), (.5, "stroke-dashoffset:0"), (.501, "stroke-dashoffset:1"), (1, "stroke-dashoffset:0"), (1.001, "stroke-dashoffset:1"), (1.5, "stroke-dashoffset:0")], "linear")}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="#3a3a3a" stroke-width="2"/><circle cx="{cx}" cy="{cy}" r="126" fill="none" stroke="#3a3a3a" stroke-width="1"/>'
            f'<path d="M{cx - 230} {cy}H{cx + 230}M{cx} {cy - 190}V{cy + 190}" stroke="#3a3a3a" stroke-width="1.5"/>')
    for i, num in enumerate("321"):
        t0 = i * .5
        g, _ = txt(A, num, 150, cx, cy + cap(A, 150) / 2, "#d8d8d8", 0, "m")
        lead += f'<g style="{tl([(0, "opacity:0"), (t0, "opacity:1") if t0 else (0, "opacity:1"), (t0 + .499, "opacity:1"), (t0 + .5, "opacity:0")], "steps(1)")}">{g}</g>'
    body += f'<g style="{tl([(0, "opacity:1"), (1.5, "opacity:1"), (1.52, "opacity:0")], "linear")}">{lead}</g>'

    # scene A: presents
    a1, _ = txt(MB, "THEREALLAKSH", 15, cx, 226, GREY, 9, "m")
    a2, _ = txt(S, "presents", 46, cx, 286, "#e6edf3", 0, "m")
    body += (f'<g style="{tl.fade(1.8, 3.9, .45)}"><g style="transform-origin:{cx}px {cy}px;'
             f'{tl([(1.8, "transform:scale(.96)"), (3.9, "transform:scale(1.03)")], "linear")}">{a1}{a2}</g></g>')

    # scene B: the story in numbers
    b1, _ = txt(S, "a story told in", 38, cx, 214, "#e6edf3", 0, "m")
    b2, _ = txt(A, f"{n:,} CONTRIBUTIONS", 70, cx, 214 + 30 + cap(A, 70), "url(#silver2)", 4, "m")
    body += (f'<g style="{tl.fade(4.1, 6.3, .45)}"><g style="transform-origin:{cx}px {cy}px;'
             f'{tl([(4.1, "transform:scale(.97)"), (6.3, "transform:scale(1.03)")], "linear")}">{b1}{b2}</g></g>')

    # scene C: the name slams in
    name = "LAKSH PRADHWANI"
    size, track = 150, 10
    w = A.width(name, size, track)
    if w > 1040:
        size, track = size * 1040 / w, track * 1040 / w
    ch = cap(A, size)
    base = 268 + ch / 2 - 30
    nm, _ = txt(A, name, size, cx, base, "url(#silver)", track, "m")
    nmd = re.search(r'd="([^"]+)"', nm).group(1)
    slam = 6.6
    shake = tl([(slam - .01, "transform:translate(0,0)"), (slam + .04, "transform:translate(-7px,3px)"), (slam + .08, "transform:translate(6px,-3px)"),
                (slam + .12, "transform:translate(-4px,2px)"), (slam + .18, "transform:translate(2px,-1px)"), (slam + .26, "transform:translate(0,0)")], "linear")
    pop = tl([(slam - .2, "opacity:0;transform:scale(1.32)"), (slam, "opacity:1;transform:scale(1)", "cubic-bezier(.2,.9,.3,1)"),
              (T - 1.2, "opacity:1;transform:scale(1.035)"), (T - .4, "opacity:0;transform:scale(1.035)")], "cubic-bezier(.55,0,.9,.4)")
    shine = tl([(0, "transform:translateX(-400px) skewX(-22deg)"), (slam + .3, "transform:translateX(-400px) skewX(-22deg)"),
                (slam + 1.9, "transform:translateX(1500px) skewX(-22deg)"), (slam + 1.901, "transform:translateX(-400px) skewX(-22deg)"),
                (15, "transform:translateX(-400px) skewX(-22deg)"), (16.6, "transform:translateX(1500px) skewX(-22deg)"),
                (16.601, "transform:translateX(-400px) skewX(-22deg)"), (23.5, "transform:translateX(-400px) skewX(-22deg)"),
                (25.1, "transform:translateX(1500px) skewX(-22deg)")], "cubic-bezier(.45,0,.3,1)")
    ymid = base - ch / 2
    # anamorphic flare
    flare = tl([(slam - .01, "opacity:0;transform:scaleX(0)"), (slam + .05, "opacity:1;transform:scaleX(1)", "cubic-bezier(.1,.9,.2,1)"),
                (slam + 1.6, "opacity:.32;transform:scaleX(1)"), (T - 1.2, "opacity:.26;transform:scaleX(1.05)"), (T - .4, "opacity:0;transform:scaleX(1.05)")])
    body += (f'<g style="transform-origin:{cx}px {ymid}px;{flare};mix-blend-mode:screen">'
             f'<ellipse cx="{cx}" cy="{ymid}" rx="640" ry="14" fill="url(#flare)" opacity=".18"/>'
             f'<ellipse cx="{cx}" cy="{ymid}" rx="620" ry="1.6" fill="url(#flare)"/>'
             f'<circle cx="{cx + 236}" cy="{ymid}" r="46" fill="url(#core)"/></g>')
    body += (f'<g style="{shake}"><g style="transform-origin:{cx}px {ymid}px;{pop}">{nm}'
             f'<g clip-path="url(#nameclip)"><rect x="0" y="{ymid - 120}" width="260" height="240" fill="url(#shine)" style="{shine}"/></g></g></g>')
    # flash on impact
    body += f'<rect width="{W}" height="{H}" fill="#fff" style="{tl([(slam - .02, "opacity:0"), (slam + .02, "opacity:.75"), (slam + .5, "opacity:0")], "ease-out")}"/>'

    # rule + roles + billing block
    ry = base + 46
    body += (f'<rect x="{cx - 260}" y="{ry}" width="520" height="1.2" fill="#8b949e" style="transform-origin:{cx}px {ry}px;'
             f'{tl([(slam + .5, "transform:scaleX(0);opacity:1"), (slam + 1.3, "transform:scaleX(1);opacity:1"), (T - 1.2, "transform:scaleX(1);opacity:1"), (T - .4, "opacity:0")])}"/>')
    roles, _ = txt(M, "FULL-STACK DEVELOPER   /   TECH HEAD AT SHIFTSDEAL   /   ROBOT BUILDER", 15, cx, ry + 38, SOFT, 4, "m")
    body += f'<g style="{tl([(slam + .9, "opacity:0;transform:translateY(10px)"), (slam + 1.6, "opacity:1;transform:translateY(0)"), (T - 1.2, "opacity:1;transform:translateY(0)"), (T - .4, "opacity:0;transform:translateY(0)")])}">{roles}</g>'
    bill1 = "THEREALLAKSH PRESENTS   A LAKSHPRADHWANI.COM PRODUCTION   STARRING RESUMEDECK   NAMMA SPACE   QR ART   VAULTARA   HELIOS"
    bill2 = f"WITH WRECKING BALL AS ITSELF   WRITTEN, DESIGNED AND SHIPPED BY LAKSH PRADHWANI   IN {n:,} CONTRIBUTIONS   TECHFEST IIT BOMBAY 2026 FINALIST"
    b1p, _ = txt(A, bill1, 15, cx, H - 40, "#59616b", 1.2, "m")
    b2p, _ = txt(A, bill2, 15, cx, H - 20, "#59616b", 1.2, "m")
    body += (f'<g style="{tl([(slam + 1.8, "opacity:0"), (slam + 2.8, "opacity:1"), (T - 1.2, "opacity:1"), (T - .4, "opacity:0")])}">'
             f'<g style="transform-origin:{cx}px 0;transform:scaleX(.58)">{b1p}{b2p}</g></g>')
    hud = txt(M, "REEL 01  /  2026", 11, 28, 30, "#484f58", 2)[0] + txt(M, "35MM  /  2.39 : 1", 11, W - 28, 30, "#484f58", 2, "r")[0]
    body += f'<g style="{tl([(slam + 1.5, "opacity:0"), (slam + 2.5, "opacity:1"), (T - 1.2, "opacity:1"), (T - .4, "opacity:0")])}">{hud}</g>'

    # atmosphere: beam, dust, grain, vignette, flicker, fade to black between loops
    gdef, _ = grain_defs()
    vdef, vig = vignette(W, H)
    defs = (gdef + vdef +
            f'<linearGradient id="silver" gradientUnits="userSpaceOnUse" x1="0" y1="{base - ch}" x2="0" y2="{base}">'
            '<stop offset="0" stop-color="#ffffff"/><stop offset=".48" stop-color="#e8ecf0"/><stop offset=".52" stop-color="#8e969f"/><stop offset="1" stop-color="#d9dee3"/></linearGradient>'
            f'<linearGradient id="silver2" gradientUnits="userSpaceOnUse" x1="0" y1="{214 + 30}" x2="0" y2="{214 + 30 + cap(A, 70)}">'
            '<stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#dfe4e9"/><stop offset=".54" stop-color="#8e969f"/><stop offset="1" stop-color="#cfd5db"/></linearGradient>'
            '<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="flare" x1="0" x2="1"><stop offset="0" stop-color="#9fd4ff" stop-opacity="0"/><stop offset=".5" stop-color="#e8f5ff" stop-opacity="1"/><stop offset="1" stop-color="#9fd4ff" stop-opacity="0"/></linearGradient>'
            '<radialGradient id="core"><stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset=".3" stop-color="#cfe9ff" stop-opacity=".35"/><stop offset="1" stop-color="#9fd4ff" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="haze"><stop offset="0" stop-color="#fff" stop-opacity=".13"/><stop offset=".6" stop-color="#fff" stop-opacity=".04"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="nameclip"><path d="{nmd}"/></clipPath>')
    scene = (f'<rect width="{W}" height="{H}" fill="#050505"/>'
             f'<ellipse cx="{cx}" cy="-60" rx="560" ry="330" fill="url(#haze)" style="animation:twk 7s ease-in-out infinite"/>'
             + dust(46, W, H, 5, (200, 0, 1000, H)) + body)
    out = (f'<g style="animation:flick 4.3s linear infinite">{scene}</g>{vig}{grain_layer(W, H, .075)}'
           f'<rect width="{W}" height="{H}" fill="#000" style="{tl([(0, "opacity:1"), (.15, "opacity:0"), (T - .9, "opacity:0"), (T - .1, "opacity:1")], "linear")}"/>')
    return doc(W, H, out, defs, GRAIN_CSS + "".join(tl.css), f"Opening credits: Laksh Pradhwani, {n:,} contributions")


# ---------------------------------------------------------------------------- 2. holo ID card (about)
def wrap(text, n):
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 <= n:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def star4(x, y, r):
    k = r * .28
    return f"M{x} {y - r}Q{x + k} {y - k} {x + r} {y}Q{x + k} {y + k} {x} {y + r}Q{x - k} {y + k} {x - r} {y}Q{x - k} {y - k} {x} {y - r}Z"


def holo(d):
    W, H = 1200, 560
    x0, y0, cw, chh = 150, 40, 340, 480
    ccx, ccy = x0 + cw / 2, y0 + chh / 2
    n = d["contributions"]
    days = [c for _, c in d["days"]][-364:]
    weeks = [sum(days[i:i + 7]) for i in range(0, len(days), 7)]

    # card art: the year as a mountain range, with the day grid under it
    ax, ay, aw, ah = x0 + 24, y0 + 100, cw - 48, 150
    peak = max(weeks) or 1
    pts = [(ax + 6 + (aw - 12) * i / (len(weeks) - 1), ay + 104 - 74 * (v / peak) ** .7) for i, v in enumerate(weeks)]
    ridge = f"M{ax} {ay + 104}L" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + f"L{ax + aw} {ay + 104}Z"
    ridge_line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    cell, gap = 4.3, 1.05
    gx0 = ax + (aw - 52 * (cell + gap)) / 2
    grid = ""
    mx = max(days) or 1
    for i, c in enumerate(days[-364:]):
        col, row = divmod(i, 7)
        lvl = 0 if c == 0 else .3 + .7 * min(1, (c / mx) ** .5)
        grid += f'<rect x="{gx0 + col * (cell + gap):.1f}" y="{ay + 112 + row * (cell + gap):.1f}" width="{cell}" height="{cell}" rx=".8" fill="#fff" opacity="{max(lvl, .07):.2f}"/>'
    art = (f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="8" fill="#06070a" stroke="#3a4049"/>'
           f'<path d="{ridge}" fill="url(#ridgefill)"/><path d="{ridge_line}" fill="none" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/>{grid}'
           + txt(MB, f"PEAK WEEK {peak}", 9, ax + 10, ay + 17, "#c9d1d9", 1.5)[0] + txt(M, "LAST 52 WEEKS", 9, ax + aw - 10, ay + 17, "#6e7681", 1.5, "r")[0])

    face = ""
    nm, _ = txt(A, "LAKSH PRADHWANI", 30, x0 + 26, y0 + 62, "#ffffff", .6)
    nmd = re.search(r'd="([^"]+)"', nm).group(1)
    face += nm
    face += txt(MB, f"{n:,} XP", 13, x0 + cw - 26, y0 + 60, "#ffffff", .5, "r")[0]
    face += txt(M, "FULL-STACK  /  ML  /  ROBOTICS", 10.5, x0 + 26, y0 + 84, GREY, 2.2)[0]
    face += art
    face += txt(M, "Card art: every day of the last year, one square each.", 9, x0 + 26, y0 + 268, DIM)[0]
    abil = [("Ship it", "Full-stack apps with CMS admins, payments and auth, in production."),
            ("Sim to real", "Trains a ball robot in sim, then builds it. Techfest 2026 finalist.")]
    y = y0 + 300
    for title, desc in abil:
        face += (f'<circle cx="{x0 + 34}" cy="{y - 5}" r="7" fill="none" stroke="#fff" stroke-width="1.3"/><circle cx="{x0 + 34}" cy="{y - 5}" r="2.6" fill="#fff"/>'
                 + txt(MB, title, 14, x0 + 50, y, "#ffffff")[0])
        for k, ln in enumerate(wrap(desc, 43)):
            face += txt(M, ln, 10.5, x0 + 50, y + 19 + k * 15, SOFT)[0]
        y += 54
    face += f'<rect x="{x0 + 24}" y="{y0 + 404}" width="{cw - 48}" height="1" fill="#3a4049"/>'
    cols = [("REPOS", str(d["repos"])), ("TOP LANGUAGE", d["langs"][0]), ("ON GITHUB", f"SINCE {d['since']}")]
    for k, (lab, val) in enumerate(cols):
        x = x0 + 26 + (0, 74, 190)[k]
        face += txt(M, lab, 8.5, x, y0 + 425, GREY, 1.5)[0] + txt(MB, val, 14, x, y0 + 445, "#ffffff")[0]
    face += txt(M, "NO. 001/001  HOLO RARE", 8.5, x0 + 26, y0 + 466, DIM, 1.5)[0] + txt(M, f"{d['built'][:4]} THEREALLAKSH", 8.5, x0 + cw - 26, y0 + 466, DIM, 1.5, "r")[0]

    rnd = random.Random(8)
    sparks = "".join(f'<path d="{star4(rnd.uniform(x0 + 20, x0 + cw - 20), rnd.uniform(y0 + 20, y0 + chh - 20), rnd.choice([2.5, 3.5, 4.5]))}" fill="#fff" '
                     f'style="animation:twk {rnd.uniform(1.6, 3.6):.1f}s ease-in-out {-rnd.uniform(0, 3):.1f}s infinite"/>' for _ in range(9))
    card = (f'<rect x="{x0}" y="{y0}" width="{cw}" height="{chh}" rx="18" fill="url(#cardbg)"/>'
            f'<g clip-path="url(#cardclip)">'
            f'<rect x="{x0}" y="{y0}" width="{cw}" height="{chh}" fill="url(#foil)"/>'
            f'{face}'
            f'<rect x="{x0 - cw}" y="{y0}" width="{cw * 3}" height="{chh}" fill="url(#holo)" opacity=".2" style="mix-blend-mode:screen;animation:sheen 7s ease-in-out infinite"/>'
            f'<g style="mix-blend-mode:multiply"><g clip-path="url(#artclip)"><rect x="{x0 - cw}" y="{y0}" width="{cw * 3}" height="{chh}" fill="url(#holo)" style="animation:sheen 7s ease-in-out infinite"/></g></g>'
            f'<rect x="{x0 - 160}" y="{y0 - 20}" width="150" height="{chh + 40}" fill="url(#glare)" style="animation:glare 7s ease-in-out infinite"/>'
            f'{sparks}</g>'
            f'<rect x="{x0 + 1.25}" y="{y0 + 1.25}" width="{cw - 2.5}" height="{chh - 2.5}" rx="17" fill="none" stroke="url(#edge)" stroke-width="2.5"/>'
            f'<rect x="{x0 + 12}" y="{y0 + 12}" width="{cw - 24}" height="{chh - 24}" rx="10" fill="none" stroke="#2d333b"/>')
    card = f'<g style="transform-origin:{ccx}px {ccy}px;animation:tilt 7s ease-in-out infinite">{card}</g>'

    # the intro beside the card
    tx = 580
    side = txt(MB, "SCENE 01  /  ORIGIN", 12, tx, 110, GREY, 6)[0]
    side += f'<g style="animation:rise .7s ease-out .2s both">{txt(S, "Hello, I am Laksh.", 54, tx, 172, "#ffffff")[0]}</g>'
    para = ("Full-stack developer and tech head at ShiftsDeal. I build company websites with CMS admin panels as a freelancer, "
            "ship my own products like ResumeDeck and QR Art, and build robots: Wrecking Ball is a Techfest IIT Bombay 2026 finalist. "
            "Studying data science and AI on the way to ML engineering.")
    lines = wrap(para, 54)
    for i, ln in enumerate(lines):
        side += f'<g style="animation:rise .6s ease-out {.5 + i * .12:.2f}s both">{txt(M, ln, 16, tx, 226 + i * 30, SOFT)[0]}</g>'
    yq = 226 + len(lines) * 30 + 28
    q, qw = txt(M, "# ready to build something together?", 14, tx, yq, DIM)
    side += f'<g style="animation:rise .6s ease-out {.6 + len(lines) * .12:.2f}s both">{q}</g>'
    side += f'<rect x="{tx + qw + 6:.0f}" y="{yq - 13}" width="8" height="16" fill="{WHITE}" style="animation:blink 1.1s steps(1) 2s infinite"/>'

    gdef, _ = grain_defs()
    vdef, vig = vignette(W, H, .7)
    defs = (gdef + vdef +
            f'<clipPath id="cardclip"><rect x="{x0}" y="{y0}" width="{cw}" height="{chh}" rx="18"/></clipPath>'
            f'<clipPath id="artclip"><rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="8"/><path d="{nmd}"/></clipPath>'
            '<linearGradient id="cardbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1b1e24"/><stop offset=".55" stop-color="#0e1014"/><stop offset="1" stop-color="#16181d"/></linearGradient>'
            '<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4f6f8"/><stop offset=".3" stop-color="#6b737c"/><stop offset=".55" stop-color="#e6eaee"/><stop offset=".8" stop-color="#596069"/><stop offset="1" stop-color="#d0d6dc"/></linearGradient>'
            '<linearGradient id="holo" x1="0" x2="1" y1="0" y2=".35">' + "".join(f'<stop offset="{i / 12:.3f}" stop-color="{c}"/>' for i, c in enumerate(
                ["#00e5ff", "#7c4dff", "#ff4f9a", "#ffd54f", "#64ffda", "#00b0ff", "#b388ff", "#ff80ab", "#ffe57f", "#69f0ae", "#00e5ff", "#7c4dff", "#ff4f9a"])) + '</linearGradient>'
            '<linearGradient id="glare" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="ridgefill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity=".04"/></linearGradient>'
            '<pattern id="foil" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><path d="M0 0V7" stroke="#fff" stroke-opacity=".035" stroke-width="1"/></pattern>'
            '<radialGradient id="spot" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".11"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    css = (GRAIN_CSS +
           "@keyframes tilt{0%,100%{transform:translateY(0) skewY(2.6deg) scaleX(.95)}25%{transform:translateY(-5px) skewY(0) scaleX(1)}"
           "50%{transform:translateY(-9px) skewY(-2.6deg) scaleX(.95)}75%{transform:translateY(-5px) skewY(0) scaleX(1)}}"
           f"@keyframes sheen{{0%,100%{{transform:translateX({-cw * .9:.0f}px)}}50%{{transform:translateX({cw * .9:.0f}px)}}}}"
           f"@keyframes glare{{0%,100%{{transform:translateX(0) skewX(-18deg)}}50%{{transform:translateX({cw + 320}px) skewX(-18deg)}}}}"
           "@keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}"
           "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}")
    body = (f'<rect width="{W}" height="{H}" fill="#050506"/><ellipse cx="{ccx}" cy="{ccy}" rx="330" ry="300" fill="url(#spot)"/>'
            + dust(24, W, H, 9, (60, 20, 600, 540)) + card + side + vig + grain_layer(W, H, .05))
    return doc(W, H, body, defs, css, "Holographic ID card for Laksh Pradhwani with real GitHub stats, and a short intro")


# ---------------------------------------------------------------------------- 3. commit rain (numbers)
def rain(d):
    W, H = 1200, 460
    rnd = random.Random(21)
    msgs = [c["msg"] for c in d["commits"]] or ["no commits yet"]
    latest = d["commits"][0] if d["commits"] else {"msg": "", "repo": "", "date": d["built"]}
    n = d["contributions"]
    family = "dmr"
    used = "".join(msgs) + "0123456789"
    layers = [(28, 10, 12, (13, 18), .28), (20, 12, 14.5, (9, 13), .5), (11, 15, 18, (6, 9), .95)]
    cols = ""
    k = 0
    for count, size, lh, (s0, s1), op in layers:
        xs = sorted(rnd.uniform(14, W - 14) for _ in range(count))
        for x in xs:
            msg = msgs[k % len(msgs)][:34]
            k += 1
            h = len(msg) * lh
            dur = rnd.uniform(s0, s1)
            spans = "".join(f'<tspan x="{x:.0f}" y="{(i + 1) * lh:.1f}">{ch if ch != " " else "&#160;"}</tspan>' for i, ch in enumerate(msg[:-1]))
            head = msg[-1] if msg[-1] != " " else "."
            cols += (f'<g style="--h:{-h - 20:.0f}px;animation:fall {dur:.1f}s linear {-rnd.uniform(0, dur):.1f}s infinite" opacity="{op}">'
                     f'<text font-family="{family}" font-size="{size}" text-anchor="middle" fill="url(#trail)">{spans}</text>'
                     f'<text font-family="{family}" font-size="{size}" text-anchor="middle" fill="#fff" x="{x:.0f}" y="{len(msg) * lh:.1f}">{head}</text></g>')

    # odometer counter
    digits = f"{n:,}"
    size = 128
    ch = cap(A, size)
    adv = A.width("0", size, 4)
    comma_w = A.width(",", size, 4)
    total_w = sum(comma_w if c == "," else adv for c in digits)
    x = W / 2 - total_w / 2
    base = 214
    odo = ""
    clips = ""
    dn = 0
    for i, c in enumerate(digits):
        if c == ",":
            odo += txt(A, ",", size, x, base, "url(#chrome)", 0)[0]
            x += comma_w
            continue
        target = int(c)
        step = ch * 1.25
        strip = "".join(txt(A, str(v % 10), size, x + adv / 2 - 2, base + j * step, "url(#chrome)", 0, "m")[0] for j, v in enumerate(range(20 + target + 1)))
        end = -(20 + target) * step
        clips += f'<clipPath id="od{i}"><rect x="{x - 4:.0f}" y="{base - ch - 6:.0f}" width="{adv + 4:.0f}" height="{ch + 12:.0f}"/></clipPath>'
        odo += (f'<g clip-path="url(#od{i})"><g style="--e:{end:.0f}px;animation:roll {2.2 + dn * .35:.2f}s cubic-bezier(.12,.75,.2,1) .4s both">'
                f'<g style="transform:translateY(0)">{strip}</g></g></g>')
        x += adv
        dn += 1
    label, _ = txt(S, "contributions in the last year", 30, W / 2, base + 52, "#e6edf3", 0, "m")
    lt, lw = txt(MB, "LATEST", 11, 0, 0, GREY, 3)
    line = f'{latest["msg"]}  /  {latest["repo"]}  /  {dt.date.fromisoformat(latest["date"]).strftime("%d %b %Y")}'
    lm, lmw = txt(M, line, 14, 0, 0, SOFT)
    total = lw + 16 + lmw
    lx = W / 2 - total / 2
    latest_svg = (f'<g transform="translate({lx:.0f} {base + 96})">{lt}<g transform="translate({lw + 16:.0f} 0)">{lm}</g></g>')
    centre = (f'<ellipse cx="{W / 2}" cy="{base + 10}" rx="470" ry="190" fill="url(#plate)"/>'
              f'{clips and ""}<g style="animation:fadein .8s ease-out .2s both">{odo}</g>'
              f'<g style="animation:fadein .8s ease-out 1.6s both">{label}</g><g style="animation:fadein .8s ease-out 2.4s both">{latest_svg}</g>')
    hud = (txt(MB, "SCENE 05  /  THE NUMBERS", 12, 28, 34, GREY, 6)[0]
           + txt(M, "PUBLIC REPOS", 10, W - 28, 34, DIM, 1.5, "r")[0]
           + txt(MB, "LIVE", 12, W - 28 - M.width("PUBLIC REPOS", 10, 1.5) - 18, 34, WHITE, 3, "r")[0]
           + f'<circle cx="{W - 28 - M.width("PUBLIC REPOS", 10, 1.5) - 18 - MB.width("LIVE", 12, 3) - 10:.0f}" cy="30" r="3.6" fill="#ff4b4b" style="animation:breathe 1.6s ease-in-out infinite"/>'
           + txt(M, f"{len(msgs)} REAL COMMIT MESSAGES  /  UPDATED {d['built']}", 10, W - 28, H - 22, "#484f58", 1.5, "r")[0])
    gdef, _ = grain_defs()
    vdef, vig = vignette(W, H, .75)
    defs = (gdef + vdef + clips +
            '<linearGradient id="trail" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8b949e" stop-opacity="0"/><stop offset=".7" stop-color="#9aa4ae" stop-opacity=".55"/><stop offset="1" stop-color="#e6edf3" stop-opacity=".9"/></linearGradient>'
            '<radialGradient id="plate"><stop offset="0" stop-color="#050506" stop-opacity=".97"/><stop offset=".6" stop-color="#050506" stop-opacity=".85"/><stop offset="1" stop-color="#050506" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="chrome" gradientUnits="userSpaceOnUse" x1="0" y1="{base - ch}" x2="0" y2="{base}"><stop offset="0" stop-color="#ffffff"/><stop offset=".48" stop-color="#e8ecf0"/><stop offset=".52" stop-color="#8e969f"/><stop offset="1" stop-color="#d9dee3"/></linearGradient>')
    css = (embed_font("DMMono-Regular.ttf", used, family) + GRAIN_CSS +
           f"@keyframes fall{{from{{transform:translateY(var(--h))}}to{{transform:translateY({H + 30}px)}}}}"
           "@keyframes roll{from{transform:translateY(0)}to{transform:translateY(var(--e))}}"
           "@keyframes fadein{from{opacity:0}to{opacity:1}}"
           "@keyframes breathe{0%,100%{opacity:.35}50%{opacity:1}}"
           "@keyframes bolt{0%,86%,100%{opacity:0}87%{opacity:.22}88%{opacity:0}89.5%{opacity:.12}92%{opacity:0}}")
    body = (f'<rect width="{W}" height="{H}" fill="#050506"/><g>{cols}</g>{centre}{hud}'
            f'<rect width="{W}" height="{H}" fill="#dfefff" style="animation:bolt 11s linear 4s infinite" opacity="0"/>{vig}{grain_layer(W, H, .05)}')
    return doc(W, H, body, defs, css, f"Commit rain: {n:,} contributions in the last year, latest commit {latest['msg']}")


# ---------------------------------------------------------------------------- 4. scene slates (section headings)
def slate(num, title, note):
    W, H = 1200, 150
    cx = W / 2
    small, _ = txt(MB, f"SCENE {num:02d}", 12, cx, 42, GREY, 7, "m")
    big, bw = txt(A, title.upper(), 46, cx, 42 + 18 + cap(A, 46), "url(#chromes)", 5, "m")
    sub, _ = txt(M, note, 12, cx, H - 24, DIM, 1.5, "m")
    shine = f'<g clip-path="url(#tclip)"><rect x="0" y="40" width="160" height="80" fill="url(#shine)" style="animation:sl 6s cubic-bezier(.45,0,.3,1) 1s infinite"/></g>'
    d_ = re.search(r'd="([^"]+)"', big).group(1)
    lines = (f'<rect x="{cx - bw / 2 - 210:.0f}" y="{60 + cap(A, 46) / 2:.0f}" width="170" height="1" fill="#3a4049" style="transform-origin:{cx - bw / 2 - 40:.0f}px 0;animation:grow 1s ease-out .3s both"/>'
             f'<rect x="{cx + bw / 2 + 40:.0f}" y="{60 + cap(A, 46) / 2:.0f}" width="170" height="1" fill="#3a4049" style="transform-origin:{cx + bw / 2 + 40:.0f}px 0;animation:grow 1s ease-out .3s both"/>')
    defs = (f'<clipPath id="tclip"><path d="{d_}"/></clipPath>'
            f'<linearGradient id="chromes" gradientUnits="userSpaceOnUse" x1="0" y1="60" x2="0" y2="{60 + cap(A, 46)}"><stop offset="0" stop-color="#ffffff"/><stop offset=".48" stop-color="#e8ecf0"/><stop offset=".52" stop-color="#8e969f"/><stop offset="1" stop-color="#d9dee3"/></linearGradient>'
            '<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    css = ("@keyframes sl{0%{transform:translateX(-200px) skewX(-22deg)}35%,100%{transform:translateX(1400px) skewX(-22deg)}}"
           "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}")
    body = (f'<rect width="{W}" height="{H}" fill="#050506"/>{lines}<g style="animation:rise .6s ease-out both">{small}</g>'
            f'<g style="animation:rise .7s ease-out .15s both">{big}{shine}</g><g style="animation:rise .6s ease-out .4s both">{sub}</g>')
    return doc(W, H, body, defs, css, f"Scene {num}: {title}")


# ---------------------------------------------------------------------------- 5. rolling end credits (footer)
def end(d):
    W, H = 1200, 420
    cx = W / 2
    rows = [
        ("Directed, written and shipped by", "Laksh Pradhwani"),
        ("Starring", "ResumeDeck   Namma Space   QR Art   Portfolio"),
        ("Also starring", "Vaultara   Helios   CaliBridge   pdfedit"),
        ("Special appearance", "Wrecking Ball, Techfest IIT Bombay 2026 finalist"),
        ("Languages", "   ".join(d["langs"])),
        ("Contributions", f'{d["contributions"]:,} in the last year'),
        ("Produced with", "ShiftsDeal   Bestow"),
        ("On GitHub since", d["since"]),
        ("Shot on location", "India"),
        ("Reach the director", "lakshpradhwani.com   linkedin.com/in/laksh-pradhwani"),
    ]
    y = H + 40
    roll = txt(S, "a film by", 28, cx, y, "#c9d1d9", 0, "m")[0]
    y += 62
    roll += txt(A, "LAKSH PRADHWANI", 58, cx, y, "url(#chromee)", 5, "m")[0]
    gy = y
    y += 80
    for role, who in rows:
        roll += txt(M, role.upper(), 12, cx - 22, y, GREY, 2.5, "r")[0] + txt(MB, who, 16, cx + 22, y + 1, WHITE)[0]
        y += 44
    y += 50
    roll += txt(A, "THANKS FOR WATCHING", 40, cx, y, WHITE, 4, "m")[0]
    y += 34
    roll += txt(M, "THEREALLAKSH  /  REEL 01  /  " + d["built"][:4], 11, cx, y, DIM, 3, "m")[0]
    total = y + 60
    dur = total / 26
    defs = (f'<linearGradient id="chromee" gradientUnits="userSpaceOnUse" x1="0" y1="{gy - cap(A, 58)}" x2="0" y2="{gy}"><stop offset="0" stop-color="#ffffff"/><stop offset=".48" stop-color="#e8ecf0"/><stop offset=".52" stop-color="#8e969f"/><stop offset="1" stop-color="#d9dee3"/></linearGradient>'
            '<linearGradient id="fadev" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".22" stop-color="#fff"/><stop offset=".78" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="fade"><rect width="{W}" height="{H}" fill="url(#fadev)"/></mask>')
    gdef, _ = grain_defs()
    vdef, vig = vignette(W, H, .6)
    css = GRAIN_CSS + f"@keyframes roll{{from{{transform:translateY(0)}}to{{transform:translateY({-total:.0f}px)}}}}"
    body = (f'<rect width="{W}" height="{H}" fill="#050506"/>' + dust(20, W, H, 13)
            + f'<g mask="url(#fade)"><g style="animation:roll {dur:.1f}s linear infinite">{roll}</g></g>{vig}{grain_layer(W, H, .05)}')
    return doc(W, H, body, gdef + vdef + defs, css, "End credits: a film by Laksh Pradhwani. Thanks for watching.")


# ---------------------------------------------------------------------------- run
def main():
    if sys.argv[1:] == ["data"]:
        fetch_data()
        return
    d = json.load(open(DATA, encoding="utf-8"))
    print("drawing assets/cine from data built", d["built"])
    save("credits.svg", credits(d))
    save("holo.svg", holo(d))
    save("rain.svg", rain(d))
    save("scene-work.svg", slate(2, "The work", "every project below is the live site, playing right now"))
    save("scene-now.svg", slate(3, "Now", "what is on the desk this month"))
    save("scene-path.svg", slate(4, "The path", "how it got here"))
    save("end.svg", end(d))


if __name__ == "__main__":
    main()
