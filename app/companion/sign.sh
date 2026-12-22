#!/bin/zsh
# Makes companion/Local.xcconfig, which tells Xcode who signs the app. Needs an Apple account in Xcode.
# sign.sh            uses your team if there is only one, else lists them
# sign.sh TEAMID     uses that team
set -eu
cd "${0:A:h}"
if [[ -z "${1:-}" && -f Local.xcconfig ]] && ! grep -q ABCDE12345 Local.xcconfig; then echo "Signing is already set up in Local.xcconfig"; exit 0; fi
defaults export com.apple.dt.Xcode - | python3 -c '
import plistlib, re, secrets, sys
from pathlib import Path
wanted, file = sys.argv[1], Path("Local.xcconfig")
teams = {t["teamID"]: t for account in plistlib.loads(sys.stdin.buffer.read()).get("IDEProvisioningTeamByIdentifier", {}).values() for t in account}
if not teams: sys.exit("No Apple account in Xcode yet. Open Xcode, then Settings, Accounts, and add yours. Wait until your team shows up there.")
if not wanted and len(teams) == 1: wanted = next(iter(teams))
if wanted not in teams:
    print("Choose one and run: zsh app/companion/sign.sh TEAMID")
    for ident, t in teams.items(): print(" ", ident, t["teamName"], "(free, the app runs for 7 days)" if t.get("isFreeProvisioningTeam") else "")
    sys.exit(2)
# Keep the name, because a new one would be a second app on the iPhone.
old = re.search(r"^PRODUCT_BUNDLE_IDENTIFIER *= *(\S+)", file.read_text(), re.M) if file.exists() else None
name = old[1] if old and old[1] != "com.yourname.askflash" else "local.askflash.a" + secrets.token_hex(4)
file.write_text(f"DEVELOPMENT_TEAM = {wanted}\nPRODUCT_BUNDLE_IDENTIFIER = {name}\n")
print("Signing is set up in Local.xcconfig")
' "${1:-}"
