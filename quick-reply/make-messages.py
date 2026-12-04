#!/usr/bin/env python3
"""Record the Quick Reply messages with a Home Assistant TTS voice.

Reads messages.txt (name | text), asks Home Assistant to speak each line, then uses
ffmpeg to make it louder and save it as a 16 kHz mono WAV, the format doorbell-say.sh
plays. Needs Python 3 (standard library only) and ffmpeg.

Set the voice in the settings below (or override them with --engine, --language,
--voice), then:

  export HA_TOKEN=<a long-lived access token>
  python3 make-messages.py

Copy the WAVs it writes (default: ./replies) to the folder doorbell-say.sh reads.
"""
import argparse, json, os, re, subprocess, sys, tempfile, urllib.request

# --- change these to match your setup ---------------------------------------
HA_URL = "http://homeassistant.local:8123"   # or set HA_URL in the environment
ENGINE = "tts.home_assistant_cloud"         # the TTS entity
LANGUAGE = "en-IE"                          # language and region: en-IE, en-GB, en-US, ...
VOICE = "EmilyNeural"                       # voice id; "" for engines without voices
# The access token is NOT set here: export HA_TOKEN so it never ends up in a file.
# ----------------------------------------------------------------------------

def ha(path, body=None):
    req = urllib.request.Request(
        os.environ.get("HA_URL", HA_URL).rstrip("/") + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + os.environ["HA_TOKEN"],
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--engine", default=ENGINE, help=f"TTS entity (default {ENGINE})")
    p.add_argument("--language", default=LANGUAGE, help=f"language and region (default {LANGUAGE})")
    p.add_argument("--voice", default=VOICE, help=f"voice id (default {VOICE or 'none'})")
    p.add_argument("--messages", default="messages.txt")
    p.add_argument("--out", default="replies")
    a = p.parse_args()
    if "HA_TOKEN" not in os.environ:
        sys.exit("set HA_TOKEN first (a long-lived access token)")

    os.makedirs(a.out, exist_ok=True)
    for line in open(a.messages, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, text = (s.strip() for s in line.partition("|"))
        if not re.fullmatch(r"[a-z_]{1,40}", name) or not text:
            sys.exit(f"bad line in {a.messages}: {line}")
        body = {"engine_id": a.engine, "message": text, "language": a.language}
        if a.voice:
            body["options"] = {"voice": a.voice}
        url = json.loads(ha("/api/tts_get_url", body))["url"]
        with urllib.request.urlopen(url, timeout=60) as r, tempfile.NamedTemporaryFile(suffix=".mp3") as tmp:
            tmp.write(r.read()); tmp.flush()
            wav = os.path.join(a.out, name + ".wav")
            # loudnorm: much louder without clipping; 16 kHz mono 16-bit for the doorbell
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", tmp.name,
                            "-af", "loudnorm=I=-11:TP=-1.0:LRA=4", "-ac", "1", "-ar", "16000",
                            "-c:a", "pcm_s16le", wav], check=True)
        print(f"{wav}  <- {text}")

if __name__ == "__main__":
    main()
