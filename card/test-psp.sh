#!/bin/sh
set -eu

HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPT="$HERE/System/external/psp.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM

CARD="$TMP/card"
VENDOR="$TMP/vendor/deep/ppsspp"

fail() {
	echo "psp: $*" >&2
	exit 1
}

# A card with a stand-in PPSSPP: it reads its settings and writes a save through the memory
# stick written into it, as Anbernic's does with /mnt/vendor/deep/ppsspp.
setup() {
	rm -rf "$TMP/card" "$TMP/vendor"
	mkdir -p "$CARD/System/external" "$CARD/System/PPSSPP/lib" "$CARD/System/PPSSPP/PSP/SYSTEM"
	cp "$SCRIPT" "$CARD/System/external/psp.sh"
	echo shipped > "$CARD/System/PPSSPP/PSP/SYSTEM/ppsspp.ini"
	echo shipped > "$CARD/System/PPSSPP/PSP/SYSTEM/controls.ini"
	printf '#!/bin/sh\nshift 2\nexec sh "$@"\n' > "$CARD/System/PPSSPP/lib/ld-linux-aarch64.so.1"
	cat > "$CARD/System/PPSSPP/PPSSPPSDL" <<EOF
cat "$VENDOR/PSP/SYSTEM/ppsspp.ini" > "$TMP/read.ini"
mkdir -p "$VENDOR/PSP/SAVEDATA/ULES01367"
echo "\$1" > "$VENDOR/PSP/SAVEDATA/ULES01367/DATA.BIN"
EOF
}

play() {
	AGS_PPSSPP_STICK="$VENDOR" AGS_NO_LAB=1 sh "$CARD/System/external/psp.sh" "/games/A Game.iso" \
		> "$TMP/out.log" 2>&1 || fail "psp.sh failed: $(cat "$TMP/out.log")"
}

setup
play
[ -L "$VENDOR/PSP" ] || fail "the memory stick was not pointed at the card"
[ "$(cat "$TMP/read.ini")" = shipped ] || fail "PPSSPP did not read the settings shipped on the card"
[ "$(cat "$CARD/Saves/PSP/SAVEDATA/ULES01367/DATA.BIN" 2>/dev/null)" = "/games/A Game.iso" ] \
	|| fail "the save did not land in Saves/PSP on the card"
[ -d "$CARD/Saves/PSP/PPSSPP_STATE" ] || fail "no PPSSPP_STATE folder for the states"

echo mine > "$CARD/Saves/PSP/SYSTEM/ppsspp.ini"
play
[ "$(cat "$TMP/read.ini")" = mine ] || fail "the player's settings were overwritten by the shipped ones"
[ -L "$VENDOR/PSP" ] || fail "a second run broke the link"

# An earlier PPSSPP left a real memory stick on the console.
setup
mkdir -p "$VENDOR/PSP/SAVEDATA/OLD" "$VENDOR/PSP/SAVEDATA/BOTH" "$CARD/Saves/PSP/SAVEDATA/BOTH"
echo console > "$VENDOR/PSP/SAVEDATA/OLD/DATA.BIN"
echo console > "$VENDOR/PSP/SAVEDATA/BOTH/DATA.BIN"
echo card > "$CARD/Saves/PSP/SAVEDATA/BOTH/DATA.BIN"
play
[ "$(cat "$CARD/Saves/PSP/SAVEDATA/OLD/DATA.BIN" 2>/dev/null)" = console ] \
	|| fail "a save left on the console was not brought to the card"
[ "$(cat "$CARD/Saves/PSP/SAVEDATA/BOTH/DATA.BIN")" = card ] \
	|| fail "a save on the card was overwritten by the console's"
ls -d "$VENDOR"/PSP.old.* > /dev/null 2>&1 || fail "the console's memory stick was not kept aside"
[ -L "$VENDOR/PSP" ] || fail "the memory stick was not pointed at the card after the move"

# A link left pointing somewhere else is put right.
setup
mkdir -p "$VENDOR"
ln -s "$TMP/elsewhere" "$VENDOR/PSP"
play
[ "$(readlink "$VENDOR/PSP")" = "$CARD/Saves/PSP" ] || fail "a stale link was kept"

echo "psp: all passed"
