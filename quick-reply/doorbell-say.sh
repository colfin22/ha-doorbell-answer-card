#!/bin/bash
# Doorbell Quick Reply: play a pre-recorded message out of the doorbell speaker
# through Frigate's go2rtc two-way audio (backchannel).
#
# Runs on the Docker host where Frigate lives. Home Assistant calls it over SSH with
# a key that can run nothing else (see authorized_keys.example).
#
#   doorbell-say.sh <name>   play <REPLIES_DIR>/<name>.wav
#   doorbell-say.sh list     list the messages (plays nothing)
set -u

# --- change these to match your setup ---------------------------------------
REPLIES_DIR=/opt/frigate/config/doorbell-replies   # folder on the host
CONTAINER_DIR=/config/doorbell-replies             # the same folder inside the Frigate container
CONTAINER=frigate                                  # Frigate container name
STREAM=Doorbell_sub                                # go2rtc stream with two-way audio
CODEC=pcm/16000                                    # 16 kHz; use pcmu if your camera only takes 8 kHz
# ----------------------------------------------------------------------------
LOCK=/run/doorbell-say.lock

name="${1:-${SSH_ORIGINAL_COMMAND:-}}"
log() { logger -t doorbell-say "$*"; echo "$*"; }

if [ "$name" = list ]; then
  for f in "$REPLIES_DIR"/*.wav; do basename "$f" .wav; done; exit 0
fi
# Only plain names of files that exist: nothing else can reach the command line.
if ! [[ "$name" =~ ^[a-z_]{1,40}$ ]] || [ ! -f "$REPLIES_DIR/$name.wav" ]; then
  log "refused: unknown message \"${name:0:40}\""; exit 2
fi

# One message at a time: a second tap while one is playing is skipped.
exec 9>"$LOCK"
flock -n 9 || { log "busy: a message is already playing, skipped $name"; exit 3; }

bytes=$(stat -c %s "$REPLIES_DIR/$name.wav")
secs=$(( (bytes - 44) / 32000 + 1 ))               # 16 kHz mono 16-bit WAV = 32000 bytes/s

# go2rtc's API only listens inside the Frigate container (port 1984 is not published).
code=$(docker exec "$CONTAINER" curl -s -o /dev/null -w "%{http_code}" -X POST \
  "http://127.0.0.1:1984/api/streams?dst=$STREAM&src=ffmpeg:$CONTAINER_DIR/$name.wav%23input=file%23audio=$CODEC")
log "play $name (${secs}s) -> go2rtc HTTP $code"
[ "$code" = 200 ] || exit 4
sleep "$secs"                                      # hold the lock until it has finished
