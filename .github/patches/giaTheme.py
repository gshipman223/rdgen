#!/usr/bin/env python3
"""GIA RD black/ivory theme for a RustDesk 1.5.x checkout (desktop Flutter UI).

Palette: near-black #0A0A0A, ivory #F5F5F0, neutral greys. No green, teal,
blue or orange UI colours. Buttons: light mode = black fill / ivory text,
dark mode = ivory fill / black text. Errors stay red.

Usage: python3 giaTheme.py [rustdesk_root]
Fails (exit 1) if a core token is missing so a build never ships half-themed.
"""
import os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
NB, IV = "0A0A0A", "F5F5F0"
MID = "6E6E69"      # neutral accent, readable on ivory and on near-black
DEEP = "2A2A2A"
SOFT = "E8E6DF"
OFFLINE = "B5B3AC"
CONNECTING = "9A9A95"
BRIGHT = ("(Theme.of(context).brightness == Brightness.dark"
          " ? const Color(0xFFF5F5F0) : const Color(0xFF0A0A0A))")

total = 0
missing = []

def patch(rel, pairs, core=False):
    """pairs: list of (old, new, count) ; count None = replace all, must exist."""
    global total
    p = os.path.join(ROOT, *rel.split("/"))
    if not os.path.isfile(p):
        (missing.append(rel) if core else print(f"  skip (no file) {rel}"))
        return
    t = open(p, encoding="utf-8").read()
    o = t
    for old, new, req in pairs:
        c = t.count(old)
        if c == 0:
            msg = f"{rel}: token not found: {old[:60]!r}"
            if req:
                missing.append(msg)
            else:
                print("  note " + msg)
            continue
        t = t.replace(old, new)
        total += c
    if t != o:
        open(p, "w", encoding="utf-8", newline="").write(t)
        print(f"  patched {rel}")

C = lambda h: f"Color(0xFF{h})"

# ---- core theme (common.dart) ----
patch("flutter/lib/common.dart", [
    ("static const Color grayBg = Color(0xFFEFEFF2);", f"static const Color grayBg = Color(0xFF{IV});", True),
    ("static const Color accent = Color(0xFF0071FF);", f"static const Color accent = Color(0xFF{MID});", True),
    ("static const Color accent50 = Color(0x770071FF);", f"static const Color accent50 = Color(0x77{MID});", True),
    ("static const Color accent80 = Color(0xAA0071FF);", f"static const Color accent80 = Color(0xAA{MID});", True),
    ("static const Color idColor = Color(0xFF00B6F0);", f"static const Color idColor = Color(0xFF{MID});", True),
    ("static const Color cmIdColor = Color(0xFF21790B);", f"static const Color cmIdColor = Color(0xFF{MID});", True),
    ("static const Color button = Color(0xFF2C8CFF);", f"static const Color button = Color(0xFF{DEEP});", True),
    ("me: Colors.greenAccent,", f"me: Color(0xFF{IV}),", True),
    ("me: Colors.green,", f"me: Color(0xFF{NB}),", True),
    # light elevated buttons
    ("        backgroundColor: MyTheme.accent,\n        shape: RoundedRectangleBorder(",
     f"        backgroundColor: Color(0xFF{NB}),\n        foregroundColor: Color(0xFF{IV}),\n        shape: RoundedRectangleBorder(", True),
    # dark elevated buttons
    ("        backgroundColor: MyTheme.accent,\n        foregroundColor: Colors.white,\n",
     f"        backgroundColor: Color(0xFF{IV}),\n        foregroundColor: Color(0xFF{NB}),\n", True),
    ("primary: Colors.blue, secondary: accent, background: grayBg",
     f"primary: Color(0xFF{NB}), secondary: accent, background: grayBg", True),
    ("      primary: Colors.blue,\n      secondary: accent,",
     f"      primary: Color(0xFF{IV}),\n      secondary: accent,", True),
    # dark surfaces -> neutral near-black
    ("0xFF18191E", f"0xFF{NB}", True),
    ("0xFF24252B", "0xFF171717", True),
    ("static const Color canvasColor = Color(0xFF212121);", "static const Color canvasColor = Color(0xFF111111);", False),
    # message box icon colours
    ("return Color(0xFFAD448E);", f"return Color(0xFF{MID});", False),
    ("return Color(0xFF32bea6);", f"return Color(0xFF{MID});", False),
    ("return Color(0xFF2C8CFF);", f"return Color(0xFF{MID});", False),
    ("0xFF2c8cff", f"0xFF{DEEP}", False),
    ("        color: Colors.blue,\n", f"        color: Color(0xFF{MID}),\n", False),
], core=True)

patch("flutter/lib/consts.dart", [
    ("const Color kColorWarn = Color.fromARGB(255, 245, 133, 59);",
     f"const Color kColorWarn = Color(0xFF{CONNECTING});", True),
], core=True)

