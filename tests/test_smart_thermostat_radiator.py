from unittest.mock import AsyncMock, MagicMock

import pytest
from bleak.backends.device import BLEDevice

from switchbot import SwitchBotAdvertisement
from switchbot.adv_parsers.smart_thermostat_radiator import (
    process_smart_thermostat_radiator,
)
from switchbot.const.climate import ClimateAction, ClimateMode
from switchbot.const.climate import SmartThermostatRadiatorMode as STRMode
from switchbot.devices.device import SwitchbotOperationError
from switchbot.devices.smart_thermostat_radiator import (
    COMMAND_SET_MODE,
    COMMAND_SET_TEMP,
    SwitchbotSmartThermostatRadiator,
)

from . import SMART_THERMOSTAT_RADIATOR_INFO
from .test_adv_parser import AdvTestCase, generate_ble_device


def create_device_for_command_testing(
    adv_info: AdvTestCase,
    init_data: dict | None = None,
):
    ble_device = generate_ble_device("aa:bb:cc:dd:ee:ff", "any")
    device = SwitchbotSmartThermostatRadiator(
        ble_device, "ff", "ffffffffffffffffffffffffffffffff", model=adv_info.modelName
    )
    device.update_from_advertisement(
        make_advertisement_data(ble_device, adv_info, init_data)
    )
    device._send_command = AsyncMock()
    device._check_command_result = MagicMock()
    device.update = AsyncMock()
    return device


def make_advertisement_data(
    ble_device: BLEDevice, adv_info: AdvTestCase, init_data: dict | None = None
):
    """Set advertisement data with defaults."""
    if init_data is None:
        init_data = {}

    return SwitchBotAdvertisement(
        address="aa:bb:cc:dd:ee:ff",
        data={
            "rawAdvData": adv_info.service_data,
            "data": adv_info.data | init_data,
            "isEncrypted": False,
            "model": adv_info.model,
            "modelFriendlyName": adv_info.modelFriendlyName,
            "modelName": adv_info.modelName,
        }
        | init_data,
        device=ble_device,
        rssi=-80,
        active=True,
    )


@pytest.mark.asyncio
async def test_default_info() -> None:
    device = create_device_for_command_testing(SMART_THERMOSTAT_RADIATOR_INFO)

    assert device.min_temperature == 5.0
    assert device.max_temperature == 35.0
    assert device.preset_mode == STRMode.MANUAL.lname
    assert device.preset_modes == STRMode.get_modes()
    assert device.hvac_mode == ClimateMode.HEAT
    assert device.hvac_modes == {ClimateMode.OFF, ClimateMode.HEAT}
    assert device.hvac_action == ClimateAction.HEATING
    assert device.target_temperature == 35.0
    assert device.current_temperature == 28.0
    assert device.door_open() is False


@pytest.mark.asyncio
async def test_default_info_with_off_mode() -> None:
    device = create_device_for_command_testing(
        SMART_THERMOSTAT_RADIATOR_INFO, {"mode": STRMode.OFF.lname, "isOn": False}
    )
    assert device.hvac_action == ClimateAction.OFF


@pytest.mark.parametrize(
    ("mode", "expected_command"),
    [
        (ClimateMode.OFF, "570100"),
        (ClimateMode.HEAT, COMMAND_SET_MODE[STRMode.COMFORT.lname]),
    ],
)
@pytest.mark.asyncio
async def test_set_hvac_mode_commands(mode, expected_command) -> None:
    device = create_device_for_command_testing(SMART_THERMOSTAT_RADIATOR_INFO)

    await device.set_hvac_mode(mode)
    device._send_command.assert_awaited_with(expected_command)


@pytest.mark.parametrize(
    ("preset_mode", "expected_command"),
    [
        (STRMode.SCHEDULE.lname, COMMAND_SET_MODE[STRMode.SCHEDULE.lname]),
        (STRMode.MANUAL.lname, COMMAND_SET_MODE[STRMode.MANUAL.lname]),
        (STRMode.OFF.lname, COMMAND_SET_MODE[STRMode.OFF.lname]),
        (STRMode.ECO.lname, COMMAND_SET_MODE[STRMode.ECO.lname]),
        (STRMode.COMFORT.lname, COMMAND_SET_MODE[STRMode.COMFORT.lname]),
        (STRMode.BOOST.lname, COMMAND_SET_MODE[STRMode.BOOST.lname]),
    ],
)
@pytest.mark.asyncio
async def test_set_preset_mode_commands(preset_mode, expected_command) -> None:
    device = create_device_for_command_testing(SMART_THERMOSTAT_RADIATOR_INFO)

    await device.set_preset_mode(preset_mode)
    device._send_command.assert_awaited_with(expected_command)


