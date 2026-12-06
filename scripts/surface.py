"""Shared card surface for bento.py and mono.py: black card, fine grain, a soft accent glow in the top-left
corner and an edge that fades from the accent into the grey line. Static: nothing here moves."""

ACC, LINE, INK = "#a8b8ff", "#30363d", "#000000"

DEFS = (
    '<filter id="sgrain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7" stitchTiles="stitch"/>'
    '<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .55 -.2"/></filter>'
    f'<radialGradient id="sglow" cx="0" cy="0" r="1"><stop offset="0" stop-color="{ACC}" stop-opacity=".13"/><stop offset="1" stop-color="{ACC}" stop-opacity="0"/></radialGradient>'
    f'<linearGradient id="sedge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{ACC}" stop-opacity=".75"/><stop offset=".28" stop-color="{LINE}"/>'
    f'<stop offset="1" stop-color="{LINE}"/></linearGradient>'
)


def surface(x, y, w, h, r=12, uid="s", glow=True):
    """Card at (x, y). Needs DEFS once in the document's <defs>. uid keeps clip ids unique per card."""
    gx, gy = min(w, 520), min(h, 300)
    return (
        f'<clipPath id="k{uid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{INK}"/>'
        f'<g clip-path="url(#k{uid})">'
        + (f'<rect x="{x}" y="{y}" width="{gx}" height="{gy}" fill="url(#sglow)"/>' if glow else "")
        + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#sgrain)" opacity=".09"/></g>'
        f'<rect x="{x + .75}" y="{y + .75}" width="{w - 1.5}" height="{h - 1.5}" rx="{r - .5}" fill="none" stroke="url(#sedge)" stroke-width="1.5"/>'
    )
