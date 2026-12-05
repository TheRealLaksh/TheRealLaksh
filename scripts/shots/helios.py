"""Helios card, reshot 6 Dec 2026: the player's own UI, not a page scroll. One continuous take on https://musicplayerlaksh.netlify.app.

Story (every frame is the live site doing the real thing):
  1. Landing ("Music, in full light.", the ring and the cover wall) -> click Open player.
  2. The player's Home: greeting, "Jump back in" hero, quick tiles (hovered), then the rails scroll up; covers are hovered.
  3. Click a cover (Faasle): the whole interface takes the cover's colour, the bar shows the waveform and the library marks it playing.
  4. F opens Now playing full screen: cover, live spectrum, waveform, Up next. Tune opens, the Vortex ambience is picked.
  5. Next track twice: the interface recolours to each new cover. Back to Home, the command palette (Ctrl+K) takes a search.
  6. The take resets the app (clears its own local storage, reloads the landing page) so it ends where it began and the loop has no jump.

Private/safe: public music demo of Laksh's own site; nothing is uploaded or downloaded; the site's storage is only cleared in the throwaway
filming browser. Audio is real but the card is a silent WebP.

Pacing: a fixed real-time budget per captured frame; script-driven scroll, typing and virtual camera. The page clock is NOT slowed (see film()).
"""
import os
import sys
import time
from io import BytesIO

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from resumedeck import make_camera  # noqa: E402

URL = "https://musicplayerlaksh.netlify.app"
TITLE = "Helios"
DESC = "A music player that listens back: the whole UI takes the colour of every cover. 71 tracks, 3 languages."
PREP = None

FPS = 12
DISSOLVE = 5
BUDGET = 0.34
OUT_W, OUT_H = 1424, 800
VW, VH = 1280, 720

W = (1.0, 0, 0)
LAND = (1.2, 140, 40)
HOME = (1.3, 290, 70)
RAIL = (1.2, 213, 90)
BAR = (1.45, 0, 305)
FS = (1.12, 0, 40)
FS_R = (1.5, 427, 0)
TUNE = (1.35, 332, 0)
PAL = (1.5, 213, 60)                           # the command palette


def crop(img, pose):
    z, x0, y0 = pose
    s = img.size[0] / VW
    w, h = VW / z, VH / z
    x0 = min(max(x0, 0), VW - w)
    y0 = min(max(y0, 0), VH - h)
    return img.resize((OUT_W, OUT_H), Image.LANCZOS, box=(x0 * s, y0 * s, (x0 + w) * s, (y0 + h) * s))


