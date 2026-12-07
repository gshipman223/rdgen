#!/bin/bash
set -uo pipefail
W=~/code/gia-ios; GB=~/code/giard-build
export PATH="$GB/flutter/bin:$HOME/.cargo/bin:/opt/homebrew/bin:$PATH"
cd $W/rustdesk/flutter
rm -rf $W/out/GIA-RD-iOS.xcarchive
xcodebuild -workspace ios/Runner.xcworkspace -scheme Runner -configuration Release \
  -destination 'generic/platform=iOS' -archivePath $W/out/GIA-RD-iOS.xcarchive \
  -allowProvisioningUpdates DEVELOPMENT_TEAM=65GNPK6TDT CODE_SIGN_STYLE=Automatic VERBOSE_SCRIPT_LOGGING=YES \
  archive > $W/logs/archive.log 2>&1
echo "ARCHIVE_EXIT $?"
