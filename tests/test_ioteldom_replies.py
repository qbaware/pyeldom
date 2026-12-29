"""Tests for parsing plain and encrypted `iot.myeldom.com` replies."""

import asyncio
import base64
import json
import unittest
from unittest.mock import AsyncMock, Mock

import aiohttp
from Crypto.Cipher import AES

from ioteldom import crypto
from ioteldom.convector_heater import CommandRejectedError, ConvectorHeaterClient
from ioteldom.crc import crc32
from ioteldom.flat_boiler import FlatBoilerClient, UnexpectedReplyError
from ioteldom.models import Device

DEVICE = Device(uuid="uuid", model="model", fmodel="fmodel", name="name", pairTok="tok")

FLAT_BOILER_STATUS = {
    "ID": "tok",
    "CID": "1",
    "Res": "GetStatus",
    "Status": "0",
    "Tin": "74",
    "Tout": "73",
    "Heater": "0",
    "BoilerMode": "2",
    "Smart": "4",
    "EcoMode": "1",
    "EcoTout": "9",
    "EcoTin": "75",
    "ExtraSaveRate": "2",
    "Powerfull_Tset": "75",
    "RemainTime": "2",
    "ReadyTime": "0",
}
CONVECTOR_STATUS = {
    "ID": "tok",
    "Res": "GetStatus",
    "T": "135",
    "TSet": "130",
    "Status": "0",
    "Operation": "16",
    "TotPower1": "73480",
    "TotPower2": "36161",
}
STATE_CHANGE = {"Res": "On", "Code": "0", "Type": "OK", "Reason": "SUCCESS"}


def encrypt_like_server(fields):
    """Encrypt fields the way the server does, i.e., padded with zeros."""
    data = json.dumps(fields).encode("utf-8")
    data += b"\x00" * (-len(data) % AES.block_size)
    cipher = AES.new(crypto._key, AES.MODE_CBC, crypto._init_vector)
    return base64.b64encode(cipher.encrypt(data)).decode("utf-8")


def envelope(fields):
    """Wrap fields in the server's encrypted envelope."""
    return {"CID": "1", "Msg": encrypt_like_server(fields), "Responce": "GetStatus"}


def make_client(client_class, *replies):
    """Create a client whose session answers with the given replies, repeating the last."""
    remaining = list(replies)

    async def post(*args, **kwargs):
        reply = remaining.pop(0) if len(remaining) > 1 else remaining[0]
        return Mock(text=AsyncMock(return_value=json.dumps(reply)))

    session = Mock(post=AsyncMock(side_effect=post))
    return client_class(session, Mock(provide=AsyncMock(return_value="token")))


class DecryptTests(unittest.TestCase):
    def test_zero_and_pkcs7_padding_for_every_length(self):
        for length in range(AES.block_size):
            fields = {"Tin": "74", "x": "a" * length}
            with self.subTest(length=length):
                self.assertEqual(crypto.decrypt(encrypt_like_server(fields)), fields)
                self.assertEqual(crypto.decrypt(crypto.encrypt(fields)), fields)

    def test_invalid_message_raises(self):
        for message in ["not base64!", "", base64.b64encode(b"a" * 16).decode(), None]:
            with self.subTest(message=message), self.assertRaises(ValueError):
                crypto.decrypt(message)


