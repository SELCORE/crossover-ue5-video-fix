#!/usr/bin/env python3
"""CrossOver 26.3 winegstreamer.dll patch: lets Unreal Engine 5 (Electra player) mp4 videos play on macOS.

Usage:
  python3 patch.py            # back up the original, then patch
  python3 patch.py --check    # show the current state only
  python3 patch.py --restore  # restore the original from the backup
"""
import hashlib
import os
import shutil
import sys

DLL = os.path.expanduser(
    os.environ.get(
        "CROSSOVER_APP", "~/Applications/CrossOver.app"
    )
) + "/Contents/SharedSupport/CrossOver/lib/wine/x86_64-windows/winegstreamer.dll"
if not os.path.exists(DLL) and "CROSSOVER_APP" not in os.environ:
    DLL = "/Applications/CrossOver.app/Contents/SharedSupport/CrossOver/lib/wine/x86_64-windows/winegstreamer.dll"

BACKUP_DIR = os.path.expanduser("~/CrossOver-winegstreamer-backup")
BACKUP = os.path.join(BACKUP_DIR, "winegstreamer.dll.original")

# SHA-256 of the unmodified winegstreamer.dll shipped with CrossOver 26.3.0 (build 39832)
ORIGINAL_SHA256 = "cb57e60618c832a12521a6f188594a772f2117351a8592e197a0cd920b5d1b6e"

# (file offset, original byte, new byte, description)
PATCHES = [
    (0x2BAB2, b"\x75", b"\xeb", "H.264 decoder: stop skipping NV12 output on macOS"),
    (0x33350, b"\x01", b"\x00", "video decoder: MF_SA_D3D_AWARE = 0"),
    (0x33374, b"\x01", b"\x00", "video decoder: MF_SA_D3D11_AWARE = 0"),
]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def state(data):
    result = []
    for off, old, new, desc in PATCHES:
        cur = data[off:off + 1]
        result.append(("patched" if cur == new else "original" if cur == old else "unknown", desc))
    return result


def main():
    if not os.path.exists(DLL):
        sys.exit(f"CrossOver not found: {DLL}\nSet CROSSOVER_APP=/path/to/CrossOver.app")

    with open(DLL, "rb") as f:
        data = f.read()
    states = state(data)
    arg = sys.argv[1] if len(sys.argv) > 1 else ""

    if arg == "--check":
        for s, desc in states:
            print(f"[{s}] {desc}")
        return

    if arg == "--restore":
        if not os.path.exists(BACKUP):
            sys.exit(f"No backup found: {BACKUP}")
        try:
            shutil.copyfile(BACKUP, DLL)
        except PermissionError:
            sys.exit("macOS blocked the write. Allow your terminal under App Management, then run again.")
        print("Restored the original DLL.")
        return

    if any(s == "unknown" for s, _ in states):
        sys.exit("Unexpected bytes: this script only supports CrossOver 26.3.0. Nothing was changed.")

    if all(s == "original" for s, _ in states):
        if sha256(DLL) != ORIGINAL_SHA256:
            sys.exit("DLL hash does not match CrossOver 26.3.0. Nothing was changed.")
        os.makedirs(BACKUP_DIR, exist_ok=True)
        if not os.path.exists(BACKUP):
            shutil.copy2(DLL, BACKUP)
            print(f"Backed up original to {BACKUP}")

    try:
        with open(DLL, "r+b") as f:
            for off, old, new, desc in PATCHES:
                f.seek(off)
                if f.read(1) == new:
                    print("already applied:", desc)
                    continue
                f.seek(off)
                f.write(new)
                print("applied:", desc)
    except PermissionError:
        sys.exit(
            "macOS blocked the write (App Management protection).\n"
            "Allow your terminal in System Settings > Privacy & Security > App Management, then run again."
        )
    print("Done.")


if __name__ == "__main__":
    main()
