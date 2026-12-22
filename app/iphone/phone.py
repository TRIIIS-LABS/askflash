"""Picks the iPhone from devicectl's list, for install.sh. Prints only what Xcode needs to find it."""
import json, sys

phones = [d for d in json.load(open(sys.argv[1]))["result"]["devices"]
          if d["hardwareProperties"].get("platform") == "iOS" and d["hardwareProperties"].get("deviceType") == "iPhone"
          and d["connectionProperties"].get("tunnelState") != "unavailable"]
wired = [d for d in phones if d["connectionProperties"].get("transportType") == "wired"]
if len(wired or phones) != 1:
    sys.exit("Plug in one iPhone by cable, unlock it and tap Trust." if not phones else "More than one iPhone is connected. Leave only one plugged in.")
phone = (wired or phones)[0]
if phone["connectionProperties"].get("pairingState") != "paired": sys.exit("Unlock the iPhone and tap Trust, then try again.")
if phone["deviceProperties"].get("developerModeStatus") == "disabled":
    sys.exit("Turn on Developer Mode on the iPhone: Settings, Privacy & Security, Developer Mode. It restarts. Then try again.")
if int(phone["deviceProperties"].get("osVersionNumber", "26").split(".")[0]) < 26: sys.exit("This iPhone needs iOS 26 or newer. Update it first.")
print(phone["hardwareProperties"]["udid"])
