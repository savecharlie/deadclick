#!/usr/bin/env python3
"""End-to-end detection tests for deadclick, headless.

Spawns a virtual X display and a target window with one half that opens a real
context menu and one half that is deliberately dead, then drives synthetic
right-clicks at both and checks the verdicts deadclick recorded.

Runs with no desktop and touches nothing of yours: its own X display, its own
state directory, `--no-menu` so no windows are popped and no API calls made.

    python3 tests/test_detection.py

Requires: Xvfb, xdotool, and deadclick's own dependencies (deadclick doctor).
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEADCLICK = HERE.parent / "deadclick"
TARGET = HERE / "target_app.py"
DISPLAY = os.environ.get("DEADCLICK_TEST_DISPLAY", ":77")

LIVE = (200, 335)     # over the label that opens a menu
DEAD = (700, 335)     # over the label that does nothing
PARK = (100, 800)     # empty space, used to force a long pointer move

procs = []


def spawn(cmd, **env):
    e = dict(os.environ, DISPLAY=DISPLAY, **env)
    p = subprocess.Popen(cmd, env=e, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    procs.append(p)
    return p


def cleanup():
    for p in reversed(procs):
        try:
            os.killpg(os.getpgid(p.pid), signal.SIGTERM)
        except Exception:
            pass


def xdo(*args):
    subprocess.run(["xdotool", *args], env=dict(os.environ, DISPLAY=DISPLAY),
                   check=False)


def verdicts(trace):
    if not trace.exists():
        return []
    return [json.loads(l) for l in trace.read_text().splitlines() if l.strip()]


def main():
    for exe in ("Xvfb", "xdotool"):
        if not shutil.which(exe):
            sys.exit(f"missing {exe} — cannot run these tests")

    state = Path(tempfile.mkdtemp(prefix="deadclick-test-"))
    trace = state / "clicks.jsonl"
    failures = []

    try:
        spawn(["Xvfb", DISPLAY, "-screen", "0", "1280x900x24"])
        time.sleep(2)
        spawn([sys.executable, str(TARGET)])
        time.sleep(3)
        spawn([sys.executable, str(DEADCLICK), "watch", "--no-menu"],
              DEADCLICK_DISPLAY=DISPLAY, DEADCLICK_STATE=str(state))
        time.sleep(4)

        # Each case: (label, point, settle-first?, expected verdict)
        cases = [
            ("menu opens, pointer settles first", LIVE, True, "live"),
            ("nothing happens, pointer settles first", DEAD, True, "dead"),
            # The regression that mattered: moving and clicking in one motion
            # used to leave no usable "before" frame, so the click vanished.
            ("menu opens, move+click in one motion", LIVE, False, "live"),
            ("nothing happens, move+click in one motion", DEAD, False, "dead"),
        ]

        for label, (x, y), settle, want in cases:
            before = len(verdicts(trace))
            xdo("mousemove", str(PARK[0]), str(PARK[1]))
            if settle:
                xdo("mousemove", str(x), str(y))
                time.sleep(1.0)
                xdo("click", "3")
            else:
                xdo("mousemove", str(x), str(y), "click", "3")
            time.sleep(5)
            xdo("key", "Escape")
            time.sleep(2.5)     # clear of the debounce window

            rows = verdicts(trace)[before:]
            got = rows[-1]["verdict"] if rows else "nothing recorded"
            if got == want:
                print(f"  PASS  {label}: {got}")
            else:
                print(f"  FAIL  {label}: expected {want}, got {got}")
                failures.append(label)
    finally:
        cleanup()
        shutil.rmtree(state, ignore_errors=True)

    print()
    if failures:
        print(f"{len(failures)} failed: " + "; ".join(failures))
        return 1
    print("all detection tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
