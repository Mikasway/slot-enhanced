#!/bin/sh
# slot-enhanced: runs one PSP game in the standalone PPSSPP of Anbernic's own OS, which draws
# with the GPU. Called by launch_frontend.sh with the game's path; slot starts again when
# PPSSPP quits.
#
# System/PPSSPP/ holds that PPSSPP with the runtime it was built against (glibc 2.35, its
# libstdc++, the SDL with Anbernic's "mali" video driver) in lib/: PPSSPPSDL asks for
# lib/ld-linux-aarch64.so.1 at /mnt/sdcard/System/PPSSPP and finds the rest through its rpath.
# The GPU driver comes from lib/gl/ (Anbernic's own Mali, which that SDL was made for) when
# the card has it, else from BaseOS. If PPSSPP cannot start with either, it leaves
# System/PPSSPP/broken and slot plays PSP games on its own core again until it is deleted.
SYS="$(cd "$(dirname "$0")/.." && pwd)"
DIR="$SYS/PPSSPP"
ROM="$1"
cd "$DIR" || exit 1
chmod +x PPSSPPSDL lib/ld-linux-aarch64.so.1 2>/dev/null

# PPSSPP keeps its settings and the games' saves in $XDG_CONFIG_HOME/ppsspp: System/ppsspp
# is System/PPSSPP on the card (FAT and exFAT ignore case), so they stay in this folder.
export XDG_CONFIG_HOME="$SYS"
export HOME="$DIR/home"
mkdir -p "$HOME"

gov=/sys/devices/system/cpu/cpufreq/policy0/scaling_governor
was="$(cat "$gov" 2>/dev/null)"
{ echo performance > "$gov"; } 2>/dev/null

run() {
	echo "$(date '+%F %T') PPSSPP (${2}): $ROM"
	if [ "$DIR" = /mnt/sdcard/System/PPSSPP ]; then
		LD_LIBRARY_PATH="$1" ./PPSSPPSDL "$ROM"
	else
		# The card is elsewhere: the loader is named by hand (assets may then go unfound).
		"$DIR/lib/ld-linux-aarch64.so.1" --library-path "$DIR/lib${1:+:$1}" ./PPSSPPSDL "$ROM"
	fi
}

# A PPSSPP that could not start is gone within seconds; one that ran a game is not.
tries=""
[ -f lib/gl/libmali.so.0 ] && tries="$DIR/lib/gl"
code=1
for gl in $tries system; do
	path="$gl"
	[ "$gl" = system ] && path=""
	start="$(date +%s)"
	run "$path" "${gl##*/}"
	code=$?
	took=$(($(date +%s) - start))
	echo "PPSSPP exited $code after ${took}s"
	[ "$code" -eq 0 ] || [ "$took" -ge 8 ] && break
done
if [ "$code" -ne 0 ] && [ "$took" -lt 8 ]; then
	echo "PPSSPP could not start: slot plays PSP games on its own core until System/PPSSPP/broken is deleted"
	echo "$(date '+%F %T') exit $code" > "$DIR/broken"
fi

[ -n "$was" ] && { echo "$was" > "$gov"; } 2>/dev/null
exit "$code"
