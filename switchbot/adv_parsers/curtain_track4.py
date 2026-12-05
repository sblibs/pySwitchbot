"""Library to handle connection with Switchbot."""

from __future__ import annotations

from typing import Any


def process_wocurtain_track4(
    data: bytes | None, mfr_data: bytes | None, reverse: bool = True
) -> dict[str, Any]:
    """
    Process Curtain Track 4 advertisement data.

    Byte layout differs from Curtain 3 (process_wocurtain in curtain.py):
    calibration lives in manufacturer data instead of service data, there is
    no motion bit, and the chain-length field is 4 bits wide instead of 3.
    Reverse-engineered from the SwitchBot app (not from this device's own
    traffic) by https://github.com/KifKick/ha-switchbot-ble/blob/main/docs/curtain-track-4.md,
    cross-referenced against https://github.com/sblibs/pySwitchbot/issues/634.
    """
    if not mfr_data or len(mfr_data) < 13:
        return {}

    position = mfr_data[8] & 0b01111111

    return {
        "calibration": bool(mfr_data[7] & 0b00000001),
        "groupMaster": bool(mfr_data[7] & 0b00000010),
        "battery": mfr_data[12] & 0b01111111,
        # Unlike Curtain 3, the Track 4 advertisement has no motion bit.
        # SwitchbotCurtain._update_motion_direction() treats inMotion=False
        # as "not moving" and resets is_opening/is_closing accordingly, so
        # passive (non-connected) opening/closing detection does not work
        # for this model - position itself is still accurate.
        "inMotion": False,
        "position": (100 - position) if reverse else position,
        "deviceChain": mfr_data[9] & 0b00001111,
        "extendedBattery": bool(mfr_data[13] & 0b10000000)
        if len(mfr_data) > 13
        else False,
    }
