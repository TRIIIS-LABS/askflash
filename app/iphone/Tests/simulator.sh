#!/bin/zsh
# Private arm64 simulator build. Never distribute this app bundle: it carries
# the pairing keys for this Mac's helper and display.
set -eu
cd "$(dirname "$0")/.."
here=$PWD
private="$HOME/Library/Application Support/Askflash"
out="$here/build"
[[ -f "$private/studio.json" ]] || { echo "Open app/mac/Askflash.app once first."; exit 1 }
mkdir -p "$out"
xcodebuild -project Askflash.xcodeproj -scheme Askflash -configuration Debug -destination 'generic/platform=iOS Simulator' -derivedDataPath "$out" ARCHS=arm64 ONLY_ACTIVE_ARCH=YES CODE_SIGN_IDENTITY=- build > "$out/build.log" 2>&1 || { grep -E 'error:|ld:|ndefined symbol' "$out/build.log" | sort -u | cut -c1-260 | tail -20; exit 1; }
app="$out/Build/Products/Debug-iphonesimulator/Askflash.app"
trap 'rm -f "$app/SimulatorPair.json" "$app/SimulatorStudio.json"' EXIT
# Without a paired display you can still build and preview.
[[ -f "$private/pair.json" ]] && install -m 600 "$private/pair.json" "$app/SimulatorPair.json"
install -m 600 "$private/studio.json" "$app/SimulatorStudio.json"
codesign -f -s - "$app" 2> /dev/null
xcrun simctl install "$1" "$app"
echo Installed
