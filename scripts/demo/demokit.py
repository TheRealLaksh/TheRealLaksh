"""demokit: plain, professional screen-recording demos of the live sites (real browser, real clicks, real time).

Replaces the short "cinematic" WebP cards. A demo is a normal product walkthrough: a short title card, then the live site driven
like a person would (visible mouse pointer with a click ripple, natural typing, smooth scrolling), small plain captions that say what
is being shown, and a closing card with the address. Long is fine (1 to 3 minutes) as long as it is clear and calm. No film effects,
no dramatic zooms, no music, no glow, no flashes.

    import sys; sys.path.insert(0, "scripts/demo")
    from demokit import Demo

    with Demo("pdfedit", "https://pdfedit.lakshpradhwani.com") as d:
        d.title("PDFEdit", "Edit the text of any PDF in your browser")
        d.caption("Choose a PDF; it never leaves your device")
        d.click(d.page.get_by_role("button", name="Try a sample"))
        d.type_into(d.page.locator("textarea"), "Hello", clear=True)
        d.scroll(600, 1.2)
        d.end("pdfedit.lakshpradhwani.com", "github.com/TheRealLaksh/pdfedit")
    # The page is laid out at 1280x720 and drawn at 1.5x, so the 1920x1080 video shows a normal-size, readable UI (pass scale=1 for a
# 1920x1080 layout). Pointer and scroll positions are in page (CSS) pixels.
    # -> assets/demos/pdfedit.mp4 (H.264, 1920x1080, 30 fps, faststart, no audio) and assets/demos/pdfedit.jpg (poster)

How it records: Chromium's own screencast (CDP Page.startScreencast, JPEG at 1920x1080), not a screen grab, so it never touches the
real screen and stays sharp. Frames are timestamped and rebuilt at a constant 30 fps with ffmpeg. One recorder at a time: Demo holds
shotkit.gpu_lock (the same lock the old cards used), so real-time WebGL/audio sites are not starved by a second browser.

Rules of the house (Laksh, 6 Dec 2026): professional, not melodramatic; show everything the project can do, in a sensible order; no
real personal data (use invented sample data), no real client names, nothing submitted/uploaded/purchased/downloaded; mouse moves
are slow enough to follow; leave every state on screen long enough to read it (about 2 s for a short caption).
"""
import base64
import contextlib
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from shotkit import gpu_lock  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "demos")
W, H, FPS = 1920, 1080, 30

OVERLAY_JS = r"""
(() => {
  if (window.__demoInstalled) return; window.__demoInstalled = true;
  const css = `
  #__demo_cursor{position:fixed;left:0;top:0;width:24px;height:24px;z-index:2147483647;pointer-events:none;opacity:0;transition:opacity .2s;will-change:transform}
  #__demo_ripple{position:fixed;z-index:2147483646;pointer-events:none;width:14px;height:14px;margin:-7px 0 0 -7px;border-radius:50%;border:3px solid rgba(37,99,235,.9);opacity:0}
  #__demo_ripple.go{animation:__demo_rip .5s ease-out}
  @keyframes __demo_rip{0%{opacity:.95;transform:scale(.6)}100%{opacity:0;transform:scale(3.4)}}
  #__demo_cap{position:fixed;left:50%;bottom:34px;transform:translateX(-50%) translateY(8px);max-width:72%;z-index:2147483645;pointer-events:none;
    background:rgba(15,17,21,.88);color:#fff;font:500 21px/1.35 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding:10px 20px;border-radius:10px;
    opacity:0;transition:opacity .3s,transform .3s;text-align:center;box-shadow:0 6px 24px rgba(0,0,0,.25)}
  #__demo_cap.on{opacity:1;transform:translateX(-50%) translateY(0)}
  #__demo_card{position:fixed;inset:0;z-index:2147483644;background:#0f1115;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;
    font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;opacity:0;pointer-events:none;transition:opacity .45s;text-align:center;padding:0 8%}
  #__demo_card.on{opacity:1}
  #__demo_card h1{font:650 56px/1.1 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0 0 20px;letter-spacing:-.02em}
  #__demo_card p{font:400 24px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:6px 0;color:#aab3c0}`;
  const mount = () => {
    const st = document.createElement('style'); st.textContent = css; document.documentElement.appendChild(st);
    const cur = document.createElement('div'); cur.id = '__demo_cursor';
    cur.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24"><path d="M3 2l7.5 18 2.6-7.4L20.5 10z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    const rip = document.createElement('div'); rip.id = '__demo_ripple';
    const cap = document.createElement('div'); cap.id = '__demo_cap';
    const card = document.createElement('div'); card.id = '__demo_card';
    document.documentElement.append(cur, rip, cap, card);
    const put = (x, y) => { cur.style.transform = `translate(${x - 4}px,${y - 3}px)`; cur.style.opacity = 1; try { sessionStorage.__demo_pos = x + ',' + y; } catch (e) {} };
    addEventListener('mousemove', e => put(e.clientX, e.clientY), true);
    addEventListener('mousedown', e => { rip.style.left = e.clientX + 'px'; rip.style.top = e.clientY + 'px'; rip.classList.remove('go'); void rip.offsetWidth; rip.classList.add('go'); }, true);
    try { const p = (sessionStorage.__demo_pos || '').split(','); if (p.length === 2) put(+p[0], +p[1]); } catch (e) {}
    const place = at => { if (at === 'top') { cap.style.top = '18px'; cap.style.bottom = 'auto'; } else { cap.style.top = 'auto'; cap.style.bottom = (typeof at === 'number' ? at : 34) + 'px'; } };
    window.__demoCaption = (t, at) => { try { sessionStorage.__demo_cap = t || ''; if (at !== undefined) sessionStorage.__demo_cap_at = at === 'top' ? 'top' : (at == null ? '' : String(at)); } catch (e) {}
      if (at !== undefined) place(at); if (t) { cap.textContent = t; cap.classList.add('on'); } else cap.classList.remove('on'); };
    window.__demoCard = (h, lines) => { if (h == null) { card.classList.remove('on'); return; }
      card.innerHTML = '<h1></h1>' + (lines || []).map(() => '<p></p>').join(''); card.querySelector('h1').textContent = h;
      card.querySelectorAll('p').forEach((p, i) => p.textContent = lines[i]); card.classList.add('on'); };
    try { if (sessionStorage.__demo_cap) { const a = sessionStorage.__demo_cap_at; window.__demoCaption(sessionStorage.__demo_cap, a === 'top' ? 'top' : (a ? +a : undefined)); } } catch (e) {}
  };
  if (document.documentElement) mount(); else addEventListener('DOMContentLoaded', mount);
})();
"""


