#!/bin/zsh
# For people who change the firmware: builds it in an empty folder and replaces the ready-made files next to this script.
# Needs ESP-IDF 5.4.2, turned on in this window:  source ~/esp/esp-idf/export.sh
set -eu
here=${0:A:h}; root=$here/../..
[[ "$(idf.py --version 2> /dev/null)" == "ESP-IDF v5.4.2" ]] || { echo "Turn on ESP-IDF 5.4.2 first"; exit 1 }
work=$(mktemp -d /private/tmp/askflash.XXXXXX); trap 'rm -rf "$work"' EXIT
(cd $root && tar -cf - --exclude build --exclude .venv --exclude managed_components --exclude sdkconfig firmware runtime) | tar -xf - -C $work
cd $work/firmware
idf.py set-target esp32s3 > $work/log 2>&1 && cmake --build build -- -j${JOBS:-4} >> $work/log 2>&1 || { tail -30 $work/log; exit 1 }
for f in bootloader/bootloader.bin partition_table/partition-table.bin askflash.bin; do cp build/$f $here/; done
cd $here
if strings -n 4 *.bin | grep -iE "/Users/|/home/|/private/|$(id -un)"; then echo "The files hold something from this computer"; exit 1; fi
shasum -a 256 bootloader.bin partition-table.bin askflash.bin > SHA256SUMS
notice() { print -r -- "
========================================================================
$1
========================================================================
"; shift; cat "$@" }
c=$IDF_PATH/components
{ cat <<'N'
Licences of the software inside the ready-made firmware in this folder.

Askflash itself is under the Apache License 2.0, reproduced below. The name Askflash and the star have their own terms.
Copyright 2026 TRIIIS LABS and contributors. See LICENSE in the main folder.

The compiler's own libraries (libgcc and libstdc++, from GCC 14.2.0) are used under the GCC Runtime
Library Exception 3.1, which allows them in programs under any licence: https://www.gnu.org/licenses/gcc-exception-3.1.html
N
notice "Lua 5.4.8, with four changed files, see runtime/README.md" $root/runtime/LUA-LICENSE.txt
notice "Inter Bold, as pixels" $root/runtime/Inter-OFL.txt
notice "Apache License 2.0, for:
ESP-IDF 5.4.2 and its Wi-Fi and radio libraries, Copyright 2015-2025 Espressif Systems (Shanghai) CO LTD
esp_lcd_sh8601 2.0.1, Copyright Espressif Systems (Shanghai) CO LTD
Mbed TLS, Copyright The Mbed TLS Contributors
read_lcd_id_bsp and the start of main/panel.c, by Waveshare, changed as listed in THIRD_PARTY.md" $here/../components/read_lcd_id_bsp/LICENSE
notice "FreeRTOS kernel, Copyright (C) 2017 Amazon.com, Inc. or its affiliates" $c/freertos/FreeRTOS-Kernel/LICENSE.md
notice "lwIP" $c/lwip/lwip/COPYING
notice "wpa_supplicant" $c/wpa_supplicant/COPYING
notice "HTTP parser" $c/http_parser/LICENSE.txt
notice "TLSF memory allocator, Copyright (c) 2006-2016 Matthew Conte. BSD 3-Clause
FreeBSD net80211, Copyright (c) 2004-2008 Sam Leffler, Errno Consulting. The same without the third point" =(<<'N'
Redistribution and use in source and binary forms, with or without modification, are permitted provided
that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the
   following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and
   the following disclaimer in the documentation and/or other materials provided with the distribution.
3. Neither the name of the copyright holder nor the names of its contributors may be used to endorse or
   promote products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED
WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A
PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED
TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
POSSIBILITY OF SUCH DAMAGE.
N
)
notice "Xtensa processor support, Copyright (C) Tensilica Inc. MIT licence" =(sed -n '/Permission is hereby granted/,/SOFTWARE\.$/s/^ \* \{0,1\}//p' $c/xtensa/include/xtensa/xtruntime.h)
notice "Newlib" $c/newlib/COPYING.NEWLIB
} > NOTICES.txt
cat > BUILD.txt <<N
Askflash firmware 1.0 for the Waveshare ESP32-S3-Touch-AMOLED-1.43
Built with ESP-IDF v5.4.2 ($(git -C $IDF_PATH rev-parse HEAD)) and GCC $(xtensa-esp32s3-elf-gcc -dumpversion)
Same source, same files: build it yourself with make.sh and compare SHA256SUMS.

0x0      bootloader.bin
0x8000   partition-table.bin
0x10000  askflash.bin
N
cat SHA256SUMS
