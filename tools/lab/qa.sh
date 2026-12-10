#!/bin/sh
# qa.sh NAME "keys" ["keys" ...]: nav.sh run on the console itself, detached, so it keeps going
# while slot has Wi-Fi off (a cart is seated). After each group of keys: the visible half of the
# screen goes to /tmp/qa/NAME_i.bin ("0,0" header, as shot.py reads), and the speaker's state,
# two hw_ptr samples 1 s apart and slot.log's tail go to /tmp/qa/NAME.txt. /tmp/qa/NAME.done last.
name="$1"; shift
Q=/tmp/qa; mkdir -p $Q; rm -f $Q/"$name"_*.bin $Q/"$name".txt $Q/"$name".done
A=/proc/asound/card0/pcm0p/sub0/status
i=0
for keys in "$@"; do
	i=$((i + 1))
	/tmp/press.sh $keys wait:0.7
	y=$(cut -d, -f2 /sys/class/graphics/fb0/pan)
	{ echo "0,0"; dd if=/dev/fb0 bs=2880 skip="$y" count=480 2>/dev/null; } > $Q/"${name}_$i".bin
	{
		echo "== $i: $keys ($(date +%T))"
		for s in /proc/asound/card*/pcm*p/sub0/status; do
			c=${s#/proc/asound/}; c=${c%%/*}
			echo "sound $c: $(head -1 $s) $(grep hw_ptr $s)"
		done
		echo "mixer: $(amixer 2>/dev/null | grep -A3 -E "'(LINEOUT|SPK|Speaker|DAC)" | grep -o '\[o[nf]*\]' | tr '\n' ' ')"
		sleep 1; echo "       card0 $(grep hw_ptr $A)"
		echo "wlan0: $(ip -4 addr show wlan0 2>/dev/null | grep -o 'inet [0-9.]*')"
	} >> $Q/"$name".txt
done
echo "== slot.log" >> $Q/"$name".txt
tail -25 /mnt/sdcard/Logs/slot.log >> $Q/"$name".txt
touch $Q/"$name".done
