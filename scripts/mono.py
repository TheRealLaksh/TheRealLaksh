"""Live GitHub numbers for the profile README (stats.svg, activity.svg), in the bento style of scripts/bento.py.

    GITHUB_TOKEN=... python scripts/mono.py stats   # also run by the Action twice a day
"""
import datetime as dt
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from typo import Face, reveal, txt, typed  # noqa: E402

M, MB = Face("DMMono-Regular.ttf"), Face("DMMono-Medium.ttf")
ICONS = json.load(open(os.path.join(os.path.dirname(__file__), "icons.json")))
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "mono")

CARD, LINE, WHITE, GREY, DIM, SOFT = "#000000", "#30363d", "#f0f6fc", "#8b949e", "#6e7681", "#c9d1d9"

CSS = (
    "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}"
    "@keyframes fade{from{opacity:0}to{opacity:1}}"
    "@keyframes pop{from{opacity:0;transform:scale(.7)}to{opacity:1;transform:scale(1)}}"
    "@keyframes twk{0%,100%{opacity:.15}50%{opacity:.95}}"
    "@keyframes drift{0%,100%{transform:translateX(0)}50%{transform:translateX(46px)}}"
    "@keyframes flow{to{stroke-dashoffset:-60}}"
    "@keyframes spin{to{transform:rotate(360deg)}}"
    "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
    "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
    "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
    "@keyframes runner{from{stroke-dashoffset:0}to{stroke-dashoffset:-1}}"
    "@keyframes sweep{0%{transform:translateX(-220px)}60%,100%{transform:translateX(1320px)}}"
    "@keyframes hline{0%{transform:translateX(0)}60%,100%{transform:translateX(1010px)}}"
    "@keyframes iconpulse{0%,100%{transform:scale(1)}50%{transform:scale(1.18)}}"
    "@keyframes breathe{0%,100%{opacity:.5}50%{opacity:1}}"
    "@keyframes sway{0%,100%{transform:translateX(-12px)}50%{transform:translateX(12px)}}"
    "@keyframes shoot1{0%{transform:translate(1040px,40px);opacity:0}1%{opacity:1}8%{transform:translate(720px,150px);opacity:0}100%{opacity:0}}"
    "@keyframes shoot2{0%{transform:translate(520px,20px);opacity:0}1%{opacity:1}7%{transform:translate(260px,110px);opacity:0}100%{opacity:0}}"
    "@keyframes scanrows{from{transform:translateY(0)}to{transform:translateY(var(--d))}}"
)


def doc(w, h, body, defs="", css="", label=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f'<style>{CSS}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><defs>{defs}</defs>{body}</svg>')


def save(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)


def box(x, y, w, h, r=8, fill=CARD, stroke=LINE):
    return f'<rect x="{x + .75}" y="{y + .75}" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'


HL = ('<linearGradient id="hl"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/>'
      '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')


def runner(w, h, r=8, delay=0, dur=9, op=.5):
    """A short light that travels around a card's border."""
    return (f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="none" stroke="#fff" stroke-opacity="{op}" stroke-width="1.5" '
            f'pathLength="1" stroke-dasharray=".12 .88" style="animation:runner {dur}s linear {delay}s infinite"/>')


