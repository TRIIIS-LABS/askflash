cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
set(COMPONENTS main)
# The same source gives the same file on every computer, without the paths of the one that built it.
set(PROJECT_VER "1.0")
get_filename_component(runtime "${CMAKE_CURRENT_LIST_DIR}/../runtime" REALPATH)
idf_build_set_property(COMPILE_OPTIONS "-ffile-prefix-map=${runtime}=/runtime" APPEND)
project(askflash)
