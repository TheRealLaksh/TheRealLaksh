"""Moving project cards: the bento card frame with a real loop of the demo playing in its screen.

    python scripts/livecards.py [key ...]     # writes assets/bento/p-<key>.webp (animated WebP)

Each clip comes from the original (1x) demo in git history, played at 1.5x, 12 fps, with the last
frames cross-faded into the first so the loop has no seam. Needs ffmpeg, Pillow and Microsoft Edge
(the card frame is drawn by bento.py and rasterised with headless Edge so it matches the SVG cards).
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import bento  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
SOURCE_COMMIT = "9efd4ec"  # last commit with the original-speed demo videos
SCALE, FPS, SPEED, SECONDS, FADE = 1.35, 12, 1.5, 12, 10
QUALITY = 72
# key: start second in the original demo (clip is SECONDS long before the 1.5x speed-up)
CLIPS = {"portfolio": 20, "resumedeck": 94, "namma": 52, "qrart": 86, "pdfedit": 14, "helios": 150}

CW, CH, PAD, BAR = 590, 520, 16, 34
SW, SH = CW - 2 * PAD, (CW - 2 * PAD) * 9 / 16


def run(*cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def frame_png(p, i, tmp):
    svg = os.path.join(tmp, f"{p['key']}-base.svg")
    open(svg, "w", encoding="utf-8").write(bento.project(p, i, screen=False))
    html = os.path.join(tmp, f"{p['key']}-base.html")
    open(html, "w", encoding="utf-8").write(f'<html><body style="margin:0;background:transparent"><img src="file:///{svg.replace(os.sep, "/")}" width="{CW}" height="{CH}" style="display:block"></body></html>')
    png = os.path.join(tmp, f"{p['key']}-base.png")
    run(EDGE, "--headless=new", "--hide-scrollbars", "--default-background-color=00000000", f"--force-device-scale-factor={SCALE}",
        f"--window-size={CW},{CH}", "--virtual-time-budget=1000", f"--screenshot={png}", "file:///" + html.replace(os.sep, "/"),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return Image.open(png).convert("RGBA")


def clip_frames(key, tmp):
    src = os.path.join(tmp, f"{key}.mp4")
    with open(src, "wb") as f:
        run("git", "-C", ROOT, "show", f"{SOURCE_COMMIT}:assets/demos/{key}.mp4", stdout=f)
    w, h = round(SW * SCALE), round(SH * SCALE)
    out = os.path.join(tmp, key)
    os.makedirs(out, exist_ok=True)
    run("ffmpeg", "-v", "error", "-y", "-ss", str(CLIPS[key]), "-t", str(SECONDS), "-i", src,
        "-vf", f"setpts=PTS/{SPEED},fps={FPS},scale={w}:{h}:flags=lanczos", os.path.join(out, "%04d.png"))
    return [Image.open(os.path.join(out, n)).convert("RGBA") for n in sorted(os.listdir(out))]


def seamless(frames):
    """Cross-fade the last FADE frames into the first ones, then drop the first FADE."""
    n = len(frames)
    out = frames[FADE:n - FADE]
    for k in range(FADE):
        a = (k + 1) / (FADE + 1)
        out.append(Image.blend(frames[n - FADE + k], frames[k], a))
    return out


def build(p, i, tmp):
    base = frame_png(p, i, tmp)
    sx, sy = round((PAD + 1.5) * SCALE), round((PAD + BAR) * SCALE)
    frames = seamless(clip_frames(p["key"], tmp))
    fw, fh = frames[0].size
    fw, fh = fw - 2 * (sx - round(PAD * SCALE)), fh
    mask = Image.new("L", (fw, fh), 255)
    shade = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    for y in range(int(fh * .6), fh):  # same bottom shade as the SVG cards
        d.line([(0, y), (fw, y)], fill=(0, 0, 0, int(90 * (y - fh * .6) / (fh * .4))))
    out = []
    for fr in frames:
        im = base.copy()
        crop = fr.crop((sx - round(PAD * SCALE), 0, sx - round(PAD * SCALE) + fw, fh))
        crop.alpha_composite(shade)
        im.paste(crop, (sx, sy), mask)
        out.append(im)
    path = os.path.join(ROOT, "assets", "bento", f"p-{p['key']}.webp")
    out[0].save(path, save_all=True, append_images=out[1:], duration=round(1000 / FPS), loop=0, quality=QUALITY, method=6, minimize_size=True)
    print(p["key"], len(out), "frames", f"{os.path.getsize(path) / 1e6:.2f} MB")


def main(keys):
    with tempfile.TemporaryDirectory() as tmp:
        for i, p in enumerate(bento.PROJECTS):
            if not keys or p["key"] in keys:
                build(p, i, tmp)


if __name__ == "__main__":
    main(sys.argv[1:])
