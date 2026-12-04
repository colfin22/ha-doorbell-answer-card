# Doorbell answer screen for Home Assistant

A phone-style "answer / hang up" screen for a video doorbell, built from the
[Advanced Camera Card](https://github.com/dermotduffy/advanced-camera-card).
Tap the doorbell notification and you get the live video full screen with two buttons:

- **Green (bottom right):** answer. Starts two-way audio with your microphone already on.
- **Red (bottom left):** hang up. Ends the call and leaves the page, which also closes the stream.
  It works as "dismiss" if you don't answer.
- **Grey (bottom middle, optional):** Quick Reply. Opens a list of ready-made messages, such as
  "Hello, thank you for calling, but we can't get to the door." Tap one and a pre-recorded voice
  says it out of the doorbell speaker, without you answering. While it plays the card shows a
  speaker icon and "Playing: …", then a green tick and "Played: …" once it has finished.
  See [Quick Reply](#quick-reply).

Speaker mute and microphone mute stay in the card's menu.

<img src="images/answer-screen.png" width="300" alt="Answer screen: live video with a red hang-up button bottom left and a green answer button bottom right"> <img src="images/quick-reply-screen.png" width="300" alt="The same screen with the Quick Reply list open: three message buttons above red hang-up, grey Quick Reply and green answer buttons">

*Left: the answer screen. Right: with the Quick Reply list open. (Camera picture replaced with a placeholder.)*

There is no code here. It's a card configuration plus the pieces around it.

## What you need

- **Advanced Camera Card 8.x** (tested on 8.2.0).
- **Frigate with go2rtc**, and a go2rtc stream for the doorbell that offers **two-way audio**
  (a backchannel). See [`go2rtc-example.yaml`](go2rtc-example.yaml).
- **HTTPS** to Home Assistant. Browsers and the Companion app only allow the microphone on a secure page.
- A doorbell with a speaker, of course.

Tested with a Reolink Video Doorbell WiFi (`DB_566128M5MP_W`, firmware `v3.0.0.7106`) behind
[reostream](https://github.com/VoltTech21/reostream) 0.2.19, on Frigate 0.18.3 and the Android Companion app.

## Files

| File | What it is |
|---|---|
| [`doorbell-card.yaml`](doorbell-card.yaml) | The card. |
| [`view-example.yaml`](view-example.yaml) | A hidden dashboard view to hold it, so a notification can link straight to it. |
| [`notification-example.yaml`](notification-example.yaml) | An automation that pushes a notification whose tap opens the view. |
| [`go2rtc-example.yaml`](go2rtc-example.yaml) | The Frigate/go2rtc streams: one for recording, one for talk. |
| [`quick-reply/`](quick-reply/) | Optional Quick Reply messages: the play script, the Home Assistant part, and a script that records your own messages. |

## Setup

1. **Streams.** Give Frigate two go2rtc streams for the doorbell: the recording one with
   `#backchannel=0`, and a second one with the backchannel left on. Point Frigate's live view
   "Two-way talk" at the second one ([`go2rtc-example.yaml`](go2rtc-example.yaml)).
2. **View.** Add the hidden view from [`view-example.yaml`](view-example.yaml) to a dashboard,
   then put the card from [`doorbell-card.yaml`](doorbell-card.yaml) in it.
3. **Edit the card:** `camera_entity`, `go2rtc.stream` (the talk stream), and the hang-up
   `navigation_path`.
4. **Notification.** Make your doorbell press send a push whose tap opens the view
   ([`notification-example.yaml`](notification-example.yaml)).

## Notes

- **Use a sections view, not a panel view.** In a panel view the card is stretched to the full
  panel height, which on a phone pushes the buttons below the bottom of the screen.
- **`height: calc(100dvh - 120px)`** fills the screen under the Home Assistant header. If you
  have to scroll, or see a gap at the bottom, change the `120px`.
- **`fit: cover`** fills a portrait phone screen by cropping the sides of the picture, the way
  the Reolink app's call screen does. Use `fit: contain` to see the whole picture instead.
- **The mic only turns on when you press green**, not when the page opens.
- The buttons are placed by percentage (`top: 88%`, `left: 30%` / `70%`). Swap the `left`
  values if you want answer on the left.

## Quick Reply

Pre-recorded messages, played through the doorbell's own speaker with the same two-way audio
the answer button uses. The voice is any Home Assistant text-to-speech voice, recorded once
into small WAV files, so a tap plays straight away and still works if the internet is down.

How a tap gets to the speaker:

```
card button -> script.doorbell_quick_reply -> shell_command (SSH, locked-down key)
  -> doorbell-say.sh on the Docker host -> go2rtc API inside the Frigate container
  -> the doorbell's two-way audio
```

The SSH step is there because go2rtc's API (port 1984) only listens inside the Frigate
container, and Frigate's own web port doesn't pass "play this into the stream" through.
The key can run `doorbell-say.sh` and nothing else, and the script only plays files that
exist in the replies folder.

### Files

| File | What it is |
|---|---|
| [`quick-reply/doorbell-say.sh`](quick-reply/doorbell-say.sh) | Plays one message. Goes on the Docker host that runs Frigate. |
| [`quick-reply/messages.txt`](quick-reply/messages.txt) | Your messages: `name \| what the voice says`. |
| [`quick-reply/make-messages.py`](quick-reply/make-messages.py) | Records every line of `messages.txt` with a Home Assistant voice, as WAV files. |
| [`quick-reply/home-assistant.yaml`](quick-reply/home-assistant.yaml) | The Home Assistant package: shell command, scripts, and the helpers (see below). |
| [`quick-reply/authorized_keys.example`](quick-reply/authorized_keys.example) | The one-line SSH key entry that only allows the play script. |

### Helpers

The package creates three helpers. Nothing to set up by hand: they come with the package.

| Helper | What it does |
|---|---|
| `input_boolean.doorbell_quick_reply_open` | On while the message list is open. The grey button toggles it. |
| `input_select.doorbell_quick_reply_status` | `idle`, `playing`, `played` or `failed`. The card shows the speaker, tick or warning from it. |
| `input_text.doorbell_quick_reply_text` | The line the card shows, e.g. "Playing: We are not interested". |

`script.doorbell_quick_reply_clear` sets them back to `idle` and empty 4 seconds after a
message has finished.

### Setup

1. **Play script.** Copy `doorbell-say.sh` to `/opt/doorbell-say.sh` on the Docker host and
   `chmod 755` it. Check the settings at the top: the replies folder (on the host and inside
   the container), the Frigate container name, and the two-way audio stream.
2. **Messages.** Record them (next section) and copy the WAVs into the replies folder.
   `/opt/doorbell-say.sh list` shows what it can play, without playing anything.
3. **SSH key.** Follow [`authorized_keys.example`](quick-reply/authorized_keys.example):
   make the key in Home Assistant, add the one restricted line on the Docker host, and run the
   `list` check from Home Assistant.
4. **Home Assistant.** Add [`home-assistant.yaml`](quick-reply/home-assistant.yaml) as a
   package, change `DOCKER_HOST`, the reply list and `names` (the short text the card shows),
   then reload Shell commands, Input booleans, Input selects, Input texts and Scripts.
   No restart needed.
5. **Card.** The Quick Reply button, the list and the status are the last three elements of
   [`doorbell-card.yaml`](doorbell-card.yaml). Change the button titles and `reply` values
   to match your messages.
6. **Test** when it's OK to make noise at the front door: run `script.doorbell_quick_reply`
   from Developer tools, then from the card.

### Make your own messages

1. Edit [`messages.txt`](quick-reply/messages.txt): one message per line, `name | text`.
   The name is lowercase letters and `_`; it becomes the file name and the `reply` value.
2. Pick a voice. Any Home Assistant TTS works. To hear the voices, open
   **Settings > Voice assistants**, open a pipeline, and try them under Text-to-speech.
   The voice id is what that menu stores (for Home Assistant Cloud, e.g. `EmilyNeural`).
3. Set the voice in the settings at the top of
   [`make-messages.py`](quick-reply/make-messages.py): `HA_URL`, `ENGINE` (the TTS entity),
   `LANGUAGE` (language and region, e.g. `en-IE`, `en-GB`, `en-US`) and `VOICE`.
4. Record them. You need Python 3, ffmpeg and a long-lived access token
   (your profile > Security):

   ```bash
   export HA_TOKEN=<your token>
   python3 make-messages.py
   ```

   `--engine`, `--language` and `--voice` override the settings for one run.

   This writes `replies/<name>.wav`, made louder (`loudnorm`) and saved as 16 kHz mono,
   the format the doorbell plays. Copy them into the replies folder on the Docker host.
5. Add or change the matching entries in the script's reply list and `names`
   ([`home-assistant.yaml`](quick-reply/home-assistant.yaml)) and the card buttons, then
   reload Scripts.

### Notes

- **16 kHz, not 8 kHz.** `doorbell-say.sh` sends `pcm/16000`. 8 kHz (`pcmu`) also works but
  sounds muffled. Check what your camera offers with
  `curl -s 127.0.0.1:1984/api/streams?src=<your talk stream>` inside the Frigate container:
  look for the `sendonly` audio line. That output includes the camera address and password, so
  don't paste it anywhere public.
- **You may not hear the message on the live view.** reostream (0.2.18 and later) mutes the
  doorbell's mic while its speaker plays, to stop echo, so the card's "Playing" / tick status
  is how you know it went out.
  The tick only shows when the play script got an OK from go2rtc.
- **One message at a time.** A second tap while one is playing is skipped, and the card says
  "Didn't play: another message is still playing".
- **Mic off.** Play messages with the mic off. Tested with the live view open and the mic off.
- The list buttons use `service:` / `service_data:`. The Advanced Camera Card rejects the
  newer `action:` / `data:` keys on a `service-button`, and the whole card then shows
  "Configuration error".

## License

MIT. Worked through with Claude.
