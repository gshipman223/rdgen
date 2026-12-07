#!/bin/bash
# GIA RD iOS (controller) build: brand + presets, Rust lib, Flutter, signed Xcode archive.
# Additive only: own source clone (~/code/gia-ios/rustdesk), own vcpkg install root, own outputs.
# Does not touch ~/code/giard-build outputs or the Mac/Windows pipelines.
# usage: build-ios.sh [build_number]
set -euo pipefail
GB=~/code/giard-build; W=~/code/gia-ios; RD=$W/rustdesk; KIT=$W/rdgen
TEAM=65GNPK6TDT; BUNDLE=com.giaconsulting.giard.ios
BN=${1:-$(date +%Y%m%d%H)}
export PATH="$GB/flutter/bin:$HOME/.cargo/bin:/opt/homebrew/bin:$PATH" HOMEBREW_NO_AUTO_UPDATE=1
export VCPKG_ROOT=$GB/vcpkg VCPKG_INSTALLED_ROOT=$W/vcpkg_installed RUSTUP_TOOLCHAIN=1.81
mkdir -p $W/secrets $W/out $W/logs && chmod 700 $W/secrets
cd "$RD"
git checkout -q -- . && git clean -fdq
git submodule foreach --quiet --recursive 'git checkout -q -- . && git clean -fdq'
cp $GB/bridge-cache/generated_bridge.dart flutter/lib/
cp $GB/bridge-cache/bridge_generated.h flutter/ios/Runner/
python3 $GB/mkenv.py admin $GB/secrets/fleetpw $W/secrets/env-ios.json >/dev/null
python3 $KIT/ios-build/customize-ios.py "$RD" $W/secrets/env-ios.json $GB/branding/icon.png $TEAM $BUNDLE
python3 $KIT/.github/patches/giaTheme.py "$RD"
sed -i '' -e "s/^version: .*/version: 1.5.3+$BN/" flutter/pubspec.yaml
echo "== rust lib (aarch64-apple-ios) $(date)"
cargo build --locked --features flutter,hwcodec --release --target aarch64-apple-ios --lib
echo "== flutter $(date)"
( cd $GB/flutter && git checkout -q -- . && git apply "$RD/.github/patches/flutter_3.24.4_dropdown_menu_enableFilter.diff" )
trap '(cd $GB/flutter && git checkout -q -- .)' EXIT
cd flutter
flutter pub get
flutter build ios --release --no-codesign --build-number "$BN" --build-name 1.5.3
echo "== archive $(date)"
rm -rf $W/out/GIA-RD-iOS.xcarchive
xcodebuild -workspace ios/Runner.xcworkspace -scheme Runner -configuration Release \
  -destination 'generic/platform=iOS' -archivePath $W/out/GIA-RD-iOS.xcarchive \
  -allowProvisioningUpdates DEVELOPMENT_TEAM=$TEAM CODE_SIGN_STYLE=Automatic \
  archive > $W/logs/archive.log 2>&1 ||
  { grep -E "error:|Signing|provision" $W/logs/archive.log | tail -30; echo ARCHIVE_FAILED; exit 1; }
/usr/libexec/PlistBuddy -c 'Print :ApplicationProperties:CFBundleIdentifier' -c 'Print :ApplicationProperties:CFBundleVersion' $W/out/GIA-RD-iOS.xcarchive/Info.plist
echo "BUILD_IOS_DONE $BN"
