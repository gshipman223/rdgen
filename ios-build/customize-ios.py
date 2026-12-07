#!/usr/bin/env python3
"""GIA RD branding + server presets for the RustDesk 1.5.x iOS (Flutter) target.

Mirrors what generator-macos.yml does for the Mac builds (server/key/api compiled in,
app name, company, links, icon, GIA black/ivory theme) for flutter/ios.
iOS RustDesk is controller-only. No device password or login is baked in.

Usage: customize-ios.py <rustdesk_root> <env.json from mkenv.py> <icon.png> <team_id> <bundle_id>
Fails loudly (exit 1) if a required token is missing.
"""
import json, os, re, subprocess, sys

root, envf, icon, team, bundle = sys.argv[1:6]
env = json.load(open(envf))
APP = "GIA RD"
COMP = env["compname"]
URL = env["urlLink"]
server, key, api = env["server"], env["key"], env["apiServer"]
missing = []

def P(rel): return os.path.join(root, *rel.split("/"))

def sub(rel, old, new, regex=False, required=True, count=0):
    p = P(rel)
    t = open(p, encoding="utf-8").read()
    if regex:
        n = len(re.findall(old, t, flags=re.M))
        t2 = re.sub(old, new, t, count=count, flags=re.M)
    else:
        n = t.count(old)
        t2 = t.replace(old, new) if not count else t.replace(old, new, count)
    if n == 0:
        if required: missing.append(f"{rel}: {old[:60]!r}")
        return 0
    open(p, "w", encoding="utf-8").write(t2)
    return n

# 1. server presets (same edits as generator-macos.yml "Set server/key/api")
host, _, port = server.partition(":")
sub("libs/hbb_common/src/config.rs", '"rs-ny.rustdesk.com"', f'"{host}"')
if port:
    p = int(port)
    for name, val in (("RENDEZVOUS_PORT", p), ("RELAY_PORT", p + 1), ("WS_RENDEZVOUS_PORT", p + 2), ("WS_RELAY_PORT", p + 3)):
        sub("libs/hbb_common/src/config.rs", rf"pub const {name}: i32 = \d+;", f"pub const {name}: i32 = {val};", regex=True)
sub("libs/hbb_common/src/config.rs", "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=", key)
sub("src/common.rs", "https://admin.rustdesk.com", api)
# 2. app name: compiled default (iOS has no custom.txt) + UI strings
sub("libs/hbb_common/src/config.rs", 'RwLock::new("RustDesk".to_owned())', f'RwLock::new("{APP}".to_owned())', count=1)
# (src/lang.rs already swaps "RustDesk" for get_app_name() at runtime, so lang keys stay intact)
sub("src/lang/en.rs", '("Slogan_tip", "Made with heart in this chaotic world!")', f'("Slogan_tip", "Powered by {APP}")', required=False)
sub("src/lang/en.rs", '("About RustDesk", "")', f'("About RustDesk", "About {APP}")', required=False)
# 3. company + links (mobile settings page)
for rel in ("Cargo.toml", "libs/portable/Cargo.toml", "src/main.rs", "flutter/lib/desktop/pages/desktop_setting_page.dart"):
    for o in ("Purslane Tech Pte. Ltd.", "Purslane Ltd."):
        sub(rel, o, COMP, required=False)
sub("flutter/lib/mobile/pages/settings_page.dart", "const url = 'https://rustdesk.com/';", f"const url = '{URL}';", required=False)
sub("flutter/lib/mobile/pages/settings_page.dart", "https://rustdesk.com/privacy.html", f"{URL}/privacy.html", required=False)
sub("flutter/lib/common.dart", "launchUrl(Uri.parse('https://rustdesk.com'));", f"launchUrl(Uri.parse('{URL}'));", required=False)
# 4. iOS project: name, bundle id, team, automatic signing
plist = P("flutter/ios/Runner/Info.plist")
for k in ("CFBundleDisplayName", "CFBundleName"):
    subprocess.run(["/usr/libexec/PlistBuddy", "-c", f"Set :{k} {APP}", plist], check=True)