# ---------------------------------------------------------------------------- live stats
QUERY = """query($login:String!){user(login:$login){
  repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){totalCount nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
  repositoriesContributedTo(first:1,includeUserRepositories:false,contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}
  contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login):
    import urllib.request
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def streaks(days):
    today = dt.date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    best, run, best_end = 0, 0, None
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        if run > best:
            best, best_end = run, d["date"]
    i = len(days) - 1
    if i >= 0 and days[i]["contributionCount"] == 0:
        i -= 1
    cur = 0
    while i >= 0 and days[i]["contributionCount"]:
        cur += 1
        i -= 1
    cur_end = days[-1]["date"] if cur else None
    fmt = lambda s, n: (dt.date.fromisoformat(s) - dt.timedelta(days=n - 1)).strftime("%b %d") + " - " + dt.date.fromisoformat(s).strftime("%b %d") if s and n else "no streak yet"
    return cur, fmt(cur_end, cur), best, fmt(best_end, best)


def stats(login="TheRealLaksh"):
    u = fetch(login)
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    active = sum(1 for d in days if d["contributionCount"])
    cur, cur_r, best, best_r = streaks(days)
    first = dt.date.fromisoformat(days[0]["date"]).strftime("%b %Y")

    # bento tiles: four live numbers
    ACC, PAPER, R = "#a8b8ff", "#f0f6fc", 12
    tiles = [(f'{cal["totalContributions"]:,}', "contributions", f"{first} to today"),
             (str(active), "active days", "in the last year"),
             (str(cc["totalCommitContributions"]), "commits", "in the last year"),
             (str(u["repositories"]["totalCount"]), "public repos", f"{stars} stars")]
    tw, gap = (1200 - 3 * 20) / 4, 20
    tl = ""
    for i, (num, lab, sub) in enumerate(tiles):
        x = i * (tw + gap)
        tl += (f'<g transform="translate({x:.1f} 0)">{box(0, 0, tw, 150, R)}'
               + txt(MB, num, 40, 28, 72, ACC if i == 0 else PAPER)[0] + txt(M, lab, 14, 28, 106, SOFT)[0] + txt(M, sub, 12, 28, 128, DIM)[0] + "</g>")
    save("stats.svg", doc(1200, 150, tl, label=f'{cal["totalContributions"]} contributions, {active} active days, {cc["totalCommitContributions"]} commits, {u["repositories"]["totalCount"]} public repos in the last year'))

    # activity: contributions by month (last 12 months) + top languages
    last_day = dt.date.today().isoformat()
    by_month = {}
    for d in days:
        if d["date"] <= last_day:
            by_month[d["date"][:7]] = by_month.get(d["date"][:7], 0) + d["contributionCount"]
    months = sorted(by_month)[-12:]
    vals = [by_month[m] for m in months]
    mx = max(max(vals), 1)
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000) if mx / s <= 5)
    top = ((mx + step - 1) // step) * step
    CWD = 770
    X0, X1, Y0, Y1 = 70, CWD - 30, 84, 250
    slot = (X1 - X0) / len(vals)
    bw = min(30, slot * .58)
    grid = ""
    for g in range(0, top + 1, step):
        y = Y1 - (Y1 - Y0) * g / top
        grid += f'<path d="M{X0} {y:.1f}H{X1}" stroke="{LINE}" stroke-dasharray="2 6"/>' + txt(M, str(g), 11, X0 - 12, y + 4, DIM, 0, "r")[0]
    bars = ""
    for i, (m, v) in enumerate(zip(months, vals)):
        cx = X0 + slot * (i + .5)
        h = (Y1 - Y0) * v / top
        lab = dt.date.fromisoformat(m + "-01").strftime("%b")
        cur_m = i == len(vals) - 1
        bars += (f'<rect x="{cx - bw / 2:.1f}" y="{Y1 - h:.1f}" width="{bw:.1f}" height="{max(h, 1.5):.1f}" rx="4" fill="{ACC if cur_m else "#484f58"}" '
                 f'style="transform-box:fill-box;transform-origin:50% 100%;animation:growy .8s ease-out {i * .05:.2f}s both"><title>{lab}: {v}</title></rect>'
                 + (txt(MB, str(v), 11.5, cx, Y1 - h - 8, ACC if cur_m else SOFT, 0, "m")[0] if v else "") + txt(M, lab, 11, cx, Y1 + 22, ACC if cur_m else GREY, 0, "m")[0])
    chart = box(0, 0, CWD, 300, R) + txt(M, "contributions by month", 13, 30, 44, GREY)[0] + txt(M, "last 12 months", 12, CWD - 30, 44, DIM, 0, "r")[0] + grid + bars
    sizes = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    topl = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    tot = sum(sizes.values()) or 1
    LW = 1200 - CWD - 20
    langs = box(0, 0, LW, 300, R) + txt(M, "languages", 13, 30, 44, GREY)[0] + txt(M, "public repos", 12, LW - 30, 44, DIM, 0, "r")[0]
    for i, (name, v) in enumerate(topl):
        y = 88 + i * 34
        pct = 100 * v / tot
        bar_w = LW - 60
        langs += (txt(MB, name, 13, 30, y, PAPER)[0] + txt(M, f"{pct:.1f}%", 12.5, LW - 30, y, GREY, 0, "r")[0]
                  + f'<rect x="30" y="{y + 9}" width="{bar_w}" height="4" rx="2" fill="{LINE}"/>'
                  f'<rect x="30" y="{y + 9}" width="{max(bar_w * pct / 100, 3):.1f}" height="4" rx="2" fill="{ACC if i == 0 else SOFT}" style="transform-box:fill-box;transform-origin:0 50%;animation:grow .9s ease-out {i * .1:.1f}s both"/>')
    css2 = "@keyframes growy{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
    save("activity.svg", doc(1200, 300, f'<g>{chart}</g><g transform="translate({CWD + 20} 0)">{langs}</g>', css=css2, label="Contributions by month and top languages"))
    print("stats built", cal["totalContributions"], active)


if __name__ == "__main__":
    stats()
