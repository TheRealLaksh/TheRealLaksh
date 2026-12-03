"""Namma Space card. Shot list for screens.py: see the format notes at the top of scripts/screens.py."""
URL = "https://namma-space-claudus.pages.dev"
TITLE = "Namma Space"
DESC = "Techfest IIT Bombay 2026: a phone video turned into a walkable 3D twin you can search and explore."


def namma_enter(page):
    btn = page.get_by_role("button", name="Enter")
    for _ in range(90):
        if btn.is_enabled():
            break
        page.wait_for_timeout(1000)
    btn.click()
    page.wait_for_timeout(1500)
    try:
        page.get_by_role("button", name="Start exploring").click(timeout=3000)
    except Exception:
        pass
    page.wait_for_timeout(1200)


PREP = namma_enter
SHOTS = [
    dict(frames=20, cam=((1.0, .5, .5), (1.08, .5, .5))),
    dict(frames=34, keys="ArrowLeft", cam=((1.08, .5, .5), (1.04, .5, .5))),
    dict(frames=16, keys="w", cam=((1.04, .5, .5), (1.0, .5, .5))),
]
