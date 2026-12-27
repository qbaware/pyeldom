import json
import aiohttp

from .constants import BASE_URL
from .models import ElectricBoilerDetails


class ElectricBoilerClient:
    """
    Eldom electric boiler API client, for boilers of device type 3, e.g., WV08039EW.

    Before using the client, you need to login with the login method.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
    ):
        """
        Initialize the Eldom electric boiler API client.

        Make sure to login with the login method before using the other methods of the client.

        :param session: A session object.
        """
        self.session = session

    async def get_electric_boiler_status(self, device_id):
        """
        Get the status of an electric boiler device.

        :param device_id: The device ID (integer).
        :return: The response from the server.
        """
        boiler_json = await self._get_electric_boiler_json(device_id)

        supported_boiler_fields = {
            field.name for field in ElectricBoilerDetails.__dataclass_fields__.values()
        }
        filtered_boiler_json = {
            k: v for k, v in boiler_json.items() if k in supported_boiler_fields
        }

        return ElectricBoilerDetails(**filtered_boiler_json)

    async def set_electric_boiler_state(self, device_id, state):
        """
        Set the state of an electric boiler device.

        :param device_id: The device ID (MAC-like string).
        :param state: The state to set (0 = On, 1 = Smart, 2 = Timers, 3 = Delayed start, 128 = Off) as an int.
        :return: The response from the server.
        """
        url = f"{BASE_URL}/api/eboiler/setState"
        payload = {"deviceId": device_id, "state": state}
        response = await self.session.post(url, json=payload)
        response.raise_for_status()

    async def set_electric_boiler_temperature(self, device_id, temperature):
        """
        Set the target temperature of an electric boiler device.

        :param device_id: The device ID (MAC-like string).
        :param temperature: The temperature to set, in whole degrees.
        :return: The response from the server.
        """
        url = f"{BASE_URL}/api/eboiler/setTemperature"
        payload = {"deviceId": device_id, "temperature": int(temperature)}
        response = await self.session.post(url, json=payload)
        response.raise_for_status()

    async def set_electric_boiler_powerful_mode_on(self, device_id):
        """
        Turn on the heater of an electric boiler device right away (Boost).

        :param device_id: The device ID (MAC-like string).
        :return: The response from the server.
        """
        url = f"{BASE_URL}/api/eboiler/setHeater"
        payload = {"deviceId": device_id, "heater": True}
        response = await self.session.post(url, json=payload)
        response.raise_for_status()

    async def set_electric_boiler_smart_control(self, device_id, smart_control):
        """
        Set the "Smart control" mode of an electric boiler device.

        The website saves all settings at once, so this fetches the current settings
        and sends them back with only the smart control mode changed.

        :param device_id: The device ID (integer).
        :param smart_control: The mode to set (0 = Eco, 1 = Normal, 2 = Power) as an int.
        :return: The response from the server.
        """
        boiler_json = await self._get_electric_boiler_json(device_id)

        alarms = [
            {
                "listeners": {},
                "validateTime": False,
                "daysEnabled": alarm["DaysEnabled"],
                "step": 1,
                "id": index,
                "enabled": alarm["Enabled"],
                "begin": _settings_time(alarm["Begin"]),
                "end": _settings_time(alarm["End"]),
                "temperature": alarm["Temperature"],
            }
            for index, alarm in enumerate(boiler_json.get("Alarms", []))
        ]

        payload = {
            "listeners": {},
            "INVALID_TEMPERATURE": -128,
            "formid": device_id,
            "alarms": alarms,
            "AutomaticDatetime": boiler_json.get("AutomaticDatetime"),
            "Compensation": boiler_json.get("Compensation"),
            "DelayedStart": _iso_millis(boiler_json.get("DelayedStart")),
            "deviceId": boiler_json.get("DeviceID"),
            "elSetTemp": boiler_json.get("ElSetTemp"),
            "HardwareVersion": boiler_json.get("HardwareVersion"),
            "rate1Start": _settings_time(boiler_json.get("Rate1Start")),
            "rate2Start": _settings_time(boiler_json.get("Rate2Start")),
            "smartControl": smart_control,
            "SoftwareVersion": boiler_json.get("SoftwareVersion"),
            "state": boiler_json.get("State"),
        }

        save_url = f"{BASE_URL}/api/eboiler/save"
        save_response = await self.session.post(save_url, json=payload)
        save_response.raise_for_status()

    async def _get_electric_boiler_json(self, device_id):
        url = f"{BASE_URL}/api/eboiler/{device_id}"
        response = await self.session.get(url)
        response.raise_for_status()
        response_json = json.loads(await response.text())
        return json.loads(response_json.get("objectJson"))


def _iso_millis(value):
    """Convert `2026-10-13T23:11:00Z` to `2026-10-13T23:11:00.000Z`, as the website sends it."""
    if not value:
        return value
    return value.rstrip("Z").split(".")[0] + ".000Z"


def _settings_time(value):
    """Convert a time of day to the timestamp that the website sends with the settings."""
    if not value:
        return value
    return "2016-02-01T" + _iso_millis(value).split("T")[1]
