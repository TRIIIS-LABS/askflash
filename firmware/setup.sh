#!/bin/zsh
# Gets the tools that talk to the board into firmware/.venv. Nothing is installed outside this folder. Safe to run again.
set -eu
cd "${0:A:h}"
xcode-select -p > /dev/null 2>&1 || { echo "Python is missing. Install Xcode first, see SETUP.md"; exit 1 }
python3 -m venv .venv
.venv/bin/python3 -m pip install -q --disable-pip-version-check -r tools/requirements.txt
.venv/bin/python3 -c 'import esptool, serial, cryptography'
echo "Board tools ready"