# ---- home page: ID text, status, install card ----
patch("flutter/lib/desktop/pages/desktop_home_page.dart", [
    ("const borderColor = Color(0xFF2F65BA);", f"const borderColor = Color(0xFF{MID});", False),
    ("                          fontSize: 22,\n                        ),",
     "                          fontSize: 22,\n                          color: " + BRIGHT + ",\n                        ),", False),
    ("Color.fromARGB(255, 226, 66, 188)", C(NB), False),
    ("Color.fromARGB(255, 244, 114, 124)", C(DEEP), False),
    ("const Color(0xFF0A9471)", f"const Color(0xFF{DEEP})", False),
    ("const Color(0xFFD0F7ED)", f"const Color(0xFF{SOFT})", False),
    ("Color.fromARGB(255, 198, 86, 157)", C(MID), False),
    ("Color.fromARGB(255, 247, 205, 232)", C(SOFT), False),
    ("Icon(Icons.info, color: Colors.amber, size: 18)", f"Icon(Icons.info, color: Color(0xFF{MID}), size: 18)", False),
])
patch("flutter/lib/desktop/pages/connection_page.dart", [
    ("                        ? Color.fromARGB(255, 50, 190, 166)\n",
     "                        ? " + BRIGHT + "\n", True),
], core=True)
patch("flutter/lib/common/widgets/peer_card.dart", [
    ("backgroundColor: online ? Colors.green : kColorWarn",
     f"backgroundColor: online ? const Color(0xFF{MID}) : const Color(0xFF{OFFLINE})", False),
])
patch("flutter/lib/common/widgets/dialog.dart", [
    ("const Color(0xFF0A9471)", f"const Color(0xFF{DEEP})", False),
    ("const Color(0xFFD0F7ED)", f"const Color(0xFF{SOFT})", False),
    ("Icon(Icons.info, color: Colors.amber)", f"Icon(Icons.info, color: Color(0xFF{MID}))", False),
])
patch("flutter/lib/desktop/widgets/titlebar_widget.dart", [
    ("const sidebarColor = Color(0xFF0C6AF6);", f"const sidebarColor = Color(0xFF{NB});", False),
    ("const backgroundStartColor = Color(0xFF0583EA);", f"const backgroundStartColor = Color(0xFF{NB});", False),
    ("const backgroundEndColor = Color(0xFF0697EA);", f"const backgroundEndColor = Color(0xFF{DEEP});", False),
])
patch("flutter/lib/desktop/pages/server_page.dart", [
    ("Color(0xff00bfe1)", C(MID), False),
    ("color: Colors.green[700]", f"color: const Color(0xFF{DEEP})", False),
])
patch("flutter/lib/models/model.dart", [
    ("backgroundColor: Colors.green[700]", f"backgroundColor: const Color(0xFF{DEEP})", False),
])
patch("flutter/lib/desktop/pages/port_forward_page.dart", [
    ("const Color(0xFF007F00)", f"const Color(0xFF{DEEP})", False),
])
patch("flutter/lib/common/widgets/custom_password.dart", [
    ("return Colors.blue;", f"return const Color(0xFF{MID});", False),
    ("return Colors.green;", f"return const Color(0xFF{DEEP});", False),
])
patch("flutter/lib/desktop/pages/remote_tab_page.dart", [
    ("Colors.orange.withOpacity(0.2)", f"Color(0xFF{MID}).withOpacity(0.2)", False),
    ("Colors.orange.withOpacity(0.5)", f"Color(0xFF{MID}).withOpacity(0.5)", False),
    ("Colors.orange[700]", C(DEEP), False),
])
for rel, pairs in {
    "flutter/lib/common/widgets/api_server_warning.dart": [("Colors.orange.shade700", C(MID))],
    "flutter/lib/common/widgets/keyboard_shortcuts/recording_dialog.dart": [
        ("Colors.orange.shade700", C(MID)), ("color: Colors.green", f"color: Color(0xFF{DEEP})")],
    "flutter/lib/desktop/widgets/install_directory_confirmation.dart": [("Colors.orange.shade700", C(MID))],
    "flutter/lib/common/widgets/address_book.dart": [("Icon(Icons.info, color: Colors.amber)", f"Icon(Icons.info, color: Color(0xFF{MID}))")],
    "flutter/lib/common/widgets/overlay.dart": [("rightColor: Colors.green", f"rightColor: Color(0xFF{MID})")],
    "flutter/lib/common/widgets/toolbar.dart": [("foregroundColor: Colors.blue,", f"foregroundColor: Color(0xFF{MID}),")],
    "flutter/lib/common/widgets/oidc_auth_status.dart": [
        ("Colors.blue.shade300", C("B5B3AC")), ("Colors.blue.shade800", C(DEEP))],
    "flutter/lib/desktop/widgets/remote_toolbar.dart": [("?? Colors.blueAccent", f"?? Color(0xFF{MID})")],
    "flutter/lib/desktop/widgets/update_progress.dart": [("AlwaysStoppedAnimation<Color>(Colors.blue)", f"AlwaysStoppedAnimation<Color>(Color(0xFF{MID}))")],
    "flutter/lib/models/ab_model.dart": [("contentColor: Colors.lightBlue", f"contentColor: Color(0xFF{MID})")],
    "flutter/lib/common/widgets/chat_page.dart": [("Colors.blueGrey", C("B5B3AC"))],
    "flutter/lib/desktop/pages/desktop_setting_page.dart": [
        ("decoration: const BoxDecoration(color: Color(0xFF2c8cff)),", f"decoration: const BoxDecoration(color: Color(0xFF{NB})),")],
}.items():
    patch(rel, [(a, b, False) for a, b in pairs])

if missing:
    print("GIA theme: REQUIRED tokens missing:\n  " + "\n  ".join(missing), file=sys.stderr)
    sys.exit(1)
print(f"GIA theme applied ({total} replacements).")
