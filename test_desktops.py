"""Per-virtual-desktop setups. Part 1: a real window follows the setup of the
desktop it is on. Part 2: the SnapPin window itself (with a temporary settings
folder), including a simulated desktop switch. Your settings are not touched."""
import atexit, json, os, subprocess, sys, tempfile, time

tmp = tempfile.mkdtemp(prefix="snappin-desk-")
os.environ["APPDATA"] = tmp                      # before importing snappin
sys.argv = [sys.argv[0], "--no-admin"]
import snappin as s

desks, cur = s.virtual_desktops()
ms = s.get_monitors(); dev, work = ms[0]
helper = os.path.join(tmp, "deskwin.py")
open(helper, "w").write("import tkinter as tk\nr = tk.Tk(); r.title('snappin-desk'); "
                        "r.geometry('500x400+200+200'); r.mainloop()\n")
p = subprocess.Popen([sys.executable, helper]); time.sleep(2)
atexit.register(p.kill)
h, exe, _ = [w for w in s.list_windows() if "snappin-desk" in w[2]][0]
rule = {"exe": exe, "title": "snappin-desk"}
half = lambda i: s.zone_rect(work, s.LAYOUTS["Halves"][i])
setup = lambda z: {dev: {"layout": "Halves", "zones": {z: rule}}}

# old-style single rules inside a desktop setup are migrated too
json.dump({"monitors": setup("0"), "desktops": {cur: {"monitors": setup("1")}}},
          open(os.path.join(tmp, "c.json"), "w"))
cfg = s.load_config(os.path.join(tmp, "c.json"))
assert cfg["desktops"][cur]["monitors"][dev]["zones"]["1"] == [rule]


def placed():
    for _ in range(8):
        s.enforce(s.view(cfg, cur), ms); time.sleep(.25)
    l, t, r, b = s.frame_rect(h)
    return (l, t, r - l, b - t)


got = placed(); print("own setup   ->", got)
assert all(abs(a - b) <= 2 for a, b in zip(got, half(1)))
assert s.view(cfg, "{OTHER}") is cfg             # other desktops: shared
cfg["desktops"].clear()
got = placed(); print("shared setup->", got)
assert all(abs(a - b) <= 2 for a, b in zip(got, half(0)))
p.kill()

# ---- part 2: the window ----
import tkinter as tk
from tkinter import ttk, messagebox
fake = {"cur": "{A}"}
s.virtual_desktops = lambda: ([("{A}", "IT Work"), ("{B}", "Desktop 2")], fake["cur"])
s.launch_missing = lambda c: []
messagebox.askyesno = lambda *a, **k: True
rule_np = {"exe": r"C:\nothing\nothing.exe", "title": ""}
s.save_config({"enabled": False, "monitors": setup("0") and
               {dev: {"layout": "Halves", "zones": {"0": [rule_np]}}}},
              s.CONFIG_PATH)
errors, seen = [], []


def widgets(w):
    for c in w.winfo_children():
        yield c
        yield from widgets(c)


def find(root, cls, **kw):
    return [w for w in widgets(root) if isinstance(w, cls)
            and all(str(w.cget(k)) == v for k, v in kw.items())]


def saved():
    return json.load(open(s.CONFIG_PATH))


def drive(root):
    own = find(root, ttk.Checkbutton, text="This desktop has its own setup")[0]
    desk = [c for c in find(root, ttk.Combobox)
            if "IT Work" in str(c.cget("values"))][0]
    lay = [c for c in find(root, ttk.Combobox)
           if "Halves" in str(c.cget("values"))][0]
    assert desk.current() == 0
    own.invoke()                                      # IT Work gets own setup
    assert "{A}" in saved()["desktops"]
    lay.set("Thirds"); lay.event_generate("<<ComboboxSelected>>"); root.update()
    c = saved()
    assert c["desktops"]["{A}"]["monitors"][dev]["layout"] == "Thirds"
    assert c["monitors"][dev]["layout"] == "Halves", "shared must not change"
    seen.append("own setup edits stay on that desktop")
    fake["cur"] = "{B}"                               # switch desktop

    def after_switch():
        try:
            assert desk.current() == 1 and lay.get() == "Halves"
            seen.append("window follows the desktop switch")
            desk.current(0); desk.event_generate("<<ComboboxSelected>>")
            root.update()
            assert lay.get() == "Thirds"
            own.invoke()                              # back to shared
            assert saved()["desktops"] == {}
            seen.append("own setup can be removed")
        except Exception as e:
            errors.append(repr(e))
        root.destroy()
    root.after(1500, after_switch)


def mainloop(self, n=0):
    def go():
        try:
            drive(self)
        except Exception as e:
            errors.append(repr(e)); self.destroy()
    self.report_callback_exception = lambda *a: errors.append(repr(a[1]))
    self.after(1200, go)
    self.after(15000, self.destroy)
    original(self, n)


original, tk.Tk.mainloop = tk.Tk.mainloop, mainloop
s.run_ui()
print(seen, errors)
assert len(seen) == 3 and not errors
print("ALL OK")
