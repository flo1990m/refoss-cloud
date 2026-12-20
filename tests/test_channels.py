"""Tests for the pure ToggleX channel helpers.

Fixtures come from an MSS425F diagnostics dump and a real MQTT capture,
with names and identifiers removed. The single-outlet cases are built from
the existing code: no single-outlet plug was available for the capture.
"""

import sys
from pathlib import Path

# Import the module directly: the refoss_cloud package imports Home Assistant.
sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "custom_components" / "refoss_cloud")
)

from channels import apply_togglex, channel_name, device_channels, togglex_payload  # noqa: E402

# Cloud record (devList) of an MSS425F: empty channel 0, 4 outlets, 1 USB.
MSS425F_DEVICE = {
    "deviceType": "mss425f",
    "channels": [
        {},
        {"type": "Switch", "devName": "Outlet A", "devIconId": "device001"},
        {"type": "Switch", "devName": "Outlet B", "devIconId": "device001"},
        {"type": "Switch", "devName": "Outlet C", "devIconId": "device001"},
        {"type": "Switch", "devName": "Outlet D", "devIconId": "device001"},
        {"type": "USB", "devName": "USB", "devIconId": "device001"},
    ],
}

# payload.all.digest.togglex of an Appliance.System.All response (MSS425F).
MSS425F_SYSTEM_ALL_TOGGLEX = [
    {"channel": 0, "onoff": 1, "lmTime": 1797757200},
    {"channel": 1, "onoff": 0, "lmTime": 1797727507},
    {"channel": 2, "onoff": 0, "lmTime": 1797764521},
    {"channel": 3, "onoff": 0, "lmTime": 1797727507},
    {"channel": 4, "onoff": 1, "lmTime": 1797775260},
    {"channel": 5, "onoff": 0, "lmTime": 1797764522},
]

# payload.togglex of an Appliance.Control.ToggleX PUSH (MSS425F): a single dict.
MSS425F_PUSH_TOGGLEX = {"lmTime": 1797776104, "channel": 5, "onoff": 1}


def new_state():
    return {"onoff": None, "channels": {}}


# Channel list


def test_channels_multi_outlet():
    assert device_channels(MSS425F_DEVICE) == [0, 1, 2, 3, 4, 5]


def test_channels_single_outlet_without_channels_field():
    assert device_channels({"deviceType": "mss310"}) == [0]


def test_channels_single_outlet_one_channel():
    assert device_channels({"deviceType": "mss310", "channels": [{}]}) == [0]


def test_channels_invalid_field():
    assert device_channels({"channels": None}) == [0]


# Channel name set in the app


def test_name_from_app():
    assert channel_name(MSS425F_DEVICE, 2) == "Outlet B"
    assert channel_name(MSS425F_DEVICE, 5) == "USB"


def test_name_main_missing():
    assert channel_name(MSS425F_DEVICE, 0) is None


def test_name_empty_or_unknown_channel():
    device = {"channels": [{}, {"type": "Switch", "devName": "  "}]}
    assert channel_name(device, 1) is None
    assert channel_name(device, 7) is None
    assert channel_name({"deviceType": "mss310"}, 0) is None


# On/off payload


def test_payload_outlet():
    assert togglex_payload(3, True) == {"togglex": {"channel": 3, "onoff": 1}}


def test_payload_main_unchanged():
    # Same payload as the previous command, which was fixed to channel 0.
    assert togglex_payload(0, False) == {"togglex": {"channel": 0, "onoff": 0}}


# State updates


def test_state_from_system_all():
    state = new_state()
    apply_togglex(state, MSS425F_SYSTEM_ALL_TOGGLEX)
    assert state["channels"] == {0: True, 1: False, 2: False, 3: False, 4: True, 5: False}
    assert state["onoff"] is True


def test_push_dict_only_updates_its_channel():
    state = new_state()
    apply_togglex(state, MSS425F_SYSTEM_ALL_TOGGLEX)
    changed = apply_togglex(state, MSS425F_PUSH_TOGGLEX)
    assert changed == {5: True}
    assert state["channels"] == {0: True, 1: False, 2: False, 3: False, 4: True, 5: True}
    assert state["onoff"] is True


def test_push_main_updates_onoff():
    state = new_state()
    apply_togglex(state, MSS425F_SYSTEM_ALL_TOGGLEX)
    apply_togglex(state, {"channel": 0, "onoff": 0, "lmTime": 1797776200})
    assert state["onoff"] is False
    assert state["channels"][0] is False


def test_push_single_outlet_list():
    state = new_state()
    changed = apply_togglex(state, [{"channel": 0, "onoff": 1}])
    assert changed == {0: True}
    assert state["onoff"] is True


def test_push_without_channel_means_channel_0():
    state = new_state()
    apply_togglex(state, [{"onoff": 0}])
    assert state["onoff"] is False


def test_togglex_missing_or_invalid():
    state = {"onoff": True, "channels": {0: True}}
    assert apply_togglex(state, None) == {}
    assert apply_togglex(state, []) == {}
    assert apply_togglex(state, "x") == {}
    assert state == {"onoff": True, "channels": {0: True}}
