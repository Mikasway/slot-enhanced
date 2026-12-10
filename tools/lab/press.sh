#!/bin/sh
# Lab: presses the console's buttons by writing events into ANBERNIC-keys (/dev/input/event1).
# press.sh a b x y l1 r1 select start menu up down left right [hold:NAME:SECONDS] [wait:SECONDS]
# [chord:HELD:NAME] (HELD down, NAME tapped, HELD up: chord:select:r1 is SEL+R1)
Z='\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0\0'
SYN="$Z\0\0\0\0\0\0\0\0"
D=/dev/input/event1
code() {
	case $1 in
	a) echo '\060\001' ;; b) echo '\061\001' ;; y) echo '\062\001' ;; x) echo '\063\001' ;;
	l1) echo '\064\001' ;; r1) echo '\065\001' ;; select) echo '\066\001' ;;
	start) echo '\067\001' ;; menu) echo '\070\001' ;; l2) echo '\072\001' ;; r2) echo '\073\001' ;;
	esac
}
kdown() { printf "$Z\001\0$(code $1)\001\0\0\0$SYN" > $D; }
kup() { printf "$Z\001\0$(code $1)\0\0\0\0$SYN" > $D; }
key() { printf "$Z\001\0$(code $1)\001\0\0\0$SYN" > $D; sleep "$2"; printf "$Z\001\0$(code $1)\0\0\0\0$SYN" > $D; }
hat() { printf "$Z\003\0$1$2$SYN" > $D; sleep "$3"; printf "$Z\003\0$1\0\0\0\0$SYN" > $D; }
press() {
	case $1 in
	up) hat '\021\0' '\377\377\377\377' "$2" ;; down) hat '\021\0' '\001\0\0\0' "$2" ;;
	left) hat '\020\0' '\377\377\377\377' "$2" ;; right) hat '\020\0' '\001\0\0\0' "$2" ;;
	*) key "$1" "$2" ;;
	esac
}
for b in "$@"; do
	case $b in
	wait:*) sleep "${b#wait:}" ;;
	chord:*) n="${b#chord:}"; kdown "${n%%:*}"; sleep 0.25; press "${n#*:}" 0.15; sleep 0.1; kup "${n%%:*}" ;;
	hold:*) n="${b#hold:}"; press "${n%%:*}" "${n#*:}" ;;
	*) press "$b" 0.12 ;;
	esac
	sleep 0.3
done
