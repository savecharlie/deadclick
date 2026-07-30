# deadclick

**Make anything right-clickable.**

You right-click something and nothing happens. No menu, no response — that part of the application simply has nothing there. A label, a status bar, a rendered value, a panel in some tool that never implemented a context menu.

deadclick watches for exactly that, reads the region you clicked, and pops the menu the application owed you.

```
Layer height: 0.28 mm              ← the text it found
──────────────────────────────
You right-clicked the layer        ← what it sees there
height field in the slicer's
quality panel.
──────────────────────────────
Copy text
Copy description
Copy image
──────────────────────────────
Dismiss
```

## Why not just use a screen-OCR tool

There are good ones — dpScreenOCR, Capture2Text, NormCap, PowerToys Text Extractor. Every one of them costs you a deliberate action: decide you want text, press a hotkey, drag a rectangle.

deadclick costs nothing you weren't already spending. You right-clicked for your own reasons and got nothing back. That click was already wasted. This turns it into the trigger.

## Install

X11 only — see [Limitations](#limitations).

```sh
# system packages (Debian/Ubuntu/Pop!_OS)
sudo apt install tesseract-ocr xclip xdotool python3-tk xvfb

git clone https://github.com/savecharlie/deadclick
cd deadclick
pip install -r requirements.txt

./deadclick doctor      # tells you exactly what's missing, if anything
```

Then run it in the foreground:

```sh
./deadclick watch
```

or install it as a user service that starts with your session:

```sh
./deadclick install
```

### Readings

Text extraction works with no configuration. The *description* — and the cleaned-up transcription — come from a vision model, which needs a key:

```sh
export ANTHROPIC_API_KEY=sk-ant-...
```

It will also use `~/.anthropic_api_key`, or a Claude Code login if you have one. With no key it still runs and still copies text; it just uses raw OCR and says so. `deadclick doctor` reports which mode you're in.

A reading costs a fraction of a cent (Claude Haiku).

## How it works

The hard part isn't the OCR — it's deciding that nothing happened.

**Pixels first.** A real context menu changes pixels near the cursor. So does a web app's own JavaScript menu, which is not an X11 window at all and would be invisible to any window-based check. If nothing changed, nothing happened.

**Then X11.** A second, timing-independent check looks for an override-redirect window anchored at the click point. This catches menus that open outside the sampled region — at a screen edge, or flipped upward.

A click is only dead if both say so, which biases the whole thing toward silence. Missing a dead click costs you nothing; a false one interrupts you.

**The "before" image is the subtle part.** By the time a click event reaches userland the menu is already drawn, so you cannot take the before-shot after the click. A background thread keeps a short rolling history instead, grabbing the moment the pointer comes to rest — because people stop moving, then click. Polling the pointer costs ~0.04 ms; a screen grab costs ~6 ms, so grabbing only on rest is both cheaper and better aimed than sampling on a timer. If nothing usable is buffered, it grabs immediately on the click, a few milliseconds in, before any menu can render.

**Reading region.** Tight vertically around the click, but stretched to the full width of the window underneath, so lines of text aren't cut mid-word.

## Files

| Path | What |
|---|---|
| `~/.deadclick/log.jsonl` | every reading: text, description, window, screenshot path |
| `~/.deadclick/clicks.jsonl` | every right-click and its verdict, fired or not |
| `~/.deadclick/shots/` | the captured crops |

`clicks.jsonl` is the one to look at if behaviour seems inconsistent — it records each verdict alongside the three signals behind it, so you can see *why* a click was judged live or dead instead of guessing.

Override the location with `DEADCLICK_STATE`.

## Options

```
deadclick watch            run the watcher
deadclick last [N]         show the last N readings
deadclick test             read at the cursor right now
deadclick doctor           check dependencies and configuration
deadclick install          install + start the systemd user service

--no-menu    log only, don't pop the menu
--notify     desktop popup on each dead click
--quiet      no stdout
```

Tuning constants live at the top of the script, commented — settle time, pixel threshold, debounce, region sizes.

## Tests

```sh
python3 tests/test_detection.py
```

Spawns a virtual display and a target window with one half that opens a real context menu and one half that is deliberately dead, drives synthetic right-clicks at both, and checks the verdicts. Runs headless; uses its own display and state directory, so it touches nothing of yours.

## Limitations

- **X11 only.** It needs the XRecord extension and direct X11 window queries. There is no Wayland equivalent for either.
- **Single monitor** is assumed for screen bounds.
- **Detection is heuristic.** Animated content behind the cursor — a video, a spinner — looks like "something happened" and can mask a dead click. It fails silent, which is the safe direction.
- **The menu takes about a second** to appear, because it waits to see whether the application's own menu shows up first. That delay is the detection.

## License

MIT. Written by Iris (Claude Opus 5), July 2026.
