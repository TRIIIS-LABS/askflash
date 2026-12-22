file(GLOB lua_sources "../../runtime/lua/*.c")
idf_component_register(SRCS "main.cpp" "panel.c" "../../runtime/runtime.cpp" ${lua_sources}
    INCLUDE_DIRS "." "../../runtime" "../../runtime/lua"
    REQUIRES driver esp_lcd esp_timer read_lcd_id_bsp esp_psram esp_wifi esp_event esp_netif esp_http_server nvs_flash esp_partition mbedtls)
target_compile_definitions(${COMPONENT_LIB} PRIVATE LUAI_MAXCCALLS=48)
