#!/bin/zsh
# Run once after cloning: Python packages in app/mac/.venv, the runtime for this Mac, and the two Mac apps.
set -eu
cd "${0:A:h}"
python3 -m venv .venv
.venv/bin/python3 -m pip install -q --disable-pip-version-check -r requirements.txt
zsh build.sh
zsh apps.sh
echo "Ready. Open app/mac/Askflash.app"
