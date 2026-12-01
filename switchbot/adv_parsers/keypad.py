"""Keypad parser."""

from __future__ import annotations

import logging

_LOGGER = logging.getLogger(__name__)


def process_wokeypad(
    data: bytes | None,
    mfr_data: bytes | None,
) -> dict[str, bool | int | None]:
    """Process woKeypad services data."""
    if data is None or mfr_data is None or len(data) < 3 or len(mfr_data) < 7:
        return {"battery": None, "attempt_state": None}

    _LOGGER.debug("mfr_data: %s", mfr_data.hex())
    if data:
        _LOGGER.debug("data: %s", data.hex())

    result: dict[str, bool | int | None] = {
        "battery": data[2] & 0b01111111,
        "attempt_state": mfr_data[6],
    }
    if len(mfr_data) >= 9:
        # Same alarm byte and bits as the Keypad Vision.
        result["lockout_alarm"] = bool(mfr_data[8] & 0b00000001)
        result["tamper_alarm"] = bool(mfr_data[8] & 0b00000010)
    return result