def _ease(t):
    return t * t * (3 - 2 * t)


class Demo:
    def __init__(self, key, url=None, out_dir=OUT_DIR, width=W, height=H, fps=FPS, scale=1.5, gpu=True, args=None, context_kwargs=None,
                 max_mb=24, seed=7, pre_goto=None):
        self.key, self.url, self.out_dir = key, url, out_dir
        self.w, self.h, self.fps = width, height, fps          # output size in pixels
        self.scale = scale                                    # page viewport = output / scale, drawn at DPR = scale (bigger, easier to read UI)
        self.vw, self.vh = round(width / scale), round(height / scale)
        self.gpu, self.extra_args, self.ctx_kwargs, self.max_mb = gpu, args or [], context_kwargs or {}, max_mb
        self.rng = random.Random(seed)
        self.pre_goto = pre_goto                              # optional callable(demo) run before the first page load (routes, init scripts)
        self.pos = (self.vw // 2, self.vh // 2)
        self._frames, self._work = [], None
        self._stack = contextlib.ExitStack()

    # ------------------------------------------------------------------ lifecycle
    def __enter__(self):
        self._stack.enter_context(gpu_lock())
        pw = self._stack.enter_context(sync_playwright())
        args = ["--autoplay-policy=no-user-gesture-required"] + self.extra_args
        if self.gpu:
            args += ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu"]
        self.browser = pw.chromium.launch(channel="chromium", args=args)
        self.context = self.browser.new_context(viewport={"width": self.vw, "height": self.vh}, device_scale_factor=self.scale, **self.ctx_kwargs)
        self.context.add_init_script(OVERLAY_JS)
        self.page = self.context.new_page()
        self._work = tempfile.mkdtemp(prefix=f"demo-{self.key}-")
        self._cdp = self.context.new_cdp_session(self.page)
        self._cdp.on("Page.screencastFrame", self._on_frame)
        if self.pre_goto:
            self.pre_goto(self)
        if self.url:
            self.goto(self.url)
        self._cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": self.w, "maxHeight": self.h, "everyNthFrame": 1})
        self._t0 = time.time()
        self.wait(0.6)
        return self

    def _on_frame(self, p):
        i = len(self._frames)
        path = os.path.join(self._work, f"{i:06d}.jpg")
        with open(path, "wb") as f:
            f.write(base64.b64decode(p["data"]))
        self._frames.append((p["metadata"]["timestamp"], path))
        try:
            self._cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]})
        except Exception:
            pass

    def __exit__(self, et, ev, tb):
        try:
            if et is None:
                self.finish()
        finally:
            self._stack.close()
            shutil.rmtree(self._work or "", ignore_errors=True)

    # ------------------------------------------------------------------ basics
    def goto(self, url, settle=1.5):
        self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
        try:
            self.page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        self.page.add_style_tag(content="::-webkit-scrollbar{width:0;height:0}")
        self.wait(settle)

    def wait(self, secs):
        self.page.wait_for_timeout(int(secs * 1000))

    hold = wait

    def caption(self, text, secs=None, at=None):
        """Show a small caption at the bottom; with secs it stays that long and then fades. `at` moves it: "top", or a number = pixels
        up from the bottom edge (page px), e.g. to sit above a player bar. It stays where it was put until the next caption sets `at`."""
        self.page.evaluate("([t, a]) => window.__demoCaption && window.__demoCaption(t, a === null ? undefined : a)", [text, at])
        if secs:
            self.wait(secs)
            self.no_caption()

    def no_caption(self):
        self.page.evaluate("window.__demoCaption && window.__demoCaption(null)")
        self.wait(0.35)

    def title(self, heading, *lines, secs=2.8):
        """Opening card (plain dark card, white text), then fades into the site."""
        self.page.evaluate("([h, l]) => window.__demoCard(h, l)", [heading, list(lines)])
        self.wait(secs)
        self.page.evaluate("window.__demoCard(null)")
        self.wait(0.6)

    def end(self, heading, *lines, secs=3.5):
        self.page.evaluate("([h, l]) => window.__demoCard(h, l)", [heading, list(lines)])
        self.wait(secs)

    # ------------------------------------------------------------------ pointer
    def _target(self, t):
        if isinstance(t, tuple):
            return t
        bb = t.first.bounding_box(timeout=8000)
        return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2

    def move(self, target, secs=0.8):
        """Glide the pointer to a locator (its centre) or an (x, y) point on a gently curved, eased path."""
        x1, y1 = self._target(target)
        x0, y0 = self.pos
        cx, cy = (x0 + x1) / 2 + (y1 - y0) * .08, (y0 + y1) / 2 - (x1 - x0) * .08
        t0 = time.time()                       # time-based, so a slow or busy machine still takes `secs` (not secs x its per-event lag)
        while True:
            t = _ease(min(1.0, (time.time() - t0) / secs)) if secs > 0 else 1.0
            x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1
            y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1
            self.page.mouse.move(x, y)
            if t >= 1.0:
                break
            self.page.wait_for_timeout(8)
        self.pos = (x1, y1)

    def click(self, target, secs=0.8, after=0.5, **kw):
        self.move(target, secs)
        self.wait(0.18)
        self.page.mouse.click(*self.pos, **kw)
        self.wait(after)

    def type(self, text, per_char=0.07):
        """Type into whatever has focus, at a natural uneven pace (non-ASCII is inserted as text)."""
        for ch in text:
            if ch.isascii():
                self.page.keyboard.type(ch)
            else:
                self.page.keyboard.insert_text(ch)
            self.page.wait_for_timeout(int(1000 * per_char * self.rng.uniform(.6, 1.5)))

    def type_into(self, target, text, clear=False, per_char=0.07):
        self.click(target)
        if clear:
            self.page.keyboard.press("Control+A")
            self.page.keyboard.press("Backspace")
            self.wait(.2)
        self.type(text, per_char)

    def press(self, key, after=0.4):
        self.page.keyboard.press(key)
        self.wait(after)

    def scroll(self, dy, secs=1.2, at=None):
        """Smooth wheel scroll by dy pixels over secs (the pointer is first moved onto `at`, default the page centre)."""
        self.move(at if at is not None else (self.vw // 2, self.vh // 2), .5)
        t0, done = time.time(), 0
        while True:
            f = min(1.0, (time.time() - t0) / secs)
            want = dy * _ease(f)
            self.page.mouse.wheel(0, want - done)
            done = want
            if f >= 1.0:
                break
            self.page.wait_for_timeout(12)
        self.wait(.3)

    # ------------------------------------------------------------------ output
    def finish(self, poster_at=None):
        self._cdp.send("Page.stopScreencast")
        self.wait(0.2)
        if not self._frames:
            raise RuntimeError("no frames captured")
        os.makedirs(self.out_dir, exist_ok=True)
        t_end = time.time()
        concat = os.path.join(self._work, "list.txt")
        with open(concat, "w") as f:
            for i, (ts, path) in enumerate(self._frames):
                nxt = self._frames[i + 1][0] if i + 1 < len(self._frames) else max(ts + .1, ts + (t_end - ts if i + 1 == len(self._frames) else .1))
                f.write(f"file '{path.replace(chr(92), '/')}'\nduration {max(nxt - ts, .001):.4f}\n")
            f.write(f"file '{self._frames[-1][1].replace(chr(92), '/')}'\n")
        mp4 = os.path.join(self.out_dir, f"{self.key}.mp4")
        for crf in (21, 24, 27, 30, 33, 36):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat,
                            "-vf", f"fps={self.fps},scale={self.w}:{self.h}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                            "-crf", str(crf), "-movflags", "+faststart", "-an", mp4], check=True)
            size = os.path.getsize(mp4) / 1e6
            if size <= self.max_mb:
                break
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                   capture_output=True, text=True).stdout.strip() or 0)
        t = poster_at if poster_at is not None else min(dur * .35, 20)
        jpg = os.path.join(self.out_dir, f"{self.key}.jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", "-q:v", "3", jpg], check=True)
        print(f"  [demo] {self.key}: {dur:.1f}s, {size:.1f} MB (crf {crf}), {len(self._frames)} source frames -> {mp4}")
        return mp4
