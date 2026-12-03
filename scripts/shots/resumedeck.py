"""ResumeDeck card. Shot list for screens.py: see the format notes at the top of scripts/screens.py."""
from shotkit import inner_scroll

URL = "https://resumedeck.lakshpradhwani.com"
TITLE = "ResumeDeck"
DESC = "Free ATS resume builder for students and freshers: live preview, ATS check, text PDF. No account."
PREP = inner_scroll
SHOTS = [
    dict(frames=26, cam=((1.0, .5, .5), (1.08, .58, .5))),
    dict(frames=38, inner=(0, 520), cam=((1.7, .62, .36), (1.7, .62, .44))),
    dict(frames=24, inner=(520, 0), cam=((1.12, .55, .5), (1.0, .5, .5))),
]
