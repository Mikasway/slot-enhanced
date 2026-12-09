#!/bin/sh
# slot-enhanced: runs one PSP game in Anbernic's own PPSSPP, which draws with the GPU.
# Copy the stock OS's /mnt/vendor/deep/ppsspp/ folder to System/PPSSPP/ on this card.
# Called by launch_frontend.sh with the game's path; slot starts again when PPSSPP quits.
SYS="$(cd "$(dirname "$0")/.." && pwd)"
DIR="$SYS/PPSSPP"
[ -x "$DIR/PPSSPPSDL" ] || chmod +x "$DIR/PPSSPPSDL" 2>/dev/null
cd "$DIR" || exit 1

# PPSSPP's settings and the games' saves stay on the card, in System/PPSSPP/home.
export HOME="$DIR/home"
mkdir -p "$HOME"
export LD_LIBRARY_PATH="$DIR:$DIR/lib:$LD_LIBRARY_PATH"

gov=/sys/devices/system/cpu/cpufreq/policy0/scaling_governor
was="$(cat "$gov" 2>/dev/null)"
echo performance > "$gov" 2>/dev/null

echo "$(date '+%F %T') PPSSPP: $1"
./PPSSPPSDL "$1"
code=$?

[ -n "$was" ] && echo "$was" > "$gov" 2>/dev/null
exit $code
