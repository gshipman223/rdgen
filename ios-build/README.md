# GIA RD for iOS (controller)

Branded RustDesk 1.5.3 iOS app for remoting into GIA RD devices. iOS RustDesk is controller-only.

- Name: GIA RD. Bundle id: `com.giaconsulting.giard.ios`. Team: 65GNPK6TDT.
- Server presets compiled in from `~/code/giard-build/mkenv.py` (Admin variant): rendezvous/relay host, server key, API server.
  No device password or login is baked in; sign in inside the app to get the GIA RD address book.
- Icon: `~/code/giard-build/branding/icon.png`; theme: `.github/patches/giaTheme.py` (same as Mac builds).

## Build (Mac mini)
Layout: `~/code/gia-ios/{rustdesk (shared clone of giard-build/rustdesk-pristine), rdgen (this worktree, branch gia-ios), vcpkg_installed, out, logs}`.

1. One-off prep: `~/code/gia-ios/prep.sh` (rust target aarch64-apple-ios, `flutter precache --ios`, vcpkg arm64-ios into its own install root).
2. `ios-build/build-ios.sh [build_number]` -> `~/code/gia-ios/out/GIA-RD-iOS.xcarchive` (Xcode automatic signing, Apple ID in Xcode > Accounts).
3. `ios-build/upload-ios.sh` -> exports with App Store Connect distribution and uploads to TestFlight (internal testing only).

Additive only: does not touch `~/code/giard-build` outputs, its vcpkg install root, or the Mac/Windows pipelines
(the shared Flutter SDK patch is applied for the build and reset afterwards, same as run-build.sh).

## One-off machine requirements
- Xcode iOS platform component: `xcodebuild -downloadPlatform iOS -architectureVariant arm64 -buildVersion 26.2` (Xcode 26.2 refuses "Any iOS Device" without it; ~8 GB).
- The App Store Connect app record for `com.giaconsulting.giard.ios` must exist before the first upload.
