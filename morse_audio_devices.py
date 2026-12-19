"""Shared audio-device enumeration helpers for sender and receiver."""

try:
    from collections.abc import Mapping
except ImportError:  # Python 3.8 compatibility
    from collections import Mapping


def query_audio_devices(kind, sounddevice_module=None):
    """Return usable devices for input or output.

    Each result is a plain dictionary containing the PortAudio device index,
    display name, host API, channel capacity, and whether it is the default.
    The sounddevice module is injectable so this helper can be tested without
    audio hardware.
    """
    if kind not in ("input", "output"):
        raise ValueError("kind must be 'input' or 'output'")

    if sounddevice_module is None:
        import sounddevice as sounddevice_module

    all_devices = sounddevice_module.query_devices()
    default_pair = getattr(sounddevice_module.default, "device", (None, None))
    default_position = 0 if kind == "input" else 1
    try:
        default_index = default_pair[default_position]
    except (IndexError, TypeError):
        default_index = None

    channel_key = "max_input_channels" if kind == "input" else "max_output_channels"
    results = []
    for index, device in enumerate(all_devices):
        if not isinstance(device, Mapping):
            device = dict(device)
        channels = int(device.get(channel_key, 0) or 0)
        if channels <= 0:
            continue
        results.append({
            "index": index,
            "name": str(device.get("name", "Device {}".format(index))),
            "hostapi": device.get("hostapi"),
            "channels": channels,
            "is_default": index == default_index,
        })
    return results


def format_device_label(device):
    """Create a human-readable label that retains the PortAudio index."""
    label = "[{}] {}".format(device["index"], device["name"])
    if device.get("is_default"):
        label += " (default)"
    return label


def find_device_index(label, devices):
    """Resolve a displayed device label to its PortAudio index."""
    for device in devices:
        if format_device_label(device) == label:
            return device["index"]
    raise ValueError("選択されたオーディオデバイスが一覧にありません。")
