#!/usr/bin/env python3
"""A window with a live half and a dead half, for testing deadclick.

Right-clicking the LEFT label opens a real context menu. Right-clicking the
RIGHT label does nothing at all — no binding, no menu, no response. That is
the exact situation deadclick exists to catch, reproduced deliberately.
"""
import tkinter as tk

LIVE_AT = (120, 320)
DEAD_AT = (620, 320)

root = tk.Tk()
root.geometry("1000x700+0+0")
root.configure(bg="white")

live = tk.Label(root, text="Save Project As...", bg="white", fg="black",
                font=("DejaVu Sans", 22))
live.place(x=LIVE_AT[0], y=LIVE_AT[1])

dead = tk.Label(root, text="Export Bracket STL", bg="white", fg="black",
                font=("DejaVu Sans", 22))
dead.place(x=DEAD_AT[0], y=DEAD_AT[1])

menu = tk.Menu(root, tearoff=0)
for item in ("Cut", "Copy", "Paste", "Rename", "Properties"):
    menu.add_command(label=item)

live.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
# `dead` is deliberately left unbound.

root.mainloop()
