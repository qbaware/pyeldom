from dataclasses import dataclass


@dataclass
class User:
    id: int
    """
    User ID.
    """
    login: str
    """
    Username.
    """
    email: str
    """
    Email.
    """


@dataclass
class Device:
    uuid: str
    """
    Device UUID. E.g., AD5B221071124F28
    """
    model: str
    """
    Device model. E.g., HTRCNV, BLR2T
    """
    fmodel: str
    """
    Another device model. This seems to be the actual device model. E.g., RH30NW, R0530
    """
    name: str
    """
    Device name. Seems to correlate with the FModel. E.g., RH30NW, R0530
    """
    pairTok: str
    """
    Pair token. Not really sure what a pair token is, but this is used in all API calls as the device ID. E.g., R7alOFhj9kDslr2X
    """


@dataclass
class ConvectorHeaterDetails:
    ID: str
    """
    Device pair token. This is the value that's used as device ID in the API calls. Yeah, the API is kind of odd.
    """
    T: str
    """
    Temperature reading. For 20 degrees, the value is 200.
    """
    TSet: str
    """
    Target temperature. For 19 degrees, use 190.
    """
    Status: str
    """
    Not sure what status is this.
    """
    Operation: str
    """
    Whether it's on or off. 16 - ON, 0 - OFF.
    """
    TotPower1: str
    """
    Raw day tariff energy counter. The unit isn't confirmed.
    """
    TotPower2: str
    """
    Raw night tariff energy counter. The unit isn't confirmed.
    """


@dataclass
class ConvectorHeaterStateChangeResponse:
    Res: str
    """
    Response status - "On", "Off", "SetParams", etc.
    """
    Code: str
    """
    Execution code - "0" for success.
    """
    Type: str
    """
    Type of response. E.g., "OK".
    """
    Reason: str
    """
    Reason for the response. E.g., "SUCCESS".
    """


@dataclass
class FlatBoilerDetails:
    ID: str
    """Device pair token. This is the value that's used as device ID in the API calls. Yeah, the API is kind of odd."""
    Tin: str
    """Temperature reading of the second chamber. For 20 degrees, the value is 20."""
    Tout: str
    """Temperature reading of the first chamber. For 20 degrees, the value is 20."""
    Smart: str
    """Not sure."""
    EcoTin: str
    """Second heater target temperature in Eco mode. For 55 degrees, the value is 55."""
    Heater: str
    """Not sure."""
    Status: str
    """Not sure what status is this."""
    EcoMode: str
    """Not sure what EcoMode is."""
    EcoTout: str
    """First heater target temperature in Eco mode. For 55 degrees, the value is 55."""
    ReadyTime: str
    """Not sure."""
    BoilerMode: str
    """The currently selected operation mode. It can be any of 0 - Off, 2 - Powerful, 4 - Smart, 6 - Eco, 8 - Extra Safe."""
    RemainTime: str
    """Not sure."""
    ExtraSaveRate: str
    """Not sure."""
    Powerfull_Tset: str
    """I guess the target temperature when in Powerful mode. For 65 degrees, the value is 65. This might be for both chambers."""


@dataclass
class FlatBoilerDailyHistory:
    """
    One day of a flat boiler's history. The hourly fields have 24 values separated by `;`.
    """
    Date: str
    """The day, as epoch seconds at 00:00."""
    TotalPower: str
    """Energy used that day, in Wh. It seems to be calculated from the heating time."""
    Tin: str
    """Hourly temperatures of the second chamber. 0 means that there's no reading."""
    Tout: str
    """Hourly temperatures of the first chamber. 0 means that there's no reading."""
    Pin: str
    """Seconds of heating in each hour for the second chamber."""
    Pout: str
    """Seconds of heating in each hour for the first chamber."""