subprocess.run(["/usr/libexec/PlistBuddy", "-c", "Add :ITSAppUsesNonExemptEncryption bool false", plist], check=False)
pbx = "flutter/ios/Runner.xcodeproj/project.pbxproj"
sub(pbx, "PRODUCT_BUNDLE_IDENTIFIER = com.carriez.flutterHbb;", f"PRODUCT_BUNDLE_IDENTIFIER = {bundle};")
sub(pbx, "DEVELOPMENT_TEAM = HZF9JMC8YN;", f"DEVELOPMENT_TEAM = {team};")
sub(pbx, r"CODE_SIGN_STYLE = Manual;", "CODE_SIGN_STYLE = Automatic;", regex=True, required=False)
sub(pbx, r'PROVISIONING_PROFILE_SPECIFIER = "?[^;]*"?;', 'PROVISIONING_PROFILE_SPECIFIER = "";', regex=True, required=False)
sub(pbx, r'"CODE_SIGN_IDENTITY\[sdk=iphoneos\*\]" = "[^"]*";', '"CODE_SIGN_IDENTITY[sdk=iphoneos*]" = "iPhone Developer";', regex=True, required=False)
# 5. icons: opaque full-bleed square (no alpha). Source is a white rounded tile on transparent
#    corners; crop to the tile and flatten on white so iOS never shows a black border.
from PIL import Image
src = Image.open(icon).convert("RGBA")
bb = src.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
tile = src.crop(bb) if bb else src
side = max(tile.size)
sq = Image.new("RGBA", (side, side), (255, 255, 255, 255))
sq.alpha_composite(tile, ((side - tile.width) // 2, (side - tile.height) // 2))
base = Image.new("RGB", (side, side), (255, 255, 255)); base.paste(sq, mask=sq.getchannel("A"))
d = P("flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset")
for f in os.listdir(d):
    m = re.match(r"Icon-App-([\d.]+)x[\d.]+@(\d)x\.png$", f)
    if not m: continue
    px = round(float(m.group(1)) * int(m.group(2)))
    base.resize((px, px), Image.LANCZOS).save(os.path.join(d, f), "PNG")   # RGB => no alpha channel
base.resize((512, 512), Image.LANCZOS).save(P("flutter/assets/icon.png"), "PNG")
subprocess.run(["magick", P("flutter/assets/icon.png"), "-flatten", "/tmp/gia_ios_icon.pbm"], check=True)
subprocess.run(["potrace", "--svg", "-o", P("flutter/assets/icon.svg"), "/tmp/gia_ios_icon.pbm"], check=True)

# 6. pre-filled GIA RD network defaults (same keys the desktop Admin build puts in default-settings)
cfg = json.dumps({"app-name": APP, "default-settings": {
    "custom-rendezvous-server": server, "relay-server": server, "api-server": api, "key": key}})
sub("src/common.rs", "pub fn read_custom_client(config: &str) {",
    "pub fn read_custom_client_unsigned(json: &str) {\n"
    "    let Ok(mut data) = serde_json::from_str::<std::collections::HashMap<String, serde_json::Value>>(json) else { return; };\n"
    "    if let Some(n) = data.remove(\"app-name\") { if let Some(n) = n.as_str() { *config::APP_NAME.write().unwrap() = n.to_owned(); } }\n"
    "    let mut m_d = HashMap::new(); for s in keys::KEYS_DISPLAY_SETTINGS { m_d.insert(s.replace(\"_\", \"-\"), s); }\n"
    "    let mut m_l = HashMap::new(); for s in keys::KEYS_LOCAL_SETTINGS { m_l.insert(s.replace(\"_\", \"-\"), s); }\n"
    "    let mut m_s = HashMap::new(); for s in keys::KEYS_SETTINGS { m_s.insert(s.replace(\"_\", \"-\"), s); }\n"
    "    let mut m_b = HashMap::new(); for s in keys::KEYS_BUILDIN_SETTINGS { m_b.insert(s.replace(\"_\", \"-\"), s); }\n"
    "    if let Some(v) = data.remove(\"default-settings\") { read_custom_client_advanced_settings(v, &m_d, &m_l, &m_s, &m_b, false); }\n"
    "}\n\npub fn read_custom_client(config: &str) {")
open(P("src/gia_defaults.json"), "w").write(cfg)
sub("src/flutter_ffi.rs", "    if custom_client_config.is_empty() {\n        crate::load_custom_client();\n    } else {",
    "    if custom_client_config.is_empty() {\n        crate::load_custom_client();\n"
    "        crate::common::read_custom_client_unsigned(include_str!(\"gia_defaults.json\"));\n    } else {")

# 7. orientations: all four on iPhone too (Duo outer display can be held any way up); no full-screen lock
pl = P("flutter/ios/Runner/Info.plist")
subprocess.run(["/usr/libexec/PlistBuddy", "-c", "Add :UISupportedInterfaceOrientations: string UIInterfaceOrientationPortraitUpsideDown", pl], check=False)
subprocess.run(["/usr/libexec/PlistBuddy", "-c", "Delete :UIRequiresFullScreen", pl], check=False, stderr=subprocess.DEVNULL)
if missing:
    print("MISSING TOKENS:\n  " + "\n  ".join(missing)); sys.exit(1)
print(f"customize-ios: OK app={APP!r} bundle={bundle} team={team} server={host}")
