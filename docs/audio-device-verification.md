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

### Completed Windows 7 verification: AMATEUR_JOINED

A live send/receive test was completed on Windows 7 using the amateur-joined CLI sender and the receiver GUI.

Sender command:

```powershell
python morse_sound_generator/main.py -m amateur-joined
```

Exact message entered:

```text
[ホレ] テスト テスト。
テスト、123。。
テスト、シテ、イマス。
[ラタ]
```

The receiver export reported:

- Receive mode: `和文（アマチュア連接）`
- Received records: **32**
- Uncertain records: **0**
- Final interpretation:

```text
[ホレ] テスト テスト。
テスト、123。。
テスト、シテ、イマス。
[ラタ]
```

The final interpretation exactly matches the transmitted message, including both application-control tokens, kana, punctuation, ordinary Arabic digits, and line breaks.

### Candidate-selection evidence

The export marks the following records as `利用者選択`:

- `.-.-.-`: the same physical code was individually resolved as both Japanese comma `、` and the joined-profile period extension `。` at different record positions.
- `.-.-`: the collision between `AA（改行）` and Wabun `ロ` was resolved as AA at the three line-boundary positions.
- `.----`, `..---`, and `...--`: selected as ordinary digits `1`, `2`, and `3` in the `AMATEUR_NUMERIC` namespace.

The receiver retained the full candidate sets in the export while recording the user's selected candidate for each affected record. The selected interpretations were reflected in the final reconstructed text. This is live GUI-operation evidence, not merely a FakeWidget test.

### Evidence status

- Real send/receive operation: **passed for this test message** (user-provided Windows 7 console and receiver export).
- Receiver export: **32 records; 0 uncertain records**.
- Automated regression suite: **322 passed in 11.01s** on Windows 7 / Python 3.8.10 (user-provided pytest log for the current work-branch HEAD).
- The test demonstrates the desktop audio route used for this session. The pasted diagnostic does not identify a PortAudio device index, so this record does not independently establish a device index or prove hot-plug behavior.
- This is a successful test of the stated message and environment; it is not a general measurement of microphone performance, noise tolerance, or recognition accuracy across devices.

The Wabun character candidates in this test belong to the amateur Wabun catalog. The legal-table transcription remains archive-only and is not used by the runtime sender, receiver, or candidate generation.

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
