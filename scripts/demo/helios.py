"""Helios product demo: https://musicplayerlaksh.netlify.app (repo TheRealLaksh/Helios-Music-Player).

A plain, calm walkthrough of the live site, driven like a person (visible pointer, natural typing, smooth scrolling) with small
captions. No film effects, no zoom punches, no music. Real time, real clicks, real audio (silent in the file, but it is what drives
the live waveform, the visualisers and the cover colours). Nothing is submitted or downloaded; the site only stores things in the
throwaway browser profile used for filming.

Run:  python scripts/demo/helios.py        ->  assets/demos/helios.mp4 and assets/demos/helios.jpg

STORYBOARD (about 4.5 minutes, 271 s as recorded; every caption stays on screen about 1.5 to 3 s; times are from the start of the take)
  0.0  Title card: "Helios / A web music player that listens back".
  3.6  Landing page (/): hero ("Music, in full light.", 71 tracks, 3 languages, zero ads, the cover wall); the features bento
       (adaptive colour, waveform, four ambiences, studio controls, picks up where you left, keyboard shortcuts); the "Press play"
       try-it player (real play, pick another track); the Library section (English / Punjabi / Hindi); Enter Helios.
  50   The player's Home (/player): greeting, "Jump back in", quick tiles, Today's mix with a rail arrow, the language rails, the
       Artists row.
  80   Library: Daily mix (filter by typing, sort by title), back to Home.
  95   Play a cover (Faasle): the whole interface takes the cover's colour; next track twice (pink, then blue); like a song with the
       heart; the seek bar is the real waveform (hover, click to seek); volume drag, mute, shuffle, repeat off/all/one.
  143  Queue (Q): the "next from" list; right-click a cover for the context menu (Play, Play next, Add to queue, Add to Liked Songs)
       and Add to queue.
  153  Now playing (F): cover, live spectrum, waveform, up next; the visualiser button cycles Bars, Ring, Wave.
  170  Tune (sliders icon): pick the Vortex ambience; A cycles the ambience (Aurora shown); equaliser presets (Bass boost moves the
       three sliders), speed 1.25x, sleep timer 15 min, then back to Flat / Normal / Off.
  210  Search (/): fuzzy "arijit" with a Top result, songs, artists and language chips (Hindi, All). Command palette (Ctrl+K): "hawa",
       Ctrl+Enter queues it; reopened, "shuf" shows the actions. An artist page. The shortcuts overlay (?).
  245  Keys only: Space, arrow, N, M. Liked Songs now holds the liked track.
  257  Reload the player: it comes back on the same track, queue and likes (everything is remembered on the device).
  264  Closing card with the address.

Lessons kept from the first card: the page clock is NOT slowed (a slowed clock stopped the audio loading, so the cover colours never
changed); the colour (--accent on the root) tweens for a few seconds after a track starts, so settle() waits for it before a cut.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from demokit import Demo  # noqa: E402

URL = "https://musicplayerlaksh.netlify.app"
CAP_BAR = 92          # caption sits just above the player bar
CAP_LOW = 34


_PG = []
_T = {}


def log(*a):
    print("  [helios]", *a, file=sys.stderr, flush=True)


def accent(d):
    return d.page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")


def settle(d, cap=7.0, quiet=1.1):
    """Wait (still recording) until the colour accent has stopped changing."""
    import time
    last, since, t0, start = None, time.time(), time.time(), accent(d)
    while time.time() - t0 < cap:
        a = accent(d)
        if a != last:
            last, since = a, time.time()
        elif time.time() - since > quiet and (a != start or time.time() - t0 > 4):
            break
        d.wait(0.2)
    log("accent", start, "->", last)


def step(name, fn):
    try:
        fn()
    except Exception as e:  # keep recording; the verify pass will show what failed
        log("STEP FAILED", name, str(e)[:240])
        if os.environ.get("HELIOS_DRY") and _PG:
            try:
                _PG[0].screenshot(path=os.path.join(os.environ["HELIOS_DRY"], "fail-" + name.replace(" ", "_") + ".png"))
                log("   url", _PG[0].url)
            except Exception:
                pass


def scroll_view_to(d, selector, offset=140, secs=1.4, nth=0):
    """Smooth-scroll the player's #scroller so that `selector` sits `offset` px below the top of the viewport."""
    dy = d.page.evaluate("""([sel, off, n]) => { const e = document.querySelectorAll(sel)[n]; if (!e) return 0;
        return Math.round(e.getBoundingClientRect().top - off); }""", [selector, offset, nth])
    if abs(dy) > 8:
        d.scroll(dy, secs, at=(700, 330))


