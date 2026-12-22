#!/bin/zsh
# Makes Askflash.app and Connect iPhone.app next to this file.
set -eu
cd "${0:A:h}"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir "$t/icon.iconset"
for s in 16 32 128 256 512; do
 sips -z $s $s ../companion/Askflash/Assets.xcassets/AppIcon.appiconset/Mark.png --out "$t/icon.iconset/icon_${s}x$s.png" > /dev/null
 sips -z $((s*2)) $((s*2)) ../companion/Askflash/Assets.xcassets/AppIcon.appiconset/Mark.png --out "$t/icon.iconset/icon_${s}x$s@2x.png" > /dev/null
done
iconutil -c icns "$t/icon.iconset" -o "$t/icon.icns"
make() {  # name, bundle id, stay open?
 rm -rf "$1.app"
 osacompile ${3:+-s} -o "$1.app" "$t/script"
 rm -f "$1.app/Contents/Resources/Assets.car"; cp "$t/icon.icns" "$1.app/Contents/Resources/applet.icns"
 plutil -remove CFBundleIconName "$1.app/Contents/Info.plist" 2> /dev/null || true
 plutil -replace CFBundleIdentifier -string "$2" "$1.app/Contents/Info.plist"
 codesign -f -s - "$1.app" 2> /dev/null
}
# The helper runs while Askflash is open and stops when you quit it.
cat > "$t/script" <<'A'
on folderPath()
	return do shell script "dirname " & quoted form of POSIX path of (path to me)
end folderPath
on run
	do shell script "/bin/zsh " & quoted form of (folderPath() & "/run.sh") & " studio.py > /dev/null 2>&1 &"
end run
on idle
	return 3600
end idle
on quit
	do shell script "p=$(plutil -extract port raw \"$HOME/Library/Application Support/Askflash/studio.json\"); kill $(lsof -tnP -iTCP:${p:-19480} -sTCP:LISTEN) 2>/dev/null; true"
	continue quit
end quit
A
make Askflash local.askflash.mac stay
cat > "$t/script" <<'A'
on run
	set here to do shell script "dirname " & quoted form of POSIX path of (path to me)
	do shell script "/bin/zsh " & quoted form of (here & "/run.sh") & " phone.py > /dev/null 2>&1 &"
end run
A
make "Connect iPhone" local.askflash.connect ""
