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
                  r"futran|cryogas|repoly|vcan|bestow client|@|https?://|claude", re.I)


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
        try:
            rows = api(f"https://api.github.com/repos/{LOGIN}/{repo}/commits?author={LOGIN}&per_page=40")
        except Exception as e:  # repo renamed or empty: skip it
            print("  skip", repo, e)
            continue
        for c in rows:
            msg = c["commit"]["message"].split("\n")[0].strip().rstrip(".")
            key = msg.lower()
            if len(msg) < 8 or SKIP.search(msg) or key in seen:
                continue
            seen.add(key)
            commits.append({"repo": repo, "msg": msg[:58], "date": c["commit"]["author"]["date"][:10]})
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


# ---------------------------------------------------------------------------- run
def main():
    if sys.argv[1:] == ["data"]:
        fetch_data()
        return
    d = json.load(open(DATA, encoding="utf-8"))
    print("drawing assets/cine from data built", d["built"])
    save("credits.svg", credits(d))


if __name__ == "__main__":
    main()
