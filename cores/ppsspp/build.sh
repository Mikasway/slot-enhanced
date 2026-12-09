#!/bin/sh
# Builds ppsspp_libretro.so for the H700 handhelds (aarch64, glibc 2.31) from PPSSPP v1.20.4
# with slot-enhanced.patch. Software rendering is what slot uses, but the core links GLESv2 and
# EGL, which the devices have (slot loads the same libraries).
#
# Needs: git, cmake, ninja, a C/C++ cross compiler for aarch64-linux-gnu (zig cc/c++ with
# -target aarch64-linux-gnu.2.31 works), GLES2/GLES3/EGL/KHR headers, and libGLESv2.so /
# libEGL.so to link against (stubs are enough). Pass the toolchain file as $1.
set -eu
TOOLCHAIN=${1:?usage: build.sh <cmake toolchain file> [out dir]}
OUT=${2:-$PWD/out}
HERE=$(cd "$(dirname "$0")" && pwd)
git clone --depth 1 --branch v1.20.4 https://github.com/hrydgard/ppsspp ppsspp-src
cd ppsspp-src
git submodule update --init --depth 1 libretro/libretro-common ffmpeg ext/armips ext/glslang \
  ext/SPIRV-Cross ext/rapidjson ext/miniupnp ext/zstd ext/cpu_features ext/rcheevos ext/naett \
  ext/libchdr ext/lua ext/freetype ext/nanosvg ext/aemu_postoffice ext/discord-rpc ext/OpenXR-SDK
(cd ext/armips && git submodule update --init --depth 1)
git apply "$HERE/slot-enhanced.patch"
mkdir -p build && cd build
cmake .. -G Ninja -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" -DCMAKE_BUILD_TYPE=Release -DLIBRETRO=ON \
  -DUSING_GLES2=ON -DUSING_EGL=OFF -DVULKAN=OFF -DUSE_DISCORD=OFF -DUSE_MINIUPNPC=OFF \
  -DUSE_SYSTEM_LIBPNG=OFF -DUSE_SYSTEM_FFMPEG=OFF -DUSE_SYSTEM_ZSTD=OFF -DUSE_SYSTEM_LIBZIP=OFF \
  -DUSE_SYSTEM_FREETYPE=OFF -DUSE_SYSTEM_LIBCHDR=OFF -DUNITTEST=OFF -DHEADLESS=OFF -DARM64=ON
ninja ppsspp_libretro
mkdir -p "$OUT/PPSSPP"
cp lib/ppsspp_libretro.so "$OUT/"
cp -r assets/. "$OUT/PPSSPP/"
echo "built $OUT/ppsspp_libretro.so; copy $OUT/PPSSPP to BIOS/PPSSPP on the card"