class ClientReplyTests(unittest.IsolatedAsyncioTestCase):
    async def test_flat_boiler_status(self):
        for reply in (FLAT_BOILER_STATUS, envelope(FLAT_BOILER_STATUS)):
            with self.subTest(encrypted="Msg" in reply):
                client = make_client(FlatBoilerClient, reply)
                details = await client.get_flat_boiler_status(DEVICE)
                self.assertEqual((details.Tin, details.Tout), ("74", "73"))
                self.assertEqual(details.BoilerMode, "2")

    async def test_convector_heater_status(self):
        for reply in (CONVECTOR_STATUS, envelope(CONVECTOR_STATUS)):
            with self.subTest(encrypted="Msg" in reply):
                client = make_client(ConvectorHeaterClient, reply)
                details = await client.get_convector_heater_status(DEVICE)
                self.assertEqual((details.T, details.TSet), ("135", "130"))
                self.assertEqual(details.Operation, "16")
                self.assertEqual(details.TotPower1, "73480")
                self.assertEqual(details.TotPower2, "36161")

    async def test_convector_heater_commands(self):
        for reply in (STATE_CHANGE, envelope(STATE_CHANGE)):
            with self.subTest(encrypted="Msg" in reply):
                client = make_client(ConvectorHeaterClient, reply)
                state = await client.set_convector_heater_state(DEVICE, 16)
                temperature = await client.set_convector_heater_temperature(DEVICE, 22)
                self.assertEqual((state.Code, temperature.Code), ("0", "0"))

    async def test_plain_requests_are_unchanged(self):
        client = make_client(ConvectorHeaterClient, CONVECTOR_STATUS, STATE_CHANGE)
        await client.get_convector_heater_status(DEVICE)
        await client.set_convector_heater_state(DEVICE, 16)
        for call, request in zip(client.session.post.await_args_list, ("GetStatus", "On")):
            payload = {"ID": "tok", "Req": request, "CID": "1"}
            self.assertEqual(
                call.kwargs["json"], {**payload, "CRC": crc32(payload)}
            )
            self.assertEqual(call.kwargs["headers"]["ionic-idd"], "uuid")
            self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer token")

    async def test_convector_heater_state_requests(self):
        for state, request in ((16, "On"), (0, "Off")):
            with self.subTest(state=state):
                client = make_client(ConvectorHeaterClient, STATE_CHANGE)
                await client.set_convector_heater_state(DEVICE, state)
                client.session.post.assert_awaited_once()
                payload = client.session.post.await_args.kwargs["json"]
                self.assertEqual(payload["Req"], request)

    async def test_http_errors_are_raised(self):
        # The integration relies on the status, e.g., 406 means that a heater is offline.
        for name, args in (
            ("get_convector_heater_status", ()),
            ("set_convector_heater_state", (16,)),
            ("set_convector_heater_temperature", (20.5,)),
        ):
            with self.subTest(method=name):
                error = aiohttp.ClientResponseError(Mock(), (), status=406)
                response = Mock(raise_for_status=Mock(side_effect=error))
                session = Mock(post=AsyncMock(return_value=response))
                provider = Mock(provide=AsyncMock(return_value="token"))
                client = ConvectorHeaterClient(session, provider)
                with self.assertRaises(aiohttp.ClientResponseError) as raised:
                    await getattr(client, name)(DEVICE, *args)
                self.assertEqual(raised.exception.status, 406)
                # If reading the settings fails, they must not be overwritten.
                session.post.assert_awaited_once()


class SetTemperatureTests(unittest.IsolatedAsyncioTestCase):
    async def set_temperature(self, temperature, status=CONVECTOR_STATUS):
        """Set a temperature and return the `SetParams` payload that was sent."""
        client = make_client(ConvectorHeaterClient, status, STATE_CHANGE)
        await client.set_convector_heater_temperature(DEVICE, temperature)
        requests = [c.kwargs["json"] for c in client.session.post.await_args_list]
        self.assertEqual([r["Req"] for r in requests], ["GetStatus", "SetParams"])
        return requests[1]

    async def test_payload(self):
        # The CRC covers the serialized payload, so the order of the fields matters too.
        payload = await self.set_temperature(22)
        expected = {
            "ID": "tok",
            "Req": "SetParams",
            "TSet": "22",
            "AutoTimeSet": "1",
            "Rate1": "06:00",
            "Rate2": "22:00",
            "SystemSettings": "1, 2, 2, 0",
            "Lock": "0",
            "CID": "1",
        }
        expected["CRC"] = crc32(expected)
        self.assertEqual(list(payload.items()), list(expected.items()))

    async def test_half_degrees(self):
        for temperature, sent in ((20.5, "20.5"), (20.0, "20"), (20, "20")):
            with self.subTest(temperature=temperature):
                payload = await self.set_temperature(temperature)
                self.assertEqual(payload["TSet"], sent)

    async def test_reported_settings_are_kept(self):
        for status in (
            {**CONVECTOR_STATUS, "Lock": "1", "Rate1": "07:00"},
            envelope({**CONVECTOR_STATUS, "Lock": "1", "Rate1": "07:00"}),
        ):
            with self.subTest(encrypted="Msg" in status):
                payload = await self.set_temperature(20.5, status)
                self.assertEqual((payload["Lock"], payload["Rate1"]), ("1", "07:00"))
                self.assertEqual(payload["Rate2"], "22:00")

    async def test_invalid_temperature_sends_nothing(self):
        client = make_client(ConvectorHeaterClient, STATE_CHANGE)
        with self.assertRaises(ValueError):
            await client.set_convector_heater_temperature(DEVICE, 20.3)
        client.session.post.assert_not_awaited()

    async def test_refusal_raises(self):
        refusal = {"Res": "SetParams", "Code": "5", "Type": "ERR", "Reason": "BAD"}
        client = make_client(ConvectorHeaterClient, CONVECTOR_STATUS, refusal)
        with self.assertRaisesRegex(CommandRejectedError, r"20\.5: BAD \(code 5\)"):
            await client.set_convector_heater_temperature(DEVICE, 20.5)


