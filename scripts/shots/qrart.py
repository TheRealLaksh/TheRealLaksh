"""QR Art card. Shot list for screens.py: see the format notes at the top of scripts/screens.py."""
from shotkit import click_text

URL = "https://qrart.lakshpradhwani.com"
TITLE = "QR Art"
DESC = "Blends any picture into a QR code that still scans. Six styles, made in the browser, nothing uploaded."
STYLES = ["Bold", "Mono", "Ocean", "Sunset", "Forest", "Soft"]
PREP = None
SHOTS = [
    dict(frames=24, scroll=0, cam=((1.0, .5, .5), (1.07, .5, .46))),
    dict(frames=66, scroll=600, cam=((1.12, .5, .5), (1.42, .69, .45)), clicks={4 + 10 * i: click_text(s) for i, s in enumerate(STYLES)}),
]
