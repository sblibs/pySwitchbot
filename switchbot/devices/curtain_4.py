"""Bluetooth control for SwitchBot Curtain 4."""

from ..const import SwitchbotModel
from .device import SwitchbotEncryptedDevice, SwitchbotOperationError

SET_POSITION_COMMAND = "570f45010101"
QUIETDRIFT_POSITION_COMMAND = "570f4501040101"
STOP_COMMAND = "570f45010001"


class SwitchbotCurtain4(SwitchbotEncryptedDevice):
    """Control a Curtain 4 using its account-provisioned Bluetooth key."""

    _model = SwitchbotModel.CURTAIN_4
    _calibrated: bool | None = None

    def get_position(self) -> int | None:
        """Return the advertised percentage open."""
        return self._get_adv_value("position")

    def is_moving(self) -> bool | None:
        """Return advertised movement state."""
        return self._get_adv_value("inMotion")

    def is_calibrated(self) -> bool | None:
        """Return connected calibration if read, otherwise the advertised value."""
        if self._calibrated is not None:
            return self._calibrated
        return self._get_adv_value("calibration")

    async def get_basic_info(self) -> dict[str, bool | float | int] | None:
        """Read motor status over the encrypted connection."""
        result = await self._get_basic_info()
        if not self._check_command_result(result, 0, {1}):
            return None
        if len(result) != 8:
            raise SwitchbotOperationError("Unexpected Curtain 4 status length")
        # Curtain 4 uses the same basic status calibration bit as Curtain 3.
        self._calibrated = bool(result[5] & 0x04)
        return {
            "battery": result[1],
            "firmware": result[2] / 10.0,
            "position": 100 - min(result[6], 100),
            "inMotion": bool(result[5] & 0x43),
            "calibrated": self._calibrated,
        }

    async def open(self, *, quietdrift: bool = False) -> bool:
        return await self.set_position(100, quietdrift=quietdrift)

    async def close(self, *, quietdrift: bool = False) -> bool:
        return await self.set_position(0, quietdrift=quietdrift)

    async def stop(self) -> bool:
        """Stop the curtain at its current position."""
        return await self._send_movement_command(STOP_COMMAND)

    async def set_position(self, position: int, *, quietdrift: bool = False) -> bool:
        """Move to a percentage open, optionally using QuietDrift."""
        if not 0 <= position <= 100:
            raise ValueError("Position must be between 0 and 100")
        command = QUIETDRIFT_POSITION_COMMAND if quietdrift else SET_POSITION_COMMAND
        return await self._send_movement_command(f"{command}{100 - position:02x}")

    async def _send_movement_command(self, command: str) -> bool:
        result = await self._send_command(command, retry=0)
        return self._check_command_result(result, 0, {1})
