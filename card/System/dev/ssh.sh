#!/bin/sh
# slot-enhanced: SSH into the console, for debugging it live. Off until the card holds
# Config/ssh/authorized_keys (the public keys allowed in, one per line): only those keys get in,
# never a password. Started by launch_frontend.sh before each start of slot; it keeps running
# across slot's restarts, and stops when Config/ssh/authorized_keys is gone.
# Dropbear (System/dev/dropbearmulti) listens on port 2222, as BaseOS runs its own SSH server on
# port 22 (password from baseos.conf); -s turns passwords off here. Its log is Logs/ssh.log.
SD="${SLOT_ROOT:-/mnt/sdcard}"
RUN="${SLOT_RUN:-/run}"
KEYS="$SD/Config/ssh/authorized_keys"
DIR="$RUN/slot-ssh"
PID="$DIR/dropbear.pid"
BIN="$SD/System/dev/dropbearmulti"

running() { [ -f "$PID" ] && [ -d "/proc/$(cat "$PID")" ]; }

if [ ! -s "$KEYS" ]; then
	running && kill "$(cat "$PID")" 2>/dev/null
	exit 0
fi
# The card's FAT shows every file as anyone's: dropbear wants its keys readable by root alone.
mkdir -p "$DIR" && chmod 700 "$DIR"
tr -d '\r' < "$KEYS" > "$DIR/authorized_keys" && chmod 600 "$DIR/authorized_keys"
running && exit 0

chmod +x "$BIN" 2>/dev/null
host="$SD/Config/ssh/host_ed25519"
[ -s "$host" ] || "$BIN" dropbearkey -t ed25519 -f "$host" > /dev/null 2>&1
cp "$host" "$DIR/host_ed25519" && chmod 600 "$DIR/host_ed25519"
"$BIN" dropbear -p 2222 -s -r "$DIR/host_ed25519" -D "$DIR" -P "$PID" \
	>> "$SD/Logs/ssh.log" 2>&1
