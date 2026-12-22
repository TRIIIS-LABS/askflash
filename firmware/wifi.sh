#!/bin/zsh
# For the owner of the board, in your own Terminal window: gives the board your Wi-Fi over USB.
# The password goes to the board only. It is not saved on this Mac and not shown to anyone.
set -eu
here=${0:A:h}
[[ -x $here/.venv/bin/python3 ]] || zsh $here/setup.sh
exec $here/.venv/bin/python3 $here/tools/pair.py setup "$@"
