"""Helpers shared by screens.py and the per-project shot files in scripts/shots/.

gpu_lock(): only one headless browser films at a time. Real-time animations (a train ride, a 3D walk, a music
player) speed up or stutter when two Chromiums fight over one GPU, so every run that opens a browser on one of
the six project sites must hold this lock while it does. screens.py takes it for you.
"""
import contextlib
import os
import subprocess
import tempfile
import time

LOCK = os.path.join(tempfile.gettempdir(), "profile-screens.lock")


def ease(t):
    return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def lerp(a, b, t):
    return a + (b - a) * t


def click_text(name):
    """Shot-click helper: press the button (or any element) whose text is exactly `name`."""
    def go(page):
        try:
            page.get_by_role("button", name=name, exact=True).first.click(timeout=800)
        except Exception:
            try:
                page.get_by_text(name, exact=True).first.click(timeout=800)
            except Exception:
                pass
    return go


def inner_scroll(page):
    """Single-screen apps: remember the biggest scrollable panel as window.__sc."""
    page.evaluate("""() => { const els = [...document.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e);
        return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight - e.clientHeight > 200 && e.clientHeight > 200; });
        els.sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight); window.__sc = els[0] || null; }""")


def _alive(pid):
    try:
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in out
    except Exception:
        return True


@contextlib.contextmanager
def gpu_lock(poll=3):
    """Wait for our turn, hold the lock while the `with` block runs, always release it."""
    waited = 0
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                holder = int(open(LOCK).read().strip() or 0)
                if holder and not _alive(holder):  # the run that held it crashed
                    os.remove(LOCK)
                    continue
            except (OSError, ValueError):
                pass
            if waited % 30 == 0:
                print(f"  waiting for the filming slot ({waited}s)...", flush=True)
            time.sleep(poll)
            waited += poll
    try:
        yield
    finally:
        try:
            os.remove(LOCK)
        except OSError:
            pass
