#!/bin/bash
# build trailer2 and encode the delivery file (<95 MB)
set -e; cd "$(dirname "$0")/.."
python3 trailer2/build.py
cd .tmp/t2; rm -f tp*.log*
ffmpeg -v error -y -i v.mp4 -c:v libx264 -preset slow -b:v 6800k -pass 1 -passlogfile tp -an -f null /dev/null
ffmpeg -v error -y -i v.mp4 -i a.wav -map 0:v -map 1:a -c:v libx264 -preset slow -b:v 6800k -maxrate 11000k -bufsize 14000k -pass 2 -passlogfile tp \
  -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart -shortest \
  ../../output/csi_trailer_hollywood_9x16.mp4
