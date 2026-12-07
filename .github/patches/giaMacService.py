#!/usr/bin/env python3
"""GIA RD macOS "Install system service" fix for a RustDesk 1.5.x checkout.

Bug: src/platform/privileges_scripts/install.scpt and uninstall.scpt build shell commands
with unquoted paths such as /Library/LaunchDaemons/com.carriez.RustDesk_service.plist.
correct_app_name() rewrites RustDesk -> the app name ("GIA RD Admin"), which has spaces, so the
shell splits the path: the daemon plist was written to a file called "com.carriez.GIA", the
launchctl bootstrap failed, the app kept asking "install system service" and the root service
never ran. Also the root-prefs copy used the wrong folder (spaces vs dashes).

Fix: replace the two scripts with versions that quote every path/label (macsvc/*.scpt).
Usage: giaMacService.py <rustdesk-checkout>   (idempotent; fails loudly if the layout changed)
"""
import pathlib, sys

root = pathlib.Path(sys.argv[1])
dst = root / "src/platform/privileges_scripts"
src = pathlib.Path(__file__).parent / "macsvc"
expect = {
    "install.scpt": 'set sh1 to "echo " & quoted form of daemon_file & " > /Library/LaunchDaemons/com.carriez.RustDesk_service.plist',
    "uninstall.scpt": 'set sh1 to "launchctl unload -w /Library/LaunchDaemons/com.carriez.RustDesk_service.plist;"',
}
for name, old in expect.items():
    f = dst / name
    new = (src / name).read_text()
    cur = f.read_text()
    if cur == new:
        print(f"giaMacService: {name} already fixed")
        continue
    if old not in cur:
        sys.exit(f"giaMacService: {f} is not the expected stock script; refusing to overwrite")
    f.write_text(new)
    print(f"giaMacService: patched {name}")
