#!/bin/zsh
# Compile the shared runtime for this Mac.
set -eu
here=${0:A:h}; out=$here/build; mkdir -p $out/o; cd $out/o
clang -O2 -fPIC -c $here/../../runtime/lua/*.c
clang++ -O2 -std=c++17 -Wall -fPIC -c $here/../../runtime/runtime.cpp
clang++ -dynamiclib *.o -o $out/next.dylib
mv $out/next.dylib $out/libaskflash.dylib
