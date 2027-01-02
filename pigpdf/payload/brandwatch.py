"""Apply the pigPDF window title only to the editor process launched by pigPDF (X11)."""
import os
import re
import shutil
import subprocess
import sys
import time
BRAND = "pigPDF 1.3.0"

def rebrand(title):
    if title == "PdfCraft":
        return BRAND
    return re.sub(r"(?<= — )PdfCraft$", BRAND, title)

def token(pid):
    try:
        fields = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
        return fields[19] if fields[0] != "Z" else None
    except (OSError, IndexError):
        return None

def prop(*args):
    return subprocess.check_output(["xprop", "-notype", *args], text=True, errors="replace", stderr=subprocess.DEVNULL, timeout=3)

def main(pid, identity):
    if not os.environ.get("DISPLAY") or os.environ.get("XDG_SESSION_TYPE") == "wayland" or not shutil.which("xprop"):
        return
    if not identity:
        return
    known = {}
    while token(pid) == identity:
        try:
            ids = set(re.findall(r"0x[0-9a-fA-F]+", prop("-root", "_NET_CLIENT_LIST")))
            known = {w: v for w,v in known.items() if w in ids}
            for w in ids:
                if w not in known:
                    s = prop("-id", w, "_NET_WM_PID")
                    m = re.search(r"_NET_WM_PID\s*=\s*(\d+)", s)
                    if m:
                        known[w] = int(m[1]) == pid
                if not known.get(w):
                    continue
                s = prop("-id", w, "_NET_WM_NAME")
                m = re.search(r'_NET_WM_NAME\s*=\s*"(.*)"', s)
                if not m:
                    continue
                title = m[1].replace(r'\"', '"').replace(r"\\", "\\")
                new = rebrand(title)
                if new != title and token(pid) == identity:
                    subprocess.run(["xprop", "-id", w, "-f", "_NET_WM_NAME", "8u", "-set", "_NET_WM_NAME", new], stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3)
        except (OSError, subprocess.SubprocessError):
            pass
        time.sleep(2)

if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
