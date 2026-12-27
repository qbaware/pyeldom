"""Tests for the `myeldom.com` electric boiler client."""

import json
import unittest
from unittest.mock import AsyncMock, Mock

import aiohttp

from eldom.client import Client
from eldom.electric_boiler import ElectricBoilerClient

BOILER = {
    "ID": 3483,
    "DeviceID": "AA-BB-CC-DD-EE-FF",
    "Type": 3,
    "HardwareVersion": 13,
    "SoftwareVersion": 36,
    "ElSetTemp": 65,
    "TBottom": 61,
    "TTop": 63,
    "State": 1,
    "Heater": False,
    "EnergyD": 12.5,
    "EnergyN": 40.25,
    "SmartControl": 1,
    "LastRefreshDate": "2026-12-27T10:00:00Z",
    "EnergyDate": "2026-10-13T00:00:00Z",
    "AutomaticDatetime": True,
    "Compensation": 0,
    "DelayedStart": "2026-10-13T23:11:00Z",
    "Rate1Start": "2016-02-01T07:00:00Z",
    "Rate2Start": "2016-02-01T23:00:00.5Z",
    "Alarms": [
        {
            "ID": 17,
            "DaysEnabled": 127,
            "Enabled": True,
            "Begin": "0001-01-01T04:00:00Z",
            "End": "0001-01-01T06:30:00Z",
            "Temperature": 75,
        }
    ],
    "SomeNewField": "ignored",
}


def make_client(boiler=BOILER):
    """Create a client whose session answers every GET with the given boiler."""
    reply = Mock(
        text=AsyncMock(return_value=json.dumps({"objectJson": json.dumps(boiler)})),
        raise_for_status=Mock(),
    )
    session = Mock(
        get=AsyncMock(return_value=reply),
        post=AsyncMock(return_value=Mock(raise_for_status=Mock())),
    )
    return ElectricBoilerClient(session)


class ElectricBoilerTests(unittest.IsolatedAsyncioTestCase):
    def test_main_client_exposes_it(self):
        self.assertIsInstance(Client(Mock()).electric_boiler, ElectricBoilerClient)

    async def test_status(self):
        client = make_client()
        details = await client.get_electric_boiler_status(3483)

        client.session.get.assert_awaited_once_with("https://myeldom.com/api/eboiler/3483")
        self.assertEqual(details.DeviceID, "AA-BB-CC-DD-EE-FF")
        self.assertEqual((details.TBottom, details.TTop, details.ElSetTemp), (61, 63, 65))
        self.assertEqual((details.State, details.SmartControl), (1, 1))
        self.assertEqual((details.EnergyD, details.EnergyN), (12.5, 40.25))

    async def test_status_without_optional_fields(self):
        required = (
            "DeviceID", "Type", "HardwareVersion", "SoftwareVersion", "ElSetTemp",
            "TBottom", "TTop", "State", "Heater", "EnergyD", "EnergyN",
        )
        client = make_client({key: BOILER[key] for key in required})
        details = await client.get_electric_boiler_status(3483)
        self.assertEqual(details.SmartControl, 0)

    async def test_commands(self):
        client = make_client()
        await client.set_electric_boiler_state("AA-BB-CC-DD-EE-FF", 128)
        await client.set_electric_boiler_temperature("AA-BB-CC-DD-EE-FF", 70.0)
        await client.set_electric_boiler_powerful_mode_on("AA-BB-CC-DD-EE-FF")

        calls = [(c.args[0], c.kwargs["json"]) for c in client.session.post.await_args_list]
        self.assertEqual(
            calls,
            [
                (
                    "https://myeldom.com/api/eboiler/setState",
                    {"deviceId": "AA-BB-CC-DD-EE-FF", "state": 128},
                ),
                (
                    "https://myeldom.com/api/eboiler/setTemperature",
                    {"deviceId": "AA-BB-CC-DD-EE-FF", "temperature": 70},
                ),
                (
                    "https://myeldom.com/api/eboiler/setHeater",
                    {"deviceId": "AA-BB-CC-DD-EE-FF", "heater": True},
                ),
            ],
        )

    async def test_smart_control_sends_the_current_settings(self):
        client = make_client()
        await client.set_electric_boiler_smart_control(3483, 0)

        client.session.post.assert_awaited_once()
        url, payload = (
            client.session.post.await_args.args[0],
            client.session.post.await_args.kwargs["json"],
        )
        self.assertEqual(url, "https://myeldom.com/api/eboiler/save")
        self.assertEqual(payload["formid"], 3483)
        self.assertEqual(payload["deviceId"], "AA-BB-CC-DD-EE-FF")
        self.assertEqual(payload["smartControl"], 0)
        self.assertEqual((payload["state"], payload["elSetTemp"]), (1, 65))
        self.assertEqual(payload["DelayedStart"], "2026-10-13T23:11:00.000Z")
        self.assertEqual(payload["rate1Start"], "2016-02-01T07:00:00.000Z")
        self.assertEqual(payload["rate2Start"], "2016-02-01T23:00:00.000Z")
        self.assertEqual(
            payload["alarms"],
            [
                {
                    "listeners": {},
                    "validateTime": False,
                    "daysEnabled": 127,
                    "step": 1,
                    "id": 0,
                    "enabled": True,
                    "begin": "2016-02-01T04:00:00.000Z",
                    "end": "2016-02-01T06:30:00.000Z",
                    "temperature": 75,
                }
            ],
        )

    async def test_http_errors_are_raised(self):
        client = make_client()
        error = aiohttp.ClientResponseError(Mock(), (), status=500)
        client.session.post.return_value.raise_for_status.side_effect = error
        with self.assertRaises(aiohttp.ClientResponseError):
            await client.set_electric_boiler_state("AA-BB-CC-DD-EE-FF", 0)


if __name__ == "__main__":
    unittest.main()