def film(page):
    rate = round((1 / FPS) / BUDGET, 4)
    # No CDP Animation.setPlaybackRate here (unlike pdfedit): with the animation clock slowed, Helios never loaded the audio, so the
    # cover-colour extraction never ran and the UI stayed blue. The page runs at 1x; scroll, typing and the camera stay script-driven.
    set_rate = lambda r: None
    pauses = []
    st = {}

    def center(loc):
        bb = loc.first.bounding_box(timeout=4000)
        return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2

    hover = lambda loc: (lambda: page.mouse.move(*center(loc)))
    click = lambda loc: (lambda: page.mouse.click(*center(loc)))
    at = lambda x, y: (lambda: page.mouse.move(x, y))
    click_at = lambda x, y: (lambda: page.mouse.click(x, y))
    press = lambda k: (lambda: page.keyboard.press(k))
    insert = lambda s: (lambda: page.keyboard.insert_text(s))

    def timed(fn):
        def go():
            t = time.perf_counter()
            fn()
            pauses.append(time.perf_counter() - t)
        return go

    def open_player():
        page.get_by_role("link", name="Open player").first.click()
        page.wait_for_selector("#scroller", timeout=30000)
        page.wait_for_selector("text=Jump back in", timeout=15000)
        page.add_style_tag(content="html,*{scroll-behavior:auto!important}::-webkit-scrollbar{display:none}")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(1500)
        set_rate(rate)

    def reset_to_landing():
        page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        page.add_style_tag(content="html,*{scroll-behavior:auto!important}::-webkit-scrollbar{display:none}")
        page.wait_for_timeout(3000)
        set_rate(rate)

    def scroll_to(frac):
        def go():
            if "top" not in st:        # where "Today's mix" sits near the top of the scroller
                st["top"] = page.evaluate("""() => { const s = document.getElementById('scroller'); const c = document.querySelector('[aria-label^="Play Faasle"]');
                    return Math.max(0, s.scrollTop + c.getBoundingClientRect().top - 235); }""")
            page.evaluate(f"() => {{ document.getElementById('scroller').scrollTop = {st['top'] * frac:.0f}; }}")
        return go

    def fast(n):                       # the cover-colour tween needs real time: run the page clock at 1x for n frames
        until = [None]

        def go():
            st["fast_until"] = st["k"] + n
            set_rate(1)
        return go

    def accent():
        return page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")

    def accent_log():
        info = page.evaluate("() => { const a = document.querySelector('audio'); return a ? [a.paused, +a.currentTime.toFixed(1), a.src.split('/').pop(), a.readyState] : 'no audio'; }")
        print(f"  [helios] accent now {accent()} audio {info}", file=sys.stderr)

    def accent_settled():              # wait (unfilmed, at most 9 s) until --accent has stopped changing for 1.2 s
        last, since, t = None, time.perf_counter(), time.perf_counter()
        start = accent()
        while time.perf_counter() - t < 9:
            a = accent()
            if a != last:
                last, since = a, time.perf_counter()
            elif time.perf_counter() - since > 1.2 and (a != start or time.perf_counter() - t > 4):
                break
            page.wait_for_timeout(150)
        print(f"  [helios] accent settled on {last}", file=sys.stderr)

    open_btn = page.get_by_role("link", name="Open player").first
    tile = lambda n: page.locator(".qtile-main", has_text=n).first
    faasle = page.get_by_role("button", name="Play Faasle by Aditya Rikhari").first
    vortex = page.get_by_text("Vortex", exact=True).first

    acts = {}
    f = 0

    def do(*fns, at=None):
        acts.setdefault(f if at is None else at, []).extend(fns)

    f = 10; do(hover(open_btn))
    f = 12; do(timed(open_player))                                     # the player opens (load time is not film time)
    f = 21; do(hover(tile("Daily mix")))
    f = 25; do(hover(tile("English")))
    f = 28
    for i in range(1, 7):                                              # scroll the rails up into view (eased, script driven)
        e = i / 6
        e = e * e * (3 - 2 * e)
        f += 1; do(scroll_to(e))
    t_rail = f
    for x in [470, 700, 940]:                                          # a pointer drift over the covers (hover lift)
        f += 2; do(at(x, 360))
    f += 2; do(hover(faasle))
    f += 2; do(click(faasle), fast(6))                                 # play: the colours take the cover's
    t_play = f
    f += 1; do(accent_log)
    f += 9; do(timed(accent_settled))                                  # the colours finish moving (their tween is slowed with the clock)
    f += 1; do(press("f"))                                             # Now playing, full screen
    t_fs = f
    f += 10
    f += 1; do(at(1238, 37))
    f += 2; do(click_at(1238, 37))                                     # Tune
    t_tune = f
    f += 5; do(hover(vortex))
    f += 2; do(click(vortex))
    f += 7
    f += 1; do(click_at(1229, 58))                                     # close Tune
    f += 3; do(at(1089, 366))
    f += 2; do(click_at(1089, 366), fast(6))                           # next track: the colours change
    t_next = f
    f += 1; do(accent_log)
    f += 7; do(timed(accent_settled), at(1089, 366))
    f += 1; do(click_at(1089, 366), fast(6))                           # and again
    f += 8; do(timed(accent_settled))
    t_home = f
    do(click_at(42, 36))                                               # collapse the full screen view
    f += 6; do(press("Control+k"))
    t_pal = f
    for ch in ["il", "a", "hi"]:
        f += 2; do(insert(ch))
    f += 6; do(press("Escape"))
    f += 2
    t_reset = f
    do(timed(reset_to_landing))                                        # back to a clean landing page (the loop closes here)
    f += 8
    total = f + 1

    camera = make_camera([
        (0, W), (2, W), (10, LAND), (12, LAND), (17, HOME), (t_rail - 9, HOME), (t_rail - 2, RAIL), (t_play - 2, RAIL),
        (t_play + 8, BAR), (t_fs - 2, BAR), (t_fs + 3, FS), (t_tune - 4, FS), (t_tune - 1, FS_R), (t_tune + 1, FS_R),
        (t_tune + 5, TUNE), (t_tune + 14, TUNE), (t_tune + 18, FS_R), (t_next + 8, FS_R), (t_home - 3, FS), (t_home + 5, W), (t_pal, W), (t_pal + 4, PAL), (t_reset - 3, PAL), (t_reset, W),
        (total - 1, W),
    ])

    grab = lambda: Image.open(BytesIO(page.screenshot(type="jpeg", quality=94))).convert("RGB")
    paint = lambda: page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    out, stamps, gaps = [], [], []
    t0 = time.perf_counter()
    for k in range(total):
        st["k"] = k
        t_frame = time.perf_counter()
        n_pause = len(pauses)
        for fn in acts.get(k, []):
            try:
                fn()
            except Exception as e:
                print(f"  [helios] frame {k}: action failed: {str(e)[:200]}", file=sys.stderr)
        try:
            paint()
        except Exception:
            page.wait_for_timeout(300)
        img = grab()
        stamps.append(time.perf_counter())
        out.append(crop(img, camera(k)))
        if len(stamps) > 1:
            gap = stamps[-1] - stamps[-2] - sum(pauses[n_pause:])
            gaps.append(gap)
            try:
                set_rate(1 if k < st.get("fast_until", -1) else round((1 / FPS) / max(BUDGET, gap), 4))
            except Exception:
                pass
        left = t_frame + sum(pauses[n_pause:]) + BUDGET - time.perf_counter()
        if left > 0:
            time.sleep(left)
    print(f"  [helios] {total} frames in {time.perf_counter() - t0:.1f}s (unfilmed waits {sum(pauses):.1f}s), "
          f"slow frames {[(i + 1, round(g * 1000)) for i, g in enumerate(gaps) if g > BUDGET * 1.4]}", file=sys.stderr)

    first = out[0]
    for j in range(DISSOLVE + 1):
        i = len(out) - DISSOLVE - 1 + j
        out[i] = Image.blend(out[i], first, (j + 1) / (DISSOLVE + 2))
    return out
