# Builds the SeaBreeze shared library (SeaBreeze.dll, libseabreeze.so or libseabreeze.dylib)
cmake_minimum_required(VERSION 3.16)

project(SeaBreeze VERSION 3.1.0 LANGUAGES C CXX)

option(SEABREEZE_DEBUG "Enable the internal SeaBreeze logger (OOI_DEBUG)" OFF)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_C_STANDARD 99)
set(CMAKE_C_EXTENSIONS ON)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

# The DLL carries its own C/C++ runtime, so no Visual C++ redistributable is needed
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

file(GLOB_RECURSE SEABREEZE_SOURCES CONFIGURE_DEPENDS
  "${CMAKE_CURRENT_SOURCE_DIR}/src/*.c"
  "${CMAKE_CURRENT_SOURCE_DIR}/src/*.cpp")

# Keep only the native layer (USB, serial, sockets, system) of the target platform
if(WIN32)
  set(SEABREEZE_OTHER_NATIVE posix linux osx)
elseif(APPLE)
  set(SEABREEZE_OTHER_NATIVE windows winusb linux)
else()
  set(SEABREEZE_OTHER_NATIVE windows winusb osx)
endif()
foreach(dir IN LISTS SEABREEZE_OTHER_NATIVE)
  list(FILTER SEABREEZE_SOURCES EXCLUDE REGEX "/src/native/[a-z0-9]+/${dir}/")
endforeach()

add_library(seabreeze SHARED ${SEABREEZE_SOURCES})

target_include_directories(seabreeze PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)

if(SEABREEZE_DEBUG)
  target_compile_definitions(seabreeze PRIVATE OOI_DEBUG)
endif()

if(WIN32)
  set_target_properties(seabreeze PROPERTIES OUTPUT_NAME SeaBreeze)
  # The WinUSB and serial code passes wide strings, as in the original Unicode Visual Studio projects
  target_compile_definitions(seabreeze PRIVATE _WINDOWS WINDOWS BUILD_DLL UNICODE _UNICODE _CRT_SECURE_NO_WARNINGS)
  target_link_libraries(seabreeze PRIVATE winusb setupapi winmm ws2_32)
elseif(APPLE)
  set_target_properties(seabreeze PROPERTIES INSTALL_NAME_DIR "@rpath")
  target_link_libraries(seabreeze PRIVATE "-framework CoreFoundation" "-framework IOKit")
else()
  # The Linux USB layer uses the libusb-0.1 API (libusb-dev or libusb-compat)
  find_path(LIBUSB0_INCLUDE_DIR usb.h)
  find_library(LIBUSB0_LIBRARY NAMES usb)
  if(NOT LIBUSB0_INCLUDE_DIR OR NOT LIBUSB0_LIBRARY)
    message(FATAL_ERROR "libusb-0.1 not found; install libusb-dev (Debian/Ubuntu) or libusb-compat")
  endif()
  target_include_directories(seabreeze PRIVATE ${LIBUSB0_INCLUDE_DIR})
  target_link_libraries(seabreeze PRIVATE ${LIBUSB0_LIBRARY})
endif()

set_target_properties(seabreeze PROPERTIES POSITION_INDEPENDENT_CODE ON)

include(GNUInstallDirs)
install(TARGETS seabreeze
  RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
  LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
  ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(DIRECTORY include/ DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/seabreeze)
install(FILES LICENSE README.md DESTINATION ${CMAKE_INSTALL_DATADIR}/seabreeze)
if(UNIX AND NOT APPLE)
  install(FILES os-support/linux/10-oceanoptics.rules DESTINATION ${CMAKE_INSTALL_DATADIR}/seabreeze)
endif()
