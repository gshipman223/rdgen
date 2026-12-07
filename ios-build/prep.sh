#!/bin/bash
# iOS prep: additive only (new rust target, flutter ios artifacts, vcpkg arm64-ios into a separate install root)
set -e
export GB=~/code/giard-build
export PATH="$GB/flutter/bin:$HOME/.cargo/bin:/opt/homebrew/bin:$PATH" HOMEBREW_NO_AUTO_UPDATE=1
cd ~/code/gia-ios/rustdesk
rustup target add aarch64-apple-ios --toolchain 1.81
echo PREP_RUST_OK
flutter precache --ios 2>&1 | tail -3
echo PREP_FLUTTER_OK
export VCPKG_ROOT=$GB/vcpkg VCPKG_DEFAULT_HOST_TRIPLET=arm64-osx
$VCPKG_ROOT/vcpkg install --triplet arm64-ios --x-install-root="$HOME/code/gia-ios/vcpkg_installed" \
  --x-buildtrees-root="$HOME/code/gia-ios/vcpkg_buildtrees" --x-packages-root="$HOME/code/gia-ios/vcpkg_packages" --clean-after-build
echo PREP_VCPKG_OK
echo PREP_ALL_DONE
