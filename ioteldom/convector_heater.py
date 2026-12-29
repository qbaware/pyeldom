import aiohttp

from .constants import BASE_URL
from .crc import crc32
from .crypto import parse_reply
from .models import ConvectorHeaterDetails, ConvectorHeaterStateChangeResponse, Device
from .token_provider import TokenProvider

TEMPERATURE_STEP = 0.5
"""
The step, in degrees, in which the target temperature can be set.
"""

# `SetParams` overwrites all of these settings along with the target temperature, so
# they have to be sent back unchanged. These values are used only for the settings that
# the heater doesn't report. Heaters are known to report `Lock`, but not the others.
DEFAULT_SETTINGS = {
    "AutoTimeSet": "1",
    "Rate1": "06:00",
    "Rate2": "22:00",
    "SystemSettings": "1, 2, 2, 0",
    "Lock": "0",
}


class CommandRejectedError(Exception):
    """Raised when a device answers a command with a non-zero code."""


class ConvectorHeaterClient:
    """
    Eldom Convector heater API client.

    Before using the client, you need to login with the login method.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
        token_provider: TokenProvider,
    ):
        """
        Initialize the Eldom convector heater API client.

        Make sure to login with the login method before using the other methods of the client.

        :param session: A session object.
        :param token_provider: A token provider object.
        """
        self.session = session
        self.token_provider = token_provider

    async def _send_request(self, device: Device, fields: dict):
        """
        Send a request to a device and return the fields of its reply.

        :param device: The device object.
        :param fields: The request fields, without the ones that are common to all requests.
        :return: The reply fields as a dictionary.
        """

        url = f"{BASE_URL}/api/direct-req"
        headers = {
            "ionic-idd": device.uuid,
            "Authorization": f"Bearer {await self.token_provider.provide()}",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:144.0) Gecko/20100101 Firefox/144.0",
            "Content-Type": "application/json",
        }

        payload = {"ID": device.pairTok, **fields, "CID": "1"}
        payload["CRC"] = crc32(payload)

        response = await self.session.post(url, json=payload, headers=headers)
        response.raise_for_status()

        return parse_reply(await response.text())

    async def get_convector_heater_status(self, device: Device):
        """
        Get the status of a convector heater device.

        :param device: The device object.
        :return: The response from the server.
        """

        # Example curl request:
        # curl -H "ionic-idd: <DEVICE_UUID>" -H "authorization: Bearer <TOKEN>" -H "user-agent: Mozilla/5.0 (Linux; Android 14; sdk_gphone64_arm64 Build/UE1A.230829.050; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/113.0.5672.136 Mobile Safari/537.36" -H "content-type: application/json" --data-binary "{\"ID\":\"R7alOFhj9kDslr2X\",\"Req\":\"GetStatus\",\"CID\":\"1\",\"CRC\":\"DD80A782\"}" --compressed "https://iot.myeldom.com/api/direct-req"

        # Notes: The 'ionic-idd' header is the device UUID, while the ID in the body is the device pair token, lol

        response_json = await self._send_request(device, {"Req": "GetStatus"})

        supported_heater_fields = {
            field.name for field in ConvectorHeaterDetails.__dataclass_fields__.values()
        }
        filtered_heater_json = {
            k: v for k, v in response_json.items() if k in supported_heater_fields
        }

        return ConvectorHeaterDetails(**filtered_heater_json)

    async def set_convector_heater_state(self, device: Device, state: int):
        """
        Set the state of a convector heater device.

        States can either be ON (16) or OFF (0).

        :param device: The device object.
        :param state: The state to set (e.g., 0 to turn off, 16 to turn on).
        :return: The response from the server.
        """

        # Example curl request:
        # curl -H -H "ionic-idd: <DEVICE_UUID>" -H "authorization: Bearer <TOKEN>" -H "user-agent: Mozilla/5.0 (Linux; Android 14; sdk_gphone64_arm64 Build/UE1A.230829.050; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/113.0.5672.136 Mobile Safari/537.36" -H "content-type: application/json" --data-binary "{\"ID\":\"R7alOFhj9kDslr2X\",\"Req\":\"On\",\"CID\":\"1\",\"CRC\":\"81D7BD02\"}" --compressed "https://iot.myeldom.com/api/direct-req"

        # Notes: The 'ionic-idd' header is the device UUID, while the ID in the body is the device pair token

        states_map = {0: "Off", 16: "On"}

        response_json = await self._send_request(device, {"Req": states_map[state]})

        supported_heater_fields = {
            field.name
            for field in ConvectorHeaterStateChangeResponse.__dataclass_fields__.values()
        }
        filtered_heater_json = {
            k: v for k, v in response_json.items() if k in supported_heater_fields
        }

        return ConvectorHeaterStateChangeResponse(**filtered_heater_json)

    async def set_convector_heater_temperature(self, device: Device, temperature: float):
        """
        Set the temperature of a convector heater device.

        The heater's current settings (e.g., its child lock) are read first and sent back
        along with the temperature, since the API would otherwise overwrite them.

        :param device: The device object.
        :param temperature: The temperature to set, in steps of 0.5 (e.g., 22 or 22.5).
        :return: The response from the server.
        :raises ValueError: If the temperature isn't a multiple of 0.5.
        :raises CommandRejectedError: If the heater refuses the change.
        """

        if temperature % TEMPERATURE_STEP != 0:
            raise ValueError(
                f"Invalid temperature: {temperature}. It must be a multiple of {TEMPERATURE_STEP}."
            )

        # Example curl request:
        # curl -H "ionic-idd: <DEVICE_UUID>" -H "authorization: Bearer <TOKEN>" -H "user-agent: Mozilla/5.0 (Linux; Android 14; sdk_gphone64_arm64 Build/UE1A.230829.050; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/113.0.5672.136 Mobile Safari/537.36" -H "content-type: application/json" --data-binary "{\"ID\":\"R7alOFhj9kDslr2X\",\"Req\":\"SetParams\",\"TSet\":\"22\",\"AutoTimeSet\":\"1\",\"Rate1\":\"06:00\",\"Rate2\":\"22:00\",\"SystemSettings\":\"1, 2, 2, 0\",\"Lock\":\"0\",\"CID\":\"1\",\"CRC\":\"1A61D4E8\"}" --compressed "https://iot.myeldom.com/api/direct-req"

        # Notes: The 'ionic-idd' header is the device UUID, while the ID in the body is the device pair token

        status = await self._send_request(device, {"Req": "GetStatus"})
        settings = {
            name: str(status.get(name, default))
            for name, default in DEFAULT_SETTINGS.items()
        }

        response_json = await self._send_request(
            device,
            {"Req": "SetParams", "TSet": f"{temperature:g}", **settings},
        )

        if str(response_json.get("Code")) != "0":
            raise CommandRejectedError(
                f"The heater refused to set the temperature to {temperature:g}: "
                f"{response_json.get('Reason')} (code {response_json.get('Code')})"
            )

        supported_heater_fields = {
            field.name
            for field in ConvectorHeaterStateChangeResponse.__dataclass_fields__.values()
        }
        filtered_heater_json = {
            k: v for k, v in response_json.items() if k in supported_heater_fields
        }

        return ConvectorHeaterStateChangeResponse(**filtered_heater_json)
