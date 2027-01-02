#!/bin/bash
# Two-pass loudness master for YouTube: -14 LUFS integrated, -1 dBTP ceiling.
# Usage: master.sh <input.mp4> <output.mp4>
set -e
IN="$1"; OUT="$2"
PASS1=$(ffmpeg -hide_banner -i "$IN" -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | tail -12)
MI=$(echo "$PASS1" | python3 -c "import sys,json; print(json.load(sys.stdin)['input_i'])" 2>/dev/null || echo "")
if [ -z "$MI" ]; then
  PASS1=$(ffmpeg -hide_banner -i "$IN" -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | grep -A12 Parsed_loudnorm | tail -12)
fi
MEASURED=$(echo "$PASS1" | python3 -c "
import sys, re, json
txt = sys.stdin.read()
m = re.search(r'\{[^{}]*\}', txt, re.S)
print(json.dumps(json.loads(m.group(0))))" 2>/dev/null)
I=$(echo "$MEASURED" | python3 -c "import sys,json; print(json.load(sys.stdin)['input_i'])")
TP=$(echo "$MEASURED" | python3 -c "import sys,json; print(json.load(sys.stdin)['input_tp'])")
LRA=$(echo "$MEASURED" | python3 -c "import sys,json; print(json.load(sys.stdin)['input_lra'])")
THRESH=$(echo "$MEASURED" | python3 -c "import sys,json; print(json.load(sys.stdin)['input_thresh'])")
echo "measured: i=$I tp=$TP lra=$LRA"
ffmpeg -y -hide_banner -loglevel error -i "$IN" \
  -af "loudnorm=I=-14:TP=-1:LRA=11:measured_I=$I:measured_TP=$TP:measured_LRA=$LRA:measured_thresh=$THRESH:linear=true" \
  -c:v copy -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "mastered -> $OUT"
ffmpeg -hide_banner -i "$OUT" -af loudnorm=print_format=json -f null - 2>&1 | grep -A4 Parsed_loudnorm | tail -4 | head -3
