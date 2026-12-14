"""Test helper: a plain window with a given title, in its own process.
(Notepad is unreliable for this: Windows 11 opens new files as tabs.)"""
import subprocess, sys

CODE = ("import sys, tkinter as tk\n"
        "r = tk.Tk(); r.title(sys.argv[1]); r.geometry('500x400+200+200')\n"
        "r.mainloop()\n")


def open_window(title):
    return subprocess.Popen([sys.executable, "-c", CODE, title])
