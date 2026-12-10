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
SD="$(dirname "$SYS")"
DIR="$SYS/PPSSPP"
ROM="$1"
cd "$DIR" || exit 1
chmod +x PPSSPPSDL lib/ld-linux-aarch64.so.1 2>/dev/null

export XDG_CONFIG_HOME="$SYS"
export HOME="$DIR/home"
mkdir -p "$HOME"

# Anbernic's PPSSPP has its memory stick written into the program, /mnt/vendor/deep/ppsspp (on
# the console's own storage), and XDG_CONFIG_HOME does not move it. Left alone, it never reads its
# settings (System/PPSSPP/PSP/SYSTEM), and the games' saves go to the console's few hundred MB,
# away from the card. Its PSP/ is made a link to Saves/PSP on the card, where slot's PSP core
# keeps its own saves: a game's saves follow it whichever of the two plays it, and an update,
# which clears from System/ whatever it does not ship, never reaches them. The settings shipped
# in System/PPSSPP/PSP/SYSTEM are copied there once; after that they are the player's.
VENDOR="${AGS_PPSSPP_STICK:-/mnt/vendor/deep/ppsspp}"
STICK="$SD/Saves/PSP"
memstick() {
	mkdir -p "$STICK/SYSTEM" "$STICK/SAVEDATA" "$STICK/PPSSPP_STATE" || return 1
	for f in ppsspp.ini controls.ini; do
		[ -f "$STICK/SYSTEM/$f" ] || [ ! -f "$DIR/PSP/SYSTEM/$f" ] \
			|| cp "$DIR/PSP/SYSTEM/$f" "$STICK/SYSTEM/$f" || return 1
	done
	mkdir -p "$VENDOR" || return 1
	[ -L "$VENDOR/PSP" ] && [ "$(readlink "$VENDOR/PSP")" = "$STICK" ] && return 0
	if [ -L "$VENDOR/PSP" ]; then
		rm -f "$VENDOR/PSP" || return 1
	elif [ -e "$VENDOR/PSP" ]; then
		# A memory stick an earlier PPSSPP left on the console: what it holds joins the card's,
		# without overwriting anything there, and the folder is kept aside, not deleted.
		(cd "$VENDOR/PSP" && find . -type f) | while IFS= read -r f; do
			[ -e "$STICK/$f" ] && continue
			mkdir -p "$(dirname "$STICK/$f")" && cp "$VENDOR/PSP/$f" "$STICK/$f"
		done
		mv "$VENDOR/PSP" "$VENDOR/PSP.old.$(date +%s)" || return 1
	fi
	ln -s "$STICK" "$VENDOR/PSP"
}
if memstick; then
	echo "memory stick: $VENDOR/PSP -> $STICK"
else
	echo "memory stick: could not point $VENDOR/PSP at $STICK, saves stay on the console"
fi

# The lab (tools/LAB.md): with SSH on, WiFi is brought back while PPSSPP runs, so it can be
# followed live. slot lets WiFi go as soon as a game goes in, and nothing else needs it here.
lab=""
if [ -s "$SD/Config/ssh/authorized_keys" ] && [ -f "$SD/Config/wifi.conf" ] \
	&& [ -z "${AGS_NO_LAB:-}" ]; then
	if sh "$SYS/slotlink.sh" wifi start "$SD/Config/wifi.conf" > /dev/null 2>&1; then
		/sbin/udhcpc -i wlan0 -S -t 5 -T 7 -b -p /run/udhcpc.wlan0.pid > /dev/null 2>&1
		lab=1
		echo "lab: WiFi up for SSH while PPSSPP runs"
	else
		echo "lab: could not bring WiFi up"
	fi
fi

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

[ -n "$lab" ] && sh "$SYS/slotlink.sh" wifi stop > /dev/null 2>&1
[ -n "$was" ] && { echo "$was" > "$gov"; } 2>/dev/null
exit "$code"
