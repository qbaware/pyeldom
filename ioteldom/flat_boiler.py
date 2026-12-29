import asyncio

import aiohttp

from .constants import BASE_URL
from .convector_heater import CommandRejectedError
from .models import Device
from .crc import crc32
from .crypto import encrypt, parse_reply
from .token_provider import TokenProvider
from .models import FlatBoilerDailyHistory, FlatBoilerDetails


class UnexpectedReplyError(Exception):
    """
    Raised when a boiler's reply belongs to another request.

    If the request was a command, it may still have been carried out.
    """


class FlatBoilerClient:
    """
    Eldom flat boiler API client class.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
        token_provider: TokenProvider,
    ):
        """
        Initialize the Eldom flat boiler API client.

        :param session: A session object.
        """
        self.session = session
        self.token_provider = token_provider
        self._locks = {}

    async def _send_request(self, device: Device, request: str):
        """
        Send a request to a boiler and return the fields of its reply.

        :param device: The device.
        :param request: The name of the request. E.g., GetStatus.
        :return: The reply fields as a dictionary.
        :raises UnexpectedReplyError: If the reply belongs to another request.
        """

        url = f"{BASE_URL}/api/direct-req"
        payload = {
            "ID": device.pairTok,
            "Req": request,
            "CID": "1",
        }
        payload["CRC"] = crc32(payload)
        wrapped_payload = {"Msg": encrypt(payload)}

        # The server can mix up the replies of requests that overlap, so send one at a time.
        async with self._locks.setdefault(device.uuid, asyncio.Lock()):
            headers = {
                "ionic-idd": device.uuid,
                "Authorization": f"Bearer {await self.token_provider.provide()}",
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:144.0) Gecko/20100101 Firefox/144.0",
                "Content-Type": "application/json",
            }
            response = await self.session.post(url, json=wrapped_payload, headers=headers)
            response.raise_for_status()
            reply = parse_reply(await response.text())

        # Other clients, such as the mobile app, can still cause a mix-up.
        if reply.get("Res") != request:
            raise UnexpectedReplyError(
                f"Expected a reply to {request}, but got one to {reply.get('Res')}"
            )

        return reply

    async def get_flat_boiler_status(self, device: Device):
        """
        Get the status of a flat boiler device.

        :param device: The device.
        :return: The response from the server.
        """

        # Example curl request:
        #
        # curl \
        # -H "ionic-idd: <DEVICE_UUID>" \ # The 'ionic-idd' header is the device UUID, while the ID in the body is the device pair token, lol
        # -H "authorization: Bearer <TOKEN>" \
        # -H "user-agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:144.0) Gecko/20100101 Firefox/144.0" \
        # -H "content-type: application/json" \
        # --data-binary "{\"Msg\":\"cXEdGfPnzi2BKP93KDtaHELl3Rfcp1EdeGLGPm3lIkH/eEfL1cV3KsaYpYQVUmM1h1ox4EaqC0yBk4u4WvBaQA==\"}" \
        # --compressed "https://iot.myeldom.com/api/direct-req"

        response_json = await self._send_request(device, "GetStatus")

        supported_heater_fields = {
            field.name for field in FlatBoilerDetails.__dataclass_fields__.values()
        }
        filtered_heater_json = {
            k: v for k, v in response_json.items() if k in supported_heater_fields
        }

        return FlatBoilerDetails(**filtered_heater_json)

    async def get_flat_boiler_history(self, device: Device):
        """
        Get the energy use, temperatures and heating times of a flat boiler for one day.

        The API doesn't let you choose the day. Repeated calls cycle through the last 7
        days, today included, starting from any of them. Use `Date` to tell them apart.

        :param device: The device.
        :return: The history of one day.
        :raises UnexpectedReplyError: If the reply belongs to another request.
        """

        reply = await self._send_request(device, "GetGraph")

        return FlatBoilerDailyHistory(
            **{name: reply[name] for name in FlatBoilerDailyHistory.__dataclass_fields__}
        )

    async def set_flat_boiler_state(self, device, state):
        """
        Set the state of a flat boiler device.

        :param device: The device.
        :param state: The state to set (an int) - 0 for Off, 2 for Powerful, 4 for Smart, 6 for Eco, 8 for ExtraSave.
        :raises CommandRejectedError: If the boiler refuses the change.
        :raises UnexpectedReplyError: If the reply belongs to another request.
        """

        # Example curl request:
        #
        # curl \
        # -H "ionic-idd: <DEVICE_UUID>" \ # The 'ionic-idd' header is the device UUID, while the ID in the body is the device pair token, lol
        # -H "authorization: Bearer <TOKEN>" \
        # -H "user-agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:144.0) Gecko/20100101 Firefox/144.0" \
        # -H "content-type: application/json" \
        # --data-binary "{\"Msg\":\"cXEdGfPnzi2BKP93KDtaHELl3Rfcp1EdeGLGPm3lIkH/qVHRFecJV3wGPNbMxvsbKH8MtcU3Pe8JDw3ikdxL+/LX1k54uo0dnSnnnTA41yw=\"}" \
        # --compressed "https://iot.myeldom.com/api/direct-req"

        state_map = {
            0: "Off",
            2: "Powerfull",
            4: "Smart",
            6: "Eco",
            8: "ExtraSave",
        }

        if state not in state_map:
            raise ValueError(f"Invalid state: {state}. Supported states (are the keys): {state_map}")

        reply = await self._send_request(device, state_map[state])

        if str(reply.get("Code")) != "0":
            raise CommandRejectedError(
                f"The boiler refused to switch to {state_map[state]}: "
                f"{reply.get('Reason')} (code {reply.get('Code')})"
            )
