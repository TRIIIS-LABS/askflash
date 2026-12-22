#!/bin/zsh
# What is set up already? Changes nothing and shows no keys, passwords or accounts. The step numbers are those in SETUP.md.
setopt extendedglob
root=${0:A:h:h}
private="$HOME/Library/Application Support/Askflash"
row() { printf 'Step %-3s %-17s %-5s %s\n' "$@" }

# The sign-ins as the Mac helper sees them: your normal terminal settings, without those of the AI running this.
inshell() {
 env -i HOME="$HOME" USER="$USER" LOGNAME="$USER" SHELL=/bin/zsh TERM=dumb TMPDIR="${TMPDIR:-/tmp}" DISABLE_AUTO_UPDATE=true ASKFLASH_PROFILE="$profile" \
  PATH=/usr/bin:/bin:/usr/sbin:/sbin perl -e 'alarm 30; exec @ARGV' /bin/zsh -lic "$1" < /dev/null 2> /dev/null
}
profile=$(plutil -extract claude_profile raw "$private/studio.json" 2> /dev/null) || profile=""

version=$(<$root/scripts/version.txt)
[[ "$version" == *Format* ]] && version=$(git -C $root log -1 --format='%cs, %h' 2> /dev/null || echo "unknown version")
echo "Askflash from $version"
echo "macOS $(sw_vers -productVersion), $(uname -m), $(df -g "$HOME" | awk 'NR==2{print $4}') GB free, Homebrew $([[ -x /opt/homebrew/bin/brew || -x /usr/local/bin/brew ]] && echo yes || echo no)"

case "$root" in
 "$HOME"/Downloads/*|"$HOME"/Desktop/*|"$HOME"/Documents/*|*/Mobile\ Documents/*|*/CloudStorage/*) row 1 Folder todo "$root is not a good place to stay" ;;
 /private/tmp/*|/private/var/*) row 1 Folder todo "$root is emptied by macOS" ;;
 (#i)"$HOME"/askflash(|/*)) row 1 Folder todo "$root has the same name as the folder for finished devices" ;;
 *) row 1 Folder ok "$root" ;;
esac

xcode=/Applications/Xcode.app
dev=$(xcode-select -p 2> /dev/null) || dev=""
[[ "$dev" == *CommandLineTools* && -d $xcode ]] && dev=$xcode/Contents/Developer
if [[ -z "$dev" || "$dev" == *CommandLineTools* ]]; then row 3 Xcode todo "not installed"
elif ! DEVELOPER_DIR=$dev xcodebuild -checkFirstLaunchStatus > /dev/null 2>&1; then row 3 Xcode todo "installed, but has to be opened once"
else
 v=$(DEVELOPER_DIR=$dev xcodebuild -version 2> /dev/null | awk 'NR==1{print $2}')
 (( ${v%%.*} >= 26 )) && row 3 Xcode ok "$v" || row 3 Xcode todo "$v is too old, 26 or newer is needed"
fi

for engine check in claude 'auth status' codex 'login status'; do
 answer=$(inshell '[[ -n $ASKFLASH_PROFILE ]] && export CLAUDE_CONFIG_DIR=${~ASKFLASH_PROFILE}
  for t in $(command -v '$engine') ~/.local/bin/'$engine' /opt/homebrew/bin/'$engine' /usr/local/bin/'$engine' ~/.npm-global/bin/'$engine'; do
   [[ -x $t ]] && { $t '$check' > /dev/null 2>&1 && echo @in || echo @out; exit }
  done; echo @none')
 case "$answer" in
  *@in) row 4 "${(C)engine}" ok "signed in" ;;
  *@out) row 4 "${(C)engine}" todo "installed, not signed in" ;;
  *@none) row 4 "${(C)engine}" - "not installed" ;;
  *) row 4 "${(C)engine}" "?" "could not check" ;;
 esac
done

port=$(plutil -extract port raw "$private/studio.json" 2> /dev/null) || port=""
if [[ ! -f $root/app/mac/build/libaskflash.dylib || ! -d $root/app/mac/Askflash.app || ! -x $root/app/mac/.venv/bin/python3 ]]; then row 5 "Mac helper" todo "not set up"
elif [[ -z "$port" || "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$port/status)" != 401 ]]; then row 5 "Mac helper" todo "set up, not running"
else row 5 "Mac helper" ok "running"; fi

boards=(/dev/cu.usbmodem*(N))
row 6 "Board on USB" "$([[ $#boards -gt 0 ]] && echo yes || echo no)" "$([[ $#boards -gt 0 ]] && echo "something is plugged in, flash.sh check tells what")"
if [[ ! -f "$private/pair.json" ]]; then row 6 "Board on Wi-Fi" todo "has no Wi-Fi yet"
elif [[ ! -x $root/firmware/.venv/bin/python3 ]]; then row 6 "Board on Wi-Fi" "?" "was set up. Run firmware/setup.sh to see if it answers"
elif $root/firmware/.venv/bin/python3 -B $root/firmware/tools/board.py info > /dev/null 2>&1; then row 6 "Board on Wi-Fi" ok "answers"
else row 6 "Board on Wi-Fi" todo "was set up, does not answer now"; fi

[[ -f $root/app/iphone/Local.xcconfig ]] && row 7 "App signing" ok "" || row 7 "App signing" todo ""
[[ -d $root/app/iphone/build/Build/Products/Release-iphoneos/Askflash.app ]] && row 7 "App for iPhone" ok "built" || row 7 "App for iPhone" todo ""
[[ -f "$private/phone.json" ]] && row 8 "iPhone connected" ok "" || row 8 "iPhone connected" todo ""

models=("$HOME"/.cache/whisper-cpp/ggml-(large-v3-turbo-q5_0|small.en).bin(N))
whisper=$(inshell 'command -v whisper-cli || ls /opt/homebrew/bin/whisper-cli /usr/local/bin/whisper-cli')
if [[ -s "$private/elevenlabs.key" ]]; then row 9 Speech ok "ElevenLabs"
elif [[ -n "$whisper" && $#models -gt 0 ]]; then row 9 Speech ok "on this Mac"
else row 9 Speech - "off, typing works"; fi
