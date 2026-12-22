#!/bin/zsh
# run.sh studio.py | phone.py: used by the two apps. Same settings as your terminal, without opening one
# and without Oh My Zsh stopping to ask about updates.
cd "${0:A:h}"
logs="$HOME/Library/Application Support/Askflash"; mkdir -p -m 700 "$logs"
python=python3; [[ -x .venv/bin/python3 ]] && python="$PWD/.venv/bin/python3"
[[ -f build/libaskflash.dylib ]] || zsh build.sh
export DISABLE_AUTO_UPDATE=true ASKFLASH_RUN=$1 ASKFLASH_PYTHON=$python
exec zsh -lic 'exec $ASKFLASH_PYTHON $ASKFLASH_RUN' < /dev/null > "$logs/${1%.py}.log" 2>&1
