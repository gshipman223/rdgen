#!/bin/bash
# Export the archive with App Store Connect distribution signing and upload it to TestFlight
# using the Apple ID signed in to Xcode > Settings > Accounts (team 65GNPK6TDT).
set -euo pipefail
W=~/code/gia-ios
xcodebuild -exportArchive -archivePath $W/out/GIA-RD-iOS.xcarchive \
  -exportOptionsPlist $W/rdgen/ios-build/ExportOptions-testflight.plist \
  -exportPath $W/out/export -allowProvisioningUpdates
echo UPLOAD_IOS_DONE
