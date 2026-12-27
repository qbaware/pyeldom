from dataclasses import dataclass
from typing import Optional
from enum import Enum


class Language(Enum):
    ENGLISH = 0


@dataclass
class User:
    id: int
    firstName: str
    lastName: str
    email: str
    IsAdmin: bool
    alertEmail: Optional[str]
    language: Language
    lastLoginDate: str
    lastActiveDate: str
    isActive: bool
    agreedWithTerms: bool
    ip: str


@dataclass
class Device:
    id: int
    realDeviceId: str
    deviceType: int
    name: Optional[str]
    isOwner: bool
    ownerId: int
    ownerName: str
    hwVersion: int
    swVersion: int
    usersWithAccess: int
    lastDataRefreshDate: str
    timeZoneId: Optional[str]
    timeZoneName: Optional[str]


@dataclass
class FlatBoilerDetails:
    ID: int
    DeviceID: str
    Type: int
    Protocol: int
    Manifactor: int
    HardwareVersion: int
    SoftwareVersion: int
    SaveLocked: bool
    LastRefreshDate: str
    EnergyDate: str
    SetTemp: int
    OnOffStat: int
    State: int
    PowerFlag: int
    FirstCylinderOn: bool
    SecondCylinderOn: bool
    STL_Temp: int
    FT_Temp: int
    WHHeat: int
    EnergyD: float
    EnergyN: float
    AllowSeasonCompensation: bool
    SmartControlState: int
    Volume: int
    AllowTwoHeaters: bool
    HorizontalBoiler: bool
    HeatingState: int
    SelfLearningCNT: int
    SavedEnergy: int
    Heater: bool
    LoweredPower: bool
    FrostProtection: bool
    HasBoost: bool


@dataclass
class SmartBoilerDetails:
    ID: int
    DeviceID: str
    Type: int
    Protocol: int
    Manifactor: int
    HardwareVersion: int
    SoftwareVersion: int
    SaveLocked: bool
    LastRefreshDate: str
    EnergyDate: str
    Heater: bool
    WH_TempL: int
    EnergyD: float
    EnergyN: float
    SmartBoilerControl: int
    Compensation: bool
    State: int
    SetTemp: int
    ErrorFlag: int
    BoostHeating: bool
    SavedEnergy: int


@dataclass
class NaturelaBoilerDetails:
    ID: int
    DeviceID: str
    Type: int
    Protocol: int
    Manifactor: int
    HardwareVersion: int
    SoftwareVersion: int
    SaveLocked: bool
    LastRefreshDate: str
    ElSetTemp: int
    HeaterOnTemp: int
    Rate1Start: str
    Rate2Start: str
    SolarDT1On: int
    SolarDT1Off: int
    DHWPriorityDT2On: int
    DHWPriorityDT2Off: int
    CHPriorityT4On: int
    CHPriorityT4Off: int
    BoilerPumpPriority: int
    ElHeater: bool
    ElHeaterKW: int
    SolarColector: bool
    BoilerHeatingInstalation: bool
    Anode: bool
    AntiLegionella: bool
    SolarAntiFrost: bool
    SolarAntiFrostTemperature: int
    AutoHolidayMode: bool
    UseBoilerPump: bool
    TankMinTemp: int
    SolarOverheating: int
    State: int
    Heater: bool
    PumpSolar: bool
    TTop: int
    TMiddle: int
    TBottom: int
    TBoiler: int
    TSolar: int
    Date: str
    ErrorFlag: int
    EnergyD: float
    EnergyN: float
    EnergyDate: str
    Anode_l: float
    PumpBoiler: bool
    Sensor: int
    ActiveHoliday: bool
    IsElHeaterForbidden: bool
    ActiveAntilegionela: bool
    TimerSFI: int
    TimerSTemp: int
    TimerSMTemp: int
    TimerStartDoW: int
    TimerNDate: str


@dataclass
class ConvectorHeaterDetails:
    ID: int
    DeviceID: str
    Type: int
    Protocol: int
    Manifactor: int
    HardwareVersion: int
    SoftwareVersion: int
    SaveLocked: bool
    LastRefreshDate: str
    EnergyD: float
    EnergyN: float
    State: int
    SetTemp: int
    AmbientTemp: int
    Power: int
    BoostHeating: bool
    OpenWindow: int
    PowerIDX: int
    PCBTemp: int
    ErrorFlag: int


@dataclass
class ElectricBoilerDetails:
    DeviceID: str
    Type: int
    HardwareVersion: int
    SoftwareVersion: int
    ElSetTemp: int
    TBottom: int
    TTop: int
    State: int
    Heater: bool
    EnergyD: float
    EnergyN: float
    PowerIDX: int = 0
    VolumeIdx: int = 0
    AdditionalState: int = 0
    SmartControl: int = 0
    ErrorFlag: int = 0
    LastRefreshDate: str = ""
    EnergyDate: str = "0001-01-01T00:00:00Z"