@pytest.mark.asyncio
async def test_set_target_temperature_command() -> None:
    device = create_device_for_command_testing(SMART_THERMOSTAT_RADIATOR_INFO)

    await device.set_target_temperature(22.5)
    device._send_command.assert_awaited_with(
        COMMAND_SET_TEMP[STRMode.MANUAL.lname].format(temp=225)
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "match"),
    [
        (STRMode.OFF.lname, "Cannot set temperature when mode is OFF."),
        (STRMode.BOOST.lname, "Boost mode defaults to max temperature."),
    ],
)
async def test_set_target_temperature_with_invalid_mode(mode, match) -> None:
    device = create_device_for_command_testing(
        SMART_THERMOSTAT_RADIATOR_INFO, {"mode": mode}
    )

    with pytest.raises(SwitchbotOperationError, match=match):
        await device.set_target_temperature(22.5)


@pytest.mark.asyncio
async def test_get_basic_info_none() -> None:
    device = create_device_for_command_testing(SMART_THERMOSTAT_RADIATOR_INFO)
    device._get_basic_info = AsyncMock(return_value=None)

    assert await device.get_basic_info() is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("basic_info", "result"),
    [
        (
            b"\x01d\x08>\x14\x80\xe6\x00(\x82\xbe\x00T\x00\x82\x00\x00",
            [
                100,
                0.8,
                62,
                "off",
                "comfort",
                23.0,
                4.0,
                13.0,
                19.0,
                0,
                False,
                13.0,
                False,
            ],
        ),
        (
            b"\x01d\x08>#\x80\xf0\x00(\x82\xbe\x00T\x00\x82\x00\x00",
            [
                100,
                0.8,
                62,
                "comfort",
                "eco",
                24.0,
                4.0,
                13.0,
                19.0,
                0,
                False,
                13.0,
                False,
            ],
        ),
    ],
)
async def test_get_basic_info_parsing(basic_info, result) -> None:
    device = create_device_for_command_testing(SMART_THERMOSTAT_RADIATOR_INFO)
    device._get_basic_info = AsyncMock(return_value=basic_info)

    info = await device.get_basic_info()
    assert info["battery"] == result[0]
    assert info["firmware"] == result[1]
    assert info["hardware"] == result[2]
    assert info["last_mode"] == result[3]
    assert info["mode"] == result[4]
    assert info["temperature"] == result[5]
    assert info["manual_target_temp"] == result[6]
    assert info["comfort_target_temp"] == result[7]
    assert info["economic_target_temp"] == result[8]
    assert info["fast_heat_time"] == result[9]
    assert info["child_lock"] == result[10]
    assert info["target_temp"] == result[11]
    assert info["door_open"] == result[12]


def test_default_model_classvar():
    ble_device = generate_ble_device("aa:bb:cc:dd:ee:ff", "any")
    device = SwitchbotSmartThermostatRadiator(
        ble_device, "ff", "ffffffffffffffffffffffffffffffff"
    )
    assert device._model == SMART_THERMOSTAT_RADIATOR_INFO.modelName


@pytest.mark.asyncio
async def test_thermostat_idle_action() -> None:
    """Test TRV action transitions exactly at the 0.5°C hysteresis boundary."""
    # Case 1: Room temperature is exactly at target + 0.5 -> Should be IDLE
    device_at_boundary = create_device_for_command_testing(
        SMART_THERMOSTAT_RADIATOR_INFO,
        {"target_temperature": 20.0, "temperature": 20.5},
    )
    assert device_at_boundary.hvac_action == ClimateAction.IDLE

    # Case 2: Room is warm but within the 0.5 chattering band -> Should still be HEATING
    device_in_band = create_device_for_command_testing(
        SMART_THERMOSTAT_RADIATOR_INFO,
        {"target_temperature": 20.0, "temperature": 20.4},
    )
    assert device_in_band.hvac_action == ClimateAction.HEATING


def test_get_mode_name_unknown_value() -> None:
    """Out-of-range mode bits must not raise (reserved value / foreign device)."""
    assert STRMode.get_mode_name(0) == "schedule"
    assert STRMode.get_mode_name(5) == "boost"
    assert STRMode.get_mode_name(6) == "unknown"
    assert STRMode.get_mode_name(10) == "unknown"
    assert STRMode.get_mode_name(15) == "unknown"


def test_parse_advertisement_with_unknown_mode_bits() -> None:
    """A non-SwitchBot advertisement colliding on the model bytes must not crash."""
    # Real capture: Govee H6099 reusing mfr id 2409; mfr_data[11]=0xA5 -> last_mode 10
    service_data = b"\x00 B\x00\x116@"
    mfr_data = b"\xb0\x1eA\x96o\xbc\x00\xffk\x06\xcf\xa5\xc2"
    result = process_smart_thermostat_radiator(service_data, mfr_data)
    assert result["last_mode"] == "unknown"
    assert result["mode"] == "boost"  # mfr_data[11]=0xA5 -> 0xA5 & 0x07 = 5
