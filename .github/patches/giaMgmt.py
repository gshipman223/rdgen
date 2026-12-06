#!/usr/bin/env python3
"""GIA RD remote-management agent: switch a RustDesk source tree to build with `gia_mgmt`.

Only used when a generator run asks for the agent (workflow input `gia_mgmt`). Stock builds
never fetch or run this file, so they stay byte-for-byte what they were.

enable (run in the checked-out RustDesk tree, before build.py / cargo):
    python3 giaMgmt.py enable <rustdesk-root> --pubkey <b64[,b64...]>
        [--source-repo owner/repo] [--source-commit <sha>]
  1. Fails unless the tree actually carries the agent (Cargo feature `gia_mgmt` and
     libs/gia_mgmt). Upstream rustdesk/rustdesk does not: point source_repo/source_ref at
     the fork (gshipman223/rustdesk @ gia-mgmt) or apply gia-mgmt.patch first.
  2. Validates the Ed25519 public key(s): base64, 32 bytes each. Prints each kid.
  3. Patches build.py get_features() to append 'gia_mgmt', so every path that asks
     build.py for features (macOS/Windows build, Linux drm --print-features) gets it.
  4. Exports the compile-time env the agent reads (option_env!):
       GIA_MGMT_ENABLED=1, GIA_MGMT_PUBKEY, GIA_MGMT_SOURCE_COMMIT, GIA_MGMT_SOURCE_REPO,
     plus GIA_MGMT_CARGO_FEATURE=",gia_mgmt" for workflows that call cargo directly.
     Written to $GITHUB_ENV when set (later steps), and printed as `export` lines on stdout
     so the same step can `eval "$(python3 giaMgmt.py enable ...)"`.

verify (after the build):
    python3 giaMgmt.py verify <binary> --pubkey <b64[,...]> [--key-only]
  Fails unless the binary contains the About line "Managed by GIA Consulting" and the
  public key string, i.e. the agent was compiled in and will not disable itself.
  --key-only checks just the key (macOS `service` binary: runs the agent, has no About UI).
"""
import argparse
import base64
import hashlib
import os
import re
import subprocess
import sys

ABOUT_LINE = b"Managed by GIA Consulting"
# On x86_64, rustc can inline the short About literal as mov-immediates, so the line is not a
# contiguous string in the binary. The glue's own log/module strings are, and only exist when
# src/gia_mgmt is compiled in, so accept those as the feature marker too.
GLUE_MARKERS = (b"librustdesk::gia_mgmt", b"gia_mgmt disabled: GIA_MGMT_PUBKEY")
BUILD_PY_MARK = "features.append('gia_mgmt')  # rdgen: GIA management agent"
DEFAULT_REPO = "gshipman223/rustdesk"


def die(msg):
    print(f"::error::gia_mgmt: {msg}", file=sys.stderr)
    sys.exit(1)


def parse_keys(value):
    keys = [k.strip() for k in (value or "").split(",") if k.strip()]
    if not keys:
        die("no public key given (GIA_MGMT_PUBKEY / gia_mgmt_pubkey is empty)")
    kids = []
    for k in keys:
        try:
            raw = base64.b64decode(k, validate=True)
        except Exception as e:  # binascii.Error
            die(f"public key is not base64: {e}")
        if len(raw) != 32:
            die(f"public key must be 32 bytes, got {len(raw)}")
        kids.append(hashlib.sha256(raw).hexdigest()[:8])
    return ",".join(keys), kids


def check_tree(root):
    cargo = os.path.join(root, "Cargo.toml")
    if not os.path.isfile(cargo):
        die(f"{cargo} not found")
    text = open(cargo, encoding="utf-8").read()
    if not re.search(r'^gia_mgmt\s*=\s*\[\s*"dep:gia_mgmt"\s*\]', text, re.M):
        die("Cargo.toml has no `gia_mgmt` feature: this source does not carry the agent. "
            "Build from the fork (source_repo=gshipman223/rustdesk, source_ref=gia-mgmt) "
            "or apply gia-mgmt.patch first.")
    if not os.path.isfile(os.path.join(root, "libs", "gia_mgmt", "Cargo.toml")):
        die("libs/gia_mgmt/Cargo.toml missing")


def patch_build_py(root):
    path = os.path.join(root, "build.py")
    s = open(path, encoding="utf-8").read()
    if BUILD_PY_MARK in s:
        print("build.py already appends gia_mgmt", file=sys.stderr)
        return
    # Anchor: the end of get_features() in RustDesk 1.5.x.
    anchor = '    print("features:", features)\n    return features\n'
    if s.count(anchor) != 1:
        die("build.py: get_features() end not found (anchor changed upstream?)")
    s = s.replace(anchor, f"    {BUILD_PY_MARK}\n" + anchor)
    open(path, "w", encoding="utf-8").write(s)
    print("build.py: get_features() now appends gia_mgmt", file=sys.stderr)


def git_head(root):
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ""


def cmd_enable(a):
    root = os.path.abspath(a.root)
    check_tree(root)
    keys, kids = parse_keys(a.pubkey)
    repo = a.source_repo or DEFAULT_REPO
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        die(f"bad source repo {repo!r} (want owner/repo)")
    commit = a.source_commit or git_head(root)
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", commit or ""):
        commit = ""  # build.rs then falls back to GITHUB_SHA / git; About links to the branch
    patch_build_py(root)
    env = {
        "GIA_MGMT_ENABLED": "1",
        "GIA_MGMT_PUBKEY": keys,
        "GIA_MGMT_SOURCE_REPO": f"https://github.com/{repo}",
        "GIA_MGMT_CARGO_FEATURE": ",gia_mgmt",
    }
    if commit:
        env["GIA_MGMT_SOURCE_COMMIT"] = commit
    gh_env = os.environ.get("GITHUB_ENV")
    if gh_env:
        with open(gh_env, "a", encoding="utf-8") as f:
            for k, v in env.items():
                f.write(f"{k}={v}\n")
    for k, v in env.items():
        print(f"export {k}='{v}'")
    print(f"gia_mgmt enabled: kid(s) {','.join(kids)}, source {repo}@{commit or '?'}", file=sys.stderr)


def cmd_verify(a):
    keys, kids = parse_keys(a.pubkey)
    data = open(a.binary, "rb").read()
    if not a.key_only and ABOUT_LINE not in data and not all(m in data for m in GLUE_MARKERS):
        die(f"{a.binary}: no {ABOUT_LINE.decode()!r}; the gia_mgmt feature was not compiled in")
    for k in keys.split(","):
        if k.encode() not in data:
            die(f"{a.binary}: public key {k} not embedded; GIA_MGMT_PUBKEY did not reach rustc")
    print(f"gia_mgmt verified in {a.binary} (kid {','.join(kids)})", file=sys.stderr)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enable")
    e.add_argument("root")
    e.add_argument("--pubkey", default=os.environ.get("GIA_MGMT_PUBKEY", ""))
    e.add_argument("--source-repo", default="")
    e.add_argument("--source-commit", default=os.environ.get("GIA_MGMT_SOURCE_COMMIT", ""))
    e.set_defaults(fn=cmd_enable)
    v = sub.add_parser("verify")
    v.add_argument("binary")
    v.add_argument("--pubkey", default=os.environ.get("GIA_MGMT_PUBKEY", ""))
    v.add_argument("--key-only", action="store_true")
    v.set_defaults(fn=cmd_verify)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
