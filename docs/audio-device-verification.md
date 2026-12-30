# Audio device verification (Issue #1)

This note records the supported verification path for the current Windows 7 workstation. It distinguishes a real send/receive check from device-switching scenarios that cannot be exercised on this machine.

## Current workstation device topology

User-confirmed available output device:

- PortAudio device index: `4`
- Display name: `Speakers (Realtek High Definition Audio)`
- Host API: `MME`
- Channel capacity: `0 input, 6 output`
- This is the only externally connected/enabled output device on this workstation.
- The Stereo Mixer responds to this output route; no alternative output device is available for a meaningful hardware-switching comparison.

Previously confirmed receive route:

- Stereo Mixer input: PortAudio device index `2`
- PortAudio index `1` is Line Input and is not the input route used for the desktop-loopback test.

## Practical send-to-receive verification

The intended workstation workflow is:

1. Run the Morse sender and decoder on the same desktop.
2. Select the available Realtek speaker output in the sender (or use the system default when it resolves to the same route).
3. Select Stereo Mixer input index `2` in the decoder.
4. Send a Morse message; the Stereo Mixer captures the desktop output and feeds it to the decoder.

A Windows 7 hardware session previously showed the decoder diagnostic `device=2` and successfully decoded `CQ CQ CQ` from desktop audio. This validates the current desktop-output-to-Stereo-Mixer receive path. It does not demonstrate switching among multiple physical output devices.

## Amateur Wabun live loopback verification

The existing hardware evidence above covers an International Morse message only. It must not be used as evidence that either Japanese Wabun profile has passed a real audio send/receive test.

The next hardware check uses the already confirmed desktop-output-to-Stereo-Mixer route; it does not require a microphone or a second physical output device.

### Test setup

1. Start the receiver with `python morse_decoader\\main.py`.
2. Select the Stereo Mixer input (currently PortAudio index `2`; select by the displayed device label rather than assuming the index can never change).
3. Set the receive mode to **和文（アマチュア連接）**, then start decoding.
4. Start the sender with `python morse_sound_generator\\tk_main.py`.
5. Set the output device to `Speakers (Realtek High Definition Audio)` (currently PortAudio index `4`).
6. Set the send mode to **和文（アマチュア連接）**.
7. Send this short test message exactly as written: `[ホレ]ア[ラタ]`.

### Expected observations

- The receiver should detect the physical code `-..---` and show `[ホレ]` as an application-control candidate.
- It should detect the physical code `...-.` and show `[ラタ]` as an application-control candidate.
- The intervening kana should be decoded using the inherited Japanese legal table.
- If a physical code has multiple candidates, the receiver must keep them visible and must not silently choose one.
- Receiving `[ラタ]` must not automatically stop reception, switch to International mode, or execute a correction.

### Evidence status

- Automated tests: **275 passed** on Windows 7 / Python 3.8.10 at work-branch commit `b7429ca` (user-provided `pytest -v` log, 10.46 seconds).
- Synthetic PCM integration: covers Wabun sender timing, voiced-kana component tokens, and the parenthesis collision; this is not a hardware test.
- Real Stereo Mixer loopback for `AMATEUR_JOINED`: **pending**. No result is claimed until the above message is sent through the actual sender and received by the GUI.

Record the observed device labels, the two control-code rows and candidate labels, any uncertainty/overflow status, and whether the kana was decoded. A screenshot of the receiver candidate table is sufficient evidence; do not include personal station configuration.

## Scope decisions

| Item | Status | Evidence / limitation |
|---|---|---|
| Current Realtek output route feeding Stereo Mixer | Verified for the desktop send/receive workflow | Real device session decoded `CQ CQ CQ` through Stereo Mixer input index `2`; user confirms this is the only active output route that causes the mixer to respond. |
| Switching to a different physical output device | Not applicable on this workstation | No alternative externally connected/enabled output device is available. Do not treat this as a failed test or request an artificial device substitution. |
| Sender/receiver device-list refresh | Automated behavior test added | Tests cover retaining a still-present selection, falling back to the new default when the selected device disappears, and handling enumeration failure. |
| Unavailable device / stream-open error | Automated behavior coverage | Sender tests cover a stale selection that is no longer in the refreshed list; receiver tests cover a selected device whose input stream cannot be opened. Existing sender worker/lifecycle tests also cover player-construction failure and GUI error notification. Hardware removal/reconnection is not required to test the error path. |

## Automated test coverage added

`tests/test_audio_device_refresh.py` covers both sender and receiver GUI refresh behavior:

- Preserve the selected PortAudio index when it remains in the refreshed list.
- Fall back to the current default device if the previous selection disappears.
- On enumeration failure, reset selection to “システム既定” and show the error.
- Sender output-device status text reflects the available count or enumeration failure.
- A stale sender selection is rejected before a playback worker is started.
- Receiver stream-open failure is shown through the GUI error dialog.

GitHub Actions Run #209 completed successfully on code/test HEAD `32f678057b0e6d5b78b1998d29e0e016de601d34`: **166 tests passed**. The user then ran the same 166-test suite on Windows 7 / Python 3.8.10: **166 passed in 7.54s**. Both results include the eight audio-device GUI refresh/selection-error tests. Later changes to this document and `docs/morse-spec.md` are documentation-only.

## Verification boundary

The current setup validates the application's practical desktop audio route. It does not establish behavior for every PortAudio host API, every physical device, or every driver. Device enumeration and failure handling are covered separately by injected/mock-based tests; actual hardware hot-plug behavior remains environment-dependent.
