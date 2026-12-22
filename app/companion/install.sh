#!/bin/zsh
# Builds the app and puts it on the iPhone that is plugged in. Run sign.sh first.
set -eu
cd "${0:A:h}"
# Works even when the command line tools were installed before Xcode.
[[ "$(xcode-select -p)" == *CommandLineTools* && -d /Applications/Xcode.app ]] && export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
[[ -f Local.xcconfig ]] || { echo "Run sign.sh first"; exit 1 }
mkdir -p build
list=$(mktemp); trap 'rm -f $list' EXIT
xcrun devicectl list devices --json-output $list > /dev/null
phone=$(python3 phone.py $list) || exit 1
echo "Building. The first time takes a few minutes."
xcodebuild -project Askflash.xcodeproj -scheme Askflash -configuration Release -destination "id=$phone" -derivedDataPath build \
 -allowProvisioningUpdates -allowProvisioningDeviceRegistration build > build/iphone.log 2>&1 \
 || { grep -E 'error:|requires' build/iphone.log | sort -u | cut -c1-300 | head -12; echo "All details: app/companion/build/iphone.log"; exit 1 }
xcrun devicectl device install app --device "$phone" build/Build/Products/Release-iphoneos/Askflash.app > build/install.log 2>&1 \
 || { grep -iE 'error|reason' build/install.log | cut -c1-300 | head -8; exit 1 }
echo "Askflash is on the iPhone"
