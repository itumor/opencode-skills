"""Send requests through OpenSkydive's own panel, only while the user is idle.

panel.py SECONDS "request" ["request" ...] | --ready | --selftest
"""
import json, os, re, subprocess as sp, sys, time

HIST = os.path.expanduser("~/Library/Application Support/OpenSkydive/history.json")
APP = os.path.expanduser("~/opendive/app/app/build/OpenSkydive.app")
IDLE = 15  # seconds without user input before the desktop may be used
SCRIPT = """on run argv
 tell application "System Events" to tell process "OpenSkydive"
  repeat 3 times
   try
    set f to value of attribute "AXFocusedUIElement"
    if role of f is "AXTextField" then
     set value of f to item 1 of argv
     delay 0.3
     perform action "AXConfirm" of f
     return "sent"
    end if
   end try
   do shell script "open " & quoted form of (item 2 of argv)
   delay 1.3
  end repeat
  return "no text box"
 end tell
end run"""


def idle_seconds(text):
    return min(int(n) for n in re.findall(r'"HIDIdleTime" = (\d+)', text)) / 1e9


def tasks():
    d = json.load(open(HIST))
    return d if isinstance(d, list) else d["tasks"]


def blocked():
    idle = idle_seconds(sp.run(["ioreg", "-c", "IOHIDSystem", "-d", "4"], capture_output=True, text=True).stdout)
    if idle < IDLE:
        return f"user active ({idle:.0f} s ago)"
    # A task cut off by a quit stays "active" for ever: only a recent one counts.
    now = time.time() - 978307200
    top = (tasks() or [{}])[0]
    if top.get("state") == "active" and now - top["started"] < 300:
        return "a task is running"
    return None


def ask(text, limit):
    old = (tasks() or [{"id": None}])[0]["id"]
    r = sp.run(["osascript", "-e", SCRIPT, text, APP], capture_output=True, text=True)
    if "sent" not in r.stdout:
        print(r.stdout.strip() or r.stderr.strip()[:200])
        return
    t, end = None, time.time() + limit
    while time.time() < end:
        time.sleep(0.5)
        t = tasks()[0]
        if t["id"] != old and t["state"] != "active":
            break
    if not t or t["id"] == old:
        print("no task started")
        return
    print(t["title"], "=>", t["state"], "|", " / ".join(t["notes"])[:200])
    for s in t["steps"]:
        print("   ", s.get("ok"), s.get("via"), s["line"][:120])


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        assert idle_seconds('"HIDIdleTime" = 2000000000\n"HIDIdleTime" = 9000000000') == 2
        print("ok")
    elif sys.argv[1:] == ["--ready"]:
        why = blocked()
        print(why or "ready")
        sys.exit(bool(why))
    else:
        for q in sys.argv[2:]:
            if why := blocked():
                sys.exit("skipped: " + why)
            ask(q, int(sys.argv[1]))
