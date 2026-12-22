# Made by others

Our own work is under the [Askflash licence](LICENSE). These parts are not ours and keep their own.

| What | Where | Licence |
| --- | --- | --- |
| [Lua 5.4.8](https://www.lua.org), © 1994-2025 Lua.org, PUC-Rio. Four files changed, [see here](runtime/README.md#changes-to-lua) | `runtime/lua/` | [MIT](runtime/LUA-LICENSE.txt) |
| [Inter](https://rsms.me/inter/) Bold, © The Inter Project Authors | `firmware/tools/Inter_28pt-Bold.ttf`, as pixels in `runtime/font.inc`, as shapes in the drawings | [SIL Open Font License 1.1](runtime/Inter-OFL.txt) |
| [read_lcd_id_bsp](https://github.com/waveshareteam/ESP32-S3-Touch-AMOLED-1.43) by Waveshare, unchanged | `firmware/components/read_lcd_id_bsp/` | [Apache 2.0](firmware/components/read_lcd_id_bsp/LICENSE) |
| Screen start-up and touch code based on Waveshare's `07_LVGL_Test` example from the same place. Rewritten to draw without LVGL, with touch and motion on one bus | `firmware/main/panel.c` | [Apache 2.0](firmware/components/read_lcd_id_bsp/LICENSE) |
| Days to calendar date, by [Howard Hinnant](https://howardhinnant.github.io/date_algorithms.html) | one function in `runtime/runtime.cpp` | Public domain |

**The ready-made firmware** in `firmware/prebuilt/` also contains [ESP-IDF 5.4.2](https://github.com/espressif/esp-idf) by Espressif with FreeRTOS, lwIP, Mbed TLS, wpa_supplicant and other libraries, and [esp_lcd_sh8601 2.0.1](https://components.espressif.com/components/espressif/esp_lcd_sh8601). All their notices are in [NOTICES.txt](firmware/prebuilt/NOTICES.txt). Pass that file on together with the firmware.

The iPhone app shows the Lua and Inter notices from `app/iphone/Askflash/Credits.txt`. It uses no other packages.

## Downloaded during setup, not included here

| What | For | Licence |
| --- | --- | --- |
| [Pillow](https://python-pillow.github.io) | Mac helper | MIT-CMU |
| [NumPy](https://numpy.org) | Mac helper, case | BSD 3-Clause, with parts under other licences |
| [esptool](https://github.com/espressif/esptool) | Putting the firmware on the board | GPL 2.0 or later |
| [pySerial](https://github.com/pyserial/pyserial) | Talking to the board | BSD 3-Clause |
| [cryptography](https://github.com/pyca/cryptography) | Talking to the board | Apache 2.0 or BSD 3-Clause |
| [cmake_utilities 0.5.3](https://components.espressif.com/components/espressif/cmake_utilities) | Building the firmware yourself | Apache 2.0 |
| The packages in `3d-files/requirements.txt` | Changing the case | See each package |

You install these yourself, under their own terms: Xcode (Apple), Claude Code (Anthropic), Codex (OpenAI), [whisper.cpp](https://github.com/ggml-org/whisper.cpp) and its models, and an ElevenLabs account if you want one.

## Not included

Waveshare's 3D model, drawings and photos of the board. The case was measured against them.

MagSafe is a trademark of Apple Inc. Other names belong to their owners. They are used here only to say what works with what.