class FlatBoilerRequestTests(unittest.IsolatedAsyncioTestCase):
    async def test_state_requests(self):
        for state, request in (
            (0, "Off"), (2, "Powerfull"), (4, "Smart"), (6, "Eco"), (8, "ExtraSave")
        ):
            with self.subTest(state=state):
                reply = envelope({**STATE_CHANGE, "Res": request})
                client = make_client(FlatBoilerClient, reply)
                await client.set_flat_boiler_state(DEVICE, state)
                client.session.post.assert_awaited_once()
                message = client.session.post.await_args.kwargs["json"]["Msg"]
                payload = {"ID": "tok", "Req": request, "CID": "1"}
                self.assertEqual(
                    crypto.decrypt(message), {**payload, "CRC": crc32(payload)}
                )

    async def test_refusal_raises(self):
        refusal = {"Res": "Eco", "Code": "5", "Type": "ERR", "Reason": "BAD"}
        client = make_client(FlatBoilerClient, envelope(refusal))
        with self.assertRaisesRegex(CommandRejectedError, r"Eco: BAD \(code 5\)"):
            await client.set_flat_boiler_state(DEVICE, 6)

    async def test_reply_to_another_request_raises(self):
        client = make_client(FlatBoilerClient, envelope(FLAT_BOILER_STATUS))
        with self.assertRaises(UnexpectedReplyError):
            await client.set_flat_boiler_state(DEVICE, 6)
        client = make_client(FlatBoilerClient, envelope({**STATE_CHANGE, "Res": "Eco"}))
        with self.assertRaises(UnexpectedReplyError):
            await client.get_flat_boiler_status(DEVICE)

    async def test_history(self):
        history = {
            "Date": "1798416000",
            "TotalPower": "4236",
            "Tin": ";".join(["53"] * 24),
            "Tout": ";".join(["51"] * 24),
            "Pin": ";".join(["0"] * 24),
            "Pout": ";".join(["0"] * 24),
        }
        client = make_client(FlatBoilerClient, envelope({"Res": "GetGraph", **history}))
        self.assertEqual(vars(await client.get_flat_boiler_history(DEVICE)), history)

    async def test_requests_to_a_boiler_do_not_overlap(self):
        active = most_active = 0

        async def post(*args, **kwargs):
            nonlocal active, most_active
            active += 1
            most_active = max(most_active, active)
            await asyncio.sleep(0)
            active -= 1
            return Mock(text=AsyncMock(return_value=json.dumps(FLAT_BOILER_STATUS)))

        provider = Mock(provide=AsyncMock(return_value="token"))
        client = FlatBoilerClient(Mock(post=post), provider)
        await asyncio.gather(*[client.get_flat_boiler_status(DEVICE) for _ in range(3)])
        self.assertEqual(most_active, 1)


if __name__ == "__main__":
    unittest.main()
