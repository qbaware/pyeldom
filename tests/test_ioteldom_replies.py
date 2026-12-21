"""Tests for parsing plain and encrypted `iot.myeldom.com` replies."""

import base64
import json
import unittest
from unittest.mock import AsyncMock, Mock

from Crypto.Cipher import AES

from ioteldom import crypto
from ioteldom.convector_heater import ConvectorHeaterClient
from ioteldom.flat_boiler import FlatBoilerClient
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


def make_client(client_class, reply):
    """Create a client whose session always answers with the given reply."""
    response = Mock(text=AsyncMock(return_value=json.dumps(reply)))
    session = Mock(post=AsyncMock(return_value=response))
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

    async def test_convector_heater_energy_counters(self):
        counters = {"TotPower1": "73480", "TotPower2": "36161"}
        for fields, expected in ((counters, ("73480", "36161")), ({}, (None, None))):
            with self.subTest(fields=fields):
                reply = {**CONVECTOR_STATUS, **fields}
                client = make_client(ConvectorHeaterClient, reply)
                details = await client.get_convector_heater_status(DEVICE)
                self.assertEqual((details.TotPower1, details.TotPower2), expected)

    async def test_convector_heater_commands(self):
        for reply in (STATE_CHANGE, envelope(STATE_CHANGE)):
            with self.subTest(encrypted="Msg" in reply):
                client = make_client(ConvectorHeaterClient, reply)
                state = await client.set_convector_heater_state(DEVICE, 16)
                temperature = await client.set_convector_heater_temperature(DEVICE, 22)
                self.assertEqual((state.Code, temperature.Code), ("0", "0"))


if __name__ == "__main__":
    unittest.main()
