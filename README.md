# Doorbell answer screen for Home Assistant

A phone-style "answer / hang up" screen for a video doorbell, built from the
[Advanced Camera Card](https://github.com/dermotduffy/advanced-camera-card).
Tap the doorbell notification and you get the live video full screen with two buttons:

- **Green (bottom right):** answer. Starts two-way audio with your microphone already on.
- **Red (bottom left):** hang up. Ends the call and leaves the page, which also closes the stream.
  It works as "dismiss" if you don't answer.

Speaker mute and microphone mute stay in the card's menu.

<img src="images/answer-screen.png" width="300" alt="Answer screen: live video with a red hang-up button bottom left and a green answer button bottom right">

*(Camera picture replaced with a placeholder.)*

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

## License

MIT. Worked through with Claude.
