#!/bin/zsh
# Makes dist/askflash.zip from the last commit. Files that aren't committed stay out.
set -eu
cd "${0:A:h:h}"
[[ -z "$(git status --porcelain)" ]] || { echo "Commit your changes first"; exit 1 }
(cd firmware/prebuilt && shasum -a 256 --quiet -c SHA256SUMS)
mkdir -p dist
git archive --format=zip --prefix=askflash/ -o dist/askflash.zip HEAD
echo "dist/askflash.zip, $(stat -f %z dist/askflash.zip) bytes, from commit $(git rev-parse --short HEAD)"
shasum -a 256 dist/askflash.zip
