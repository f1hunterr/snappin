"""Settings survive Windows renumbering screens. No windows are moved."""
import json, os, sys, tempfile
sys.argv = [sys.argv[0], "--no-admin"]
import snappin as s

ms = s.get_monitors()
keys = [k for k, _ in ms]
print("screens:", [s.screen_label(k) for k in keys])
assert len(set(keys)) == len(keys), "ids must be unique per screen"
assert s.get_monitors() == ms, "ids must be stable between calls"

gdi, key = s._gdi_names[keys[0]], keys[0]
assert gdi != key, "no hardware id available"
rule = {"exe": r"C:\x\app.exe", "title": ""}
entry = {"layout": "Thirds", "zones": {"1": [rule]}}
gone = {"layout": "Halves", "zones": {"0": [rule]}}
empty = {"layout": "Halves", "zones": {}}
path = os.path.join(tempfile.mkdtemp(), "c.json")

# old number-based entries are re-filed; unknown numbers are left alone
json.dump({"monitors": {gdi: entry, r"\\.\DISPLAY77": gone},
           "desktops": {"{A}": {"monitors": {gdi: entry}}}}, open(path, "w"))
c = s.load_config(path)
assert c["monitors"] == {key: entry, r"\\.\DISPLAY77": gone}, c["monitors"]
assert c["desktops"]["{A}"]["monitors"] == {key: entry}

# an entry already saved under the screen's id is never overwritten
json.dump({"monitors": {gdi: gone, key: entry}}, open(path, "w"))
assert s.load_config(path)["monitors"][key] == entry
json.dump({"monitors": {gdi: gone, key: empty}}, open(path, "w"))
assert s.load_config(path)["monitors"][key] == gone     # empty is filled
# a pin still matches after the app updates to a new version folder
old = r"C:\Program Files\WindowsApps\Claude_18.1.0.0_x64__abc123\app\claude.exe"
new = r"C:\Program Files\WindowsApps\Claude_19.2.0.0_x64__abc123\app\claude.exe"
assert s.matches({"exe": old}, new, "Claude")
assert s.matches({"exe": r"C:\u\Slack\app-4.1.0\slack.exe"}, r"C:\u\Slack\app-4.2.5\slack.exe", "x")
assert not s.matches({"exe": old}, new.replace("abc123", "other"), "x")
assert not s.matches({"exe": old}, new.replace("Claude_", "Other_"), "x")
print("ALL OK")
