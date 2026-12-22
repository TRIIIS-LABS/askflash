#!/bin/zsh
# flash.sh check             Is the right board plugged in? Changes nothing on it.
# flash.sh install --erase   Removes everything on the board and puts Askflash on it.
# flash.sh update            Newer Askflash firmware. Wi-Fi, key and the installed device stay.
set -eu
here=${0:A:h}
[[ -x $here/.venv/bin/python3 ]] || zsh $here/setup.sh
exec $here/.venv/bin/python3 $here/tools/flash.py "$@"
