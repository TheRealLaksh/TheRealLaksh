"""Namma Space demo (key `namma`): a calm walkthrough of the live app, https://namma-space-claudus.pages.dev
(repo TheRealLaksh/namma-space-r1, Techfest IIT Bombay 2026). Run:  python scripts/demo/namma.py
Output: assets/demos/namma.mp4 (1920x1080, 30 fps, no audio) and assets/demos/namma.jpg (poster).

What the project is: one phone video of a real space (a student suite: hall + kitchen, Room A, Room B) turned into a 3D Gaussian-splat
twin you walk through in the browser, with 24 named places, search, routes that go around the furniture, a minimap and a walkable-floor
overlay. Everything below is the real live site, real clicks and real key presses, real time. Nothing is submitted or downloaded.

STORYBOARD (captions are small plain boxes at the top centre, about 2 to 4 s each; no zooms, no effects, no music)
  0:00  Title card        "Namma Space" / one phone video in, a walkable searchable 3D twin out / Techfest IIT Bombay 2026
  0:05  1  Open the app    splash with the model loading (23 MB, runs in a desktop browser, no install); pointer to Enter and click;
                           the "Getting around" card (W A S D, mouse, search, map, E, G) is left on screen to read; Start exploring
  0:20  2  Look and walk   start view: names float over doors, sink, cabinet, stool. Drag the view to look around, arrow keys to turn,
                           hold W to walk forward and S to step back
  0:45  3  Search          press "/", type "guitr" (a typo): the guitar is still found; results list rooms and walking distances.
                           Enter: the route card (distance, time, turn-by-turn steps), arrows on the floor, line on the minimap.
                           Click Guide me: the app walks the route through the door; arrival card for Guitar in Room B
  1:10  4  Synonyms        Search another place: "closet" finds the wardrobes (nearest first, three matches). Down arrow + Enter to
                           choose the Room A wardrobe, then Jump there (straight to it, arrival card)
  1:30  5  Tools           E names what the view is aimed at (card with description); G shows the walkable floor the routes use
                           (G again hides it); the minimap is enlarged, and a click on the hall travels there by gliding; map shrinks
  1:55  End card           "namma-space-claudus.pages.dev" / "github.com/TheRealLaksh/namma-space-r1"
Never pressed: M, the edit-mode tools (?edit tagger, calibration), anything that saves or downloads.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from demokit import Demo  # noqa: E402

URL = "https://namma-space-claudus.pages.dev"
CAP_CSS = ("#__demo_cap{bottom:auto!important;top:16px;left:54%!important;max-width:520px!important;font-size:20px!important}")


def drag(d, dx, secs=1.4, y=380):
    """Drag the view horizontally by dx page-pixels (a real mouse press, move, release)."""
    x0 = 640 - dx / 2
    d.move((x0, y), 0.6)
    d.page.mouse.down()
    steps = int(secs * 40)
    for i in range(1, steps + 1):
        t = i / steps
        t = t * t * (3 - 2 * t)
        d.page.mouse.move(x0 + dx * t, y)
        d.page.wait_for_timeout(int(secs * 1000 / steps))
    d.page.mouse.up()
    d.pos = (x0 + dx, y)
    d.wait(0.6)


def hold(d, key, secs):
    d.page.keyboard.down(key)
    d.wait(secs)
    d.page.keyboard.up(key)
    d.wait(0.5)


def wait_arrived(d, timeout=25):
    for _ in range(timeout * 4):
        if d.page.evaluate("(() => { const c = document.getElementById('card'); return !c.hidden && /ARRIVED/i.test(c.innerText); })()"):
            return
        d.wait(0.25)


def wait_still(d, timeout=15):
    """Wait until the camera has stopped moving (glide finished)."""
    last, still = None, 0
    for _ in range(timeout * 4):
        cur = d.page.evaluate("JSON.stringify([__nammaspace.state.pos, __nammaspace.state.yaw])")
        still = still + 1 if cur == last else 0
        last = cur
        if still >= 3:
            return
        d.wait(0.25)


def run():
    marks = {}
    with Demo("namma", URL) as d:
        t0 = d._t0
        d.page.add_style_tag(content=CAP_CSS)
        d.title("Namma Space", "One phone video in. A walkable, searchable 3D twin out.", "Techfest IIT Bombay 2026", secs=3.6)

        # 1  open the app
        d.caption("Runs in a desktop browser. The 3D model (23 MB) loads first.")
        enter = d.page.get_by_role("button", name="Enter")
        for _ in range(120):
            if enter.is_enabled():
                break
            d.wait(0.5)
        d.wait(2.2)
        d.click(enter)
        d.caption("A controls card explains walking, looking, search and the map")
        d.wait(4.5)
        d.click(d.page.get_by_role("button", name="Start exploring"))
        d.no_caption()
        d.wait(2.5)

        # 2  look and walk
        d.caption("A real student suite, rebuilt from one phone video. Names float over each place.", 4.2)
        d.caption("Look around: drag the view")
        drag(d, 320, 1.3)
        drag(d, -320, 1.3)
        d.caption("Or turn with the arrow keys")
        hold(d, "ArrowRight", 0.7)
        hold(d, "ArrowLeft", 0.7)
        d.caption("Walk with W A S D")
        hold(d, "w", 1.6)
        d.wait(0.4)
        hold(d, "s", 1.6)
        d.no_caption()
        d.wait(0.5)

        # 3  search with a typo, route, guide me
        d.caption("Press / to search places and things")
        d.press("/", after=0.6)
        d.type("guitr", 0.16)
        d.caption("A typo is fine: it still finds the guitar, with walking distances", 3.0)
        d.press("Enter", after=1.6)
        d.caption("The route goes around the furniture: steps, arrows on the floor, a line on the minimap", 4.4)
        d.wait(0.8)
        marks["poster"] = time.time() - t0
        d.wait(0.6)
        d.click(d.page.get_by_role("button", name="Guide me"))
        d.caption("Guide me walks it for you, through the door")
        wait_arrived(d)
        d.wait(0.8)
        d.caption("Arrived: Guitar, Room B", 2.6)

        # 4  synonym search, jump
        d.click(d.page.get_by_role("button", name="Search another place"))
        d.type("closet", 0.16)
        d.caption("Synonyms work too: closet finds the wardrobes, nearest first", 3.4)
        d.press("ArrowDown", after=0.8)
        d.press("Enter", after=1.4)
        d.caption("Jump there goes straight to it", 2.0)
        d.click(d.page.get_by_role("button", name="Jump there"))
        wait_still(d)
        d.wait(1.6)

        # 5  tools: E, G, minimap
        d.click(d.page.get_by_role("button", name="Close"))
        d.caption("E names what you are looking at")
        d.wait(0.8)
        d.press("e", after=2.6)
        d.click(d.page.get_by_role("button", name="Close"))
        d.caption("G shows the walkable floor that routes are planned on")
        d.press("g", after=2.8)
        d.press("g", after=1.0)
        d.caption("Enlarge the minimap")
        d.click(d.page.locator("#map-size"))
        d.wait(1.6)
        d.caption("Click a spot on the map to travel there")
        bb = d.page.locator("#minimap").bounding_box()
        d.click((bb["x"] + bb["width"] * 0.36, bb["y"] + bb["height"] * 0.82), 1.0)
        wait_still(d)
        d.wait(1.5)
        d.no_caption()
        d.click(d.page.locator("#map-size"))
        d.wait(1.5)
        d.end("Namma Space", "namma-space-claudus.pages.dev", "github.com/TheRealLaksh/namma-space-r1", secs=3.5)
    return marks


def poster(at):
    """Poster frame: the route card with floor arrows, taken after its caption has faded."""
    import subprocess
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "demos")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", os.path.join(out, "namma.mp4"),
                    "-frames:v", "1", "-q:v", "3", os.path.join(out, "namma.jpg")], check=True)


if __name__ == "__main__":
    m = run()
    print("marks", m)
    poster(m["poster"])
