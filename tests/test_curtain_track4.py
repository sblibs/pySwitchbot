"""
Tests for SwitchbotCurtainTrack4 (encrypted Curtain Track 4).

Advertisement bytes below are from a real physical Curtain Track 4 capture
(MAC bytes replaced with a placeholder, state bytes unchanged), see the
switchbot-curtain-track4 reverse-engineering project. The device was
confirmed live (GATT connect + encrypted command round-trip) to be
protocol-identical to Curtain 3 for commands, except for requiring
encryption and a different advertisement byte layout - see
docs/protocol-notes.md in that project and
https://github.com/sblibs/pySwitchbot/issues/634 /
https://github.com/KifKick/ha-switchbot-ble/blob/main/docs/curtain-track-4.md
for independent corroboration.
"""

from __future__ import annotations

import pytest

from switchbot import SwitchbotCurtainTrack4, SwitchbotModel, parse_advertisement_data

from .test_adv_parser import generate_advertisement_data, generate_ble_device


def test_curtain_track4_advertisement():
    """Real capture: service/manufacturer data dispatches to Curtain Track 4."""
    service_data = bytes.fromhex("00204a0010c8e0")
    manufacturer_data = bytes.fromhex("010203040506be09001104204a89")

    adv = parse_advertisement_data(
        generate_ble_device("01:02:03:04:05:06", "Curtain Track 4"),
        generate_advertisement_data(
            manufacturer_data={2409: manufacturer_data},
            service_data={"0000fd3d-0000-1000-8000-00805f9b34fb": service_data},
        ),
    )

    assert adv is not None
    assert adv.data["modelName"] == SwitchbotModel.CURTAIN_TRACK_4
    assert adv.data["modelFriendlyName"] == "Curtain Track 4"
    assert adv.data["data"] == {
        "calibration": True,
        "groupMaster": False,
        "battery": 74,
        "inMotion": False,
        "position": 100,
        "deviceChain": 1,
        "extendedBattery": True,
    }


def test_curtain_track4_pairing_mode_advertisement_dispatch():
    """Pairing-mode product id variant (service byte 3 bit 0 set) also dispatches."""
    service_data = bytes.fromhex("00204a0110c8e0")
    manufacturer_data = bytes.fromhex("010203040506be09001104204a89")

    adv = parse_advertisement_data(
        generate_ble_device("01:02:03:04:05:06", "Curtain Track 4"),
        generate_advertisement_data(
            manufacturer_data={2409: manufacturer_data},
            service_data={"0000fd3d-0000-1000-8000-00805f9b34fb": service_data},
        ),
    )

    assert adv is not None
    assert adv.data["modelName"] == SwitchbotModel.CURTAIN_TRACK_4


def test_curtain_track4_requires_encryption_key():
    """SwitchbotCurtainTrack4 inherits SwitchbotEncryptedDevice's key validation."""
    ble_device = generate_ble_device("01:02:03:04:05:06", "Curtain Track 4")

    with pytest.raises(ValueError, match="key_id is missing"):
        SwitchbotCurtainTrack4(ble_device, key_id="", encryption_key="a" * 32)


def test_curtain_track4_model_defaults_without_explicit_model_kwarg():
    """`_model` class attribute is enough - no `model=` kwarg needed at call sites."""
    ble_device = generate_ble_device("01:02:03:04:05:06", "Curtain Track 4")
    # Dummy key of the right shape (2 hex chars / 32 hex chars) - not a real device key.
    device = SwitchbotCurtainTrack4(
        ble_device, key_id="01", encryption_key="00112233445566778899aabbccddeeff"
    )
    assert device._model is SwitchbotModel.CURTAIN_TRACK_4
