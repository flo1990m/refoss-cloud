"""ToggleX channel helpers: pure functions, no Home Assistant dependency.

Channel 0 is the main switch, then one channel per outlet (and USB if present).
"""

from __future__ import annotations


def device_channels(device):
    """Return the device channels from its cloud record; the channels index is the channel."""
    channels = device.get("channels")

    if not isinstance(channels, list) or len(channels) <= 1:
        return [0]

    return list(range(len(channels)))


def channel_name(device, channel):
    """Return the channel name set in the Refoss app (devName), or None if empty."""
    channels = device.get("channels")

    if not isinstance(channels, list) or not 0 <= channel < len(channels):
        return None

    info = channels[channel]
    name = str(info.get("devName") or "").strip() if isinstance(info, dict) else ""
    return name or None


def togglex_payload(channel, onoff):
    """Build the payload of an Appliance.Control.ToggleX SET."""
    return {
        "togglex": {
            "channel": channel,
            "onoff": 1 if onoff else 0,
        }
    }


def apply_togglex(state, togglex):
    """Apply a togglex block to the state and return {channel: bool} of the channels read.

    Accepts a list (System.All, single-outlet push) or a single dict
    (MSS425F push). Channel 0 also updates state["onoff"].
    """
    if isinstance(togglex, dict):
        togglex = [togglex]

    if not isinstance(togglex, list):
        return {}

    changed = {
        item.get("channel", 0): bool(item.get("onoff", 0))
        for item in togglex
        if isinstance(item, dict)
    }
    state.setdefault("channels", {}).update(changed)

    if 0 in changed:
        state["onoff"] = changed[0]

    return changed