def scroll_page_to(d, selector, offset=120, secs=1.4):
    dy = d.page.evaluate("""([sel, off]) => { const e = document.querySelector(sel); if (!e) return 0;
        return Math.round(e.getBoundingClientRect().top - off); }""", [selector, offset])
    if abs(dy) > 8:
        d.scroll(dy, secs, at=(640, 360))


def lib(d, name):
    """A sidebar library item, scrolled into the sidebar's visible area first (the list overflows; a click on a clipped item would hit the footer)."""
    loc = d.page.locator("#side-lib li", has_text=name).first
    loc.scroll_into_view_if_needed(timeout=5000)
    d.wait(0.2)
    return loc


def cap(d, text, secs=2.6, at=None):
    import time
    _T.setdefault("t0", time.time())
    log("t=%5.1fs  %s" % (time.time() - _T["t0"], text))
    d.caption(text, at=at)
    d.wait(secs)


def clk(d, loc, after=0.5, secs=0.6, **kw):
    d.click(loc, secs=secs, after=after, **kw)


def run():
    if os.environ.get("HELIOS_DRY"):          # rehearsal: no recorder lock, output goes to a scratch folder (checks every step works)
        import contextlib
        import demokit
        demokit.gpu_lock = contextlib.nullcontext
        kw = {"out_dir": os.environ["HELIOS_DRY"]}
    else:
        kw = {}
    with Demo("helios", URL, **kw) as d:
        pg = d.page
        _PG.append(pg)
        pg.on("framenavigated", lambda f: log("nav", f.url) if f == pg.main_frame else None)
        pg.add_style_tag(content="html,*{scroll-behavior:auto!important}")
        # ------------------------------------------------------------ 0. title
        d.title("Helios", "A web music player that listens back", "Live walkthrough of the landing page and the player", secs=3.0)

        # ------------------------------------------------------------ 1. landing page
        cap(d, "The landing page: 71 tracks, 3 languages, zero ads", 2.6, at=CAP_LOW)
        d.move((900, 300), 0.9)
        d.wait(0.6)
        d.no_caption()
        scroll_page_to(d, "#features .section-head", 110, 1.4)
        d.scroll(430, 1.2)
        cap(d, "Adaptive colour: every cover has its own palette", 3.0)
        d.scroll(300, 1.0)
        cap(d, "Four ambiences, 3-band EQ, speed and a sleep timer", 3.0)
        d.no_caption()
        scroll_page_to(d, "#try .section-head", 90, 1.5)
        d.scroll(250, 0.9)
        cap(d, "A real player on the page: press play", 1.0)
        step("landing play", lambda: clk(d, pg.locator("#demo-play")))
        d.wait(2.2)
        step("landing track", lambda: clk(d, pg.locator("#try .pick[aria-label^=Hawayein]")))
        cap(d, "Pick any track; the waveform is the song itself", 2.6)
        step("landing pause", lambda: clk(d, pg.locator("#demo-play")))
        d.no_caption()
        scroll_page_to(d, "#library .section-head", 90, 1.5)
        d.scroll(220, 0.9)
        cap(d, "Three moods: English 35 tracks, Punjabi 19, Hindi 17", 2.6)
        d.no_caption()
        scroll_page_to(d, ".final a[data-enter]", 400, 1.6)
        cap(d, "Open the player", 1.0)
        step("enter", lambda: clk(d, pg.locator(".final a[data-enter]").last, after=0.2))
        try:
            pg.wait_for_selector("#scroller", timeout=12000)
        except Exception:
            log("enter did not navigate; url", pg.url)
            pg.goto(URL + "/player", wait_until="domcontentloaded")      # fall back to the same link's target
            pg.wait_for_selector("#scroller", timeout=30000)
        pg.wait_for_selector("text=Jump back in", timeout=20000)
        pg.add_style_tag(content="html,*{scroll-behavior:auto!important}::-webkit-scrollbar{width:0;height:0}")
        d.wait(1.2)

        # ------------------------------------------------------------ 2. player Home
        cap(d, "The player. Home greets you and shows Jump back in", 2.6, at=CAP_BAR)
        step("hover play", lambda: d.move(pg.locator("#view").get_by_role("button", name="Play", exact=True).first, 0.8))
        cap(d, "Quick tiles open your playlists in one click", 2.2)
        for name in ("Daily mix", "Punjabi", "Recently played"):
            step("tile " + name, lambda n=name: d.move(pg.locator(".qtile-main", has_text=n).first, 0.6))
            d.wait(0.3)
        d.no_caption()
        scroll_view_to(d, "#view section.shelf", 120, 1.4, nth=0)
        cap(d, "Today's mix: a fresh shuffle of the library every day", 2.2, at=CAP_BAR)
        step("hover cover", lambda: d.move(pg.get_by_role("button", name="Play Faasle by Aditya Rikhari").first, 0.8))
        d.wait(0.5)
        step("rail arrow", lambda: clk(d, pg.locator("#view button[aria-label='Scroll right']").first, after=1.0))
        d.no_caption()
        scroll_view_to(d, "#view section.shelf", 120, 1.3, nth=1)
        cap(d, "A rail for each language: English, Punjabi, Hindi", 2.4, at=CAP_BAR)
        scroll_view_to(d, "#view section.shelf", 120, 1.3, nth=3)
        d.wait(0.9)
        scroll_view_to(d, "#view section.shelf", 150, 1.3, nth=4)
        cap(d, "Artists: jump into everything by one voice", 2.2)
        d.no_caption()
        d.scroll(-3000, 1.5, at=(700, 330))

        # ------------------------------------------------------------ 3. library
        cap(d, "Library: Liked Songs, Daily mix, Recently played, languages", 2.6, at=CAP_BAR)
        step("daily", lambda: clk(d, lib(d, "Daily mix"), after=1.0))
        cap(d, "Daily mix: 20 tracks, reshuffled daily. Filter and sort", 2.0)
        step("filter", lambda: d.type_into(pg.locator("#ph-filter"), "ar", clear=True))
        d.wait(1.4)
        step("filter clear", lambda: (pg.locator("#ph-filter").fill(""), pg.keyboard.press("Escape")))
        step("sort", lambda: (d.move(pg.locator("#ph-sort"), 0.7), pg.select_option("#ph-sort", "title")))
        d.wait(1.5)
        step("sort back", lambda: pg.select_option("#ph-sort", "default"))
        d.no_caption()
        step("home", lambda: clk(d, pg.locator("#sidebar a[data-nav=home]"), after=0.8))

        # ------------------------------------------------------------ 4. play, colour
        scroll_view_to(d, "#view section.shelf", 120, 1.3, nth=0)
        cap(d, "Press play on a cover", 1.2, at=CAP_BAR)
        step("play faasle", lambda: clk(d, pg.get_by_role("button", name="Play Faasle by Aditya Rikhari").first, after=0.4))
        cap(d, "The whole interface takes the colour of the cover", 2.4)
        settle(d)
        d.wait(0.6)
        step("next", lambda: clk(d, pg.locator("#btn-next"), after=0.4))
        cap(d, "Next track, new colours across the whole interface", 2.6)
        settle(d)
        d.wait(0.5)
        step("next2", lambda: clk(d, pg.locator("#btn-next"), after=0.4))
        d.wait(1.0)
        settle(d)
        cap(d, "Like a song with the heart, or press L", 1.6)
        step("like", lambda: clk(d, pg.locator("#bar-like"), after=1.2))
        cap(d, "The seek bar is the song's real waveform: click to jump", 2.2)
        step("seek hover", lambda: d.move(pg.locator("#wave-bar"), 0.8))
        step("seek click", lambda: clk(d, pg.locator("#wave-bar"), secs=0.5, after=1.4))
        cap(d, "Volume, shuffle, repeat (off, all, one) and mute", 1.4)
        step("vol drag", lambda: (d.move((1186, 665), 0.6), pg.mouse.down(), d.move((1135, 665), 0.5), pg.mouse.up(), d.wait(0.6),
                                  d.move((1190, 665), 0.5), pg.mouse.click(1190, 665), d.wait(0.3)))
        step("mute", lambda: (clk(d, pg.locator("#btn-mute"), after=0.8), clk(d, pg.locator("#btn-mute"), after=0.4)))
        step("shuffle", lambda: clk(d, pg.locator("#btn-shuffle"), after=0.8))
        step("repeat 1", lambda: clk(d, pg.locator("#btn-repeat"), after=0.8))
        step("repeat 2", lambda: clk(d, pg.locator("#btn-repeat"), secs=0.3, after=0.8))
        step("repeat off", lambda: clk(d, pg.locator("#btn-repeat"), secs=0.3, after=0.5))
        step("shuffle off", lambda: clk(d, pg.locator("#btn-shuffle"), after=0.5))
        d.no_caption()

        # ------------------------------------------------------------ 5. queue
        cap(d, "The queue shows what plays next", 1.4, at=CAP_BAR)
        step("queue", lambda: clk(d, pg.locator("#btn-queue"), after=1.4))
        cap(d, "Right-click any song: Play next, Add to queue and more", 1.8)
        step("ctx", lambda: d.click(pg.get_by_role("button", name="Play Faasle by Aditya Rikhari").first, button="right", after=1.6))
        step("ctx add", lambda: clk(d, pg.locator("#ctx button", has_text="Add to queue").first, after=1.6))
        pg.keyboard.press("Escape")
        d.wait(0.4)
        if pg.evaluate("() => document.getElementById('queue-panel').getAttribute('aria-hidden') === 'false'"):
            step("queue close", lambda: clk(d, pg.locator("#btn-queue"), after=0.7))
        d.no_caption()

        # ------------------------------------------------------------ 6. now playing
        cap(d, "Now playing, full screen: press F", 1.4, at=CAP_BAR)
        step("np open", lambda: clk(d, pg.locator("#btn-expand"), after=1.4))
        cap(d, "Cover, live spectrum, waveform and what plays next", 2.6, at=CAP_LOW)
        cap(d, "Three visualisers: Bars, Ring and Wave", 1.2)
        step("viz 1", lambda: clk(d, pg.locator("#np-viz-mode"), after=2.0))
        step("viz 2", lambda: clk(d, pg.locator("#np-viz-mode"), after=2.0))
        step("viz 3", lambda: clk(d, pg.locator("#np-viz-mode"), after=1.0))

        # ------------------------------------------------------------ 7. tune
        cap(d, "Tune: ambience, equaliser, speed and a sleep timer", 1.4)
        step("tune open", lambda: clk(d, pg.locator("#np-tune"), after=1.2))
        step("vortex", lambda: clk(d, pg.locator("#tune-amb [data-amb=vortex]"), after=0.8))
        step("tune close", lambda: clk(d, pg.locator("#tune button[aria-label='Close']").first, after=0.8))
        cap(d, "Vortex: a tunnel that surges with the beat", 2.8)
        cap(d, "Press A to cycle the ambience", 0.8)
        for _ in range(3):
            pg.keyboard.press("a")
            d.wait(2.0)
        d.no_caption()
        step("tune open 2", lambda: clk(d, pg.locator("#np-tune"), after=1.0))
        cap(d, "Equaliser presets, with bass, mids and treble sliders", 1.0, at=CAP_LOW)
        d.scroll(330, 1.0, at=(1090, 450))
        step("bass", lambda: clk(d, pg.locator("#tune-presets [data-preset=bass]"), after=1.6))
        step("flat", lambda: clk(d, pg.locator("#tune-presets [data-preset=flat]"), after=0.6))
        cap(d, "Playback speed that keeps the pitch", 0.8)
        step("speed", lambda: clk(d, pg.locator("#tune-speed [data-speed='1.25']"), after=1.6))
        step("speed back", lambda: clk(d, pg.locator("#tune-speed [data-speed='1']"), after=0.5))
        d.scroll(300, 0.8, at=(1090, 450))
        cap(d, "A sleep timer that fades the music out", 0.8)
        step("sleep", lambda: clk(d, pg.locator("#tune-sleep [data-sleep='15']"), after=1.8))
        step("sleep off", lambda: clk(d, pg.locator("#tune-sleep [data-sleep='0']"), after=0.5))
        d.no_caption()
        step("tune close 2", lambda: clk(d, pg.locator("#tune button[aria-label='Close']").first, after=0.8))
        step("np close", lambda: clk(d, pg.locator("#np-close"), after=1.0))

        # ------------------------------------------------------------ 8. search, palette, artists, shortcuts, keys
        cap(d, "Search: press / and type", 1.0, at=CAP_BAR)
        step("search", lambda: d.type_into(pg.locator("#search-input"), "arijit", clear=True))
        d.wait(0.8)
        cap(d, "Fuzzy search with a Top result, artists and language chips", 2.6)
        step("lang hindi", lambda: clk(d, pg.locator("#view").get_by_role("button", name="Hindi", exact=True).first, after=1.4))
        step("lang all", lambda: clk(d, pg.locator("#view").get_by_role("button", name="All", exact=True).first, after=0.6))
        step("search clear", lambda: clk(d, pg.locator("#search-clear"), after=0.6))
        d.no_caption()
        cap(d, "Command palette: Ctrl+K finds songs and every action", 1.6, at=CAP_LOW)
        pg.keyboard.press("Control+k")
        d.wait(0.6)
        d.type("hawa")
        d.wait(1.2)
        cap(d, "Enter plays, Shift+Enter plays next, Ctrl+Enter queues", 2.4)
        pg.keyboard.press("Control+Enter")
        d.wait(1.2)
        pg.keyboard.press("Control+k")          # Ctrl+Enter closes the palette, so reopen it to show an action
        d.wait(0.6)
        d.type("shuf")
        d.wait(1.5)
        pg.keyboard.press("Escape")
        d.wait(0.6)
        d.no_caption()
        step("home 2", lambda: clk(d, pg.locator("#sidebar a[data-nav=home]"), after=0.6))
        scroll_view_to(d, "#view .artists", 120, 1.4)
        step("artist", lambda: clk(d, pg.locator("#view .artist", has_text="Arijit Singh").first, after=1.2))
        cap(d, "Artist pages gather every track by one voice", 2.2, at=CAP_BAR)
        d.no_caption()
        cap(d, "Press ? for every keyboard shortcut", 1.0, at=CAP_LOW)
        pg.keyboard.press("?")
        d.wait(1.8)
        step("keys scroll", lambda: d.scroll(260, 1.0, at=(640, 400)))
        d.wait(1.2)
        pg.keyboard.press("Escape")
        d.wait(0.5)
        cap(d, "All from the keyboard: Space, arrows, N next, M mute", 1.6, at=CAP_BAR)
        for k, w in (("Space", 1.1), ("Space", 0.8), ("ArrowRight", 0.6), ("n", 1.6), ("m", 0.9), ("m", 0.6)):
            pg.keyboard.press(k)
            d.wait(w)
        step("liked", lambda: clk(d, lib(d, "Liked Songs"), after=1.2))
        cap(d, "Liked Songs and Recently played fill in as you listen", 2.2)
        d.no_caption()

        # ------------------------------------------------------------ 9. remembers
        cap(d, "Reload: Helios resumes the same track, queue and likes", 1.2, at=CAP_BAR)
        pg.reload(wait_until="domcontentloaded")
        pg.wait_for_selector("#scroller", timeout=30000)
        pg.add_style_tag(content="html,*{scroll-behavior:auto!important}::-webkit-scrollbar{width:0;height:0}")
        d.wait(2.0)
        cap(d, "Everything is remembered on this device", 2.2)
        d.no_caption()

        # ------------------------------------------------------------ 10. end
        d.end("Helios", "musicplayerlaksh.netlify.app", "github.com/TheRealLaksh/Helios-Music-Player", secs=3.5)


if __name__ == "__main__":
    run()
