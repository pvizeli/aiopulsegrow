"""Async Python client for Pulsegrow API."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _version

from .client import PulsegrowClient
from .enums import (
    DeviceType,
    HubThresholdType,
    ParSensorSubtype,
    SensorThresholdType,
    SensorType,
    ThresholdType,
    TimelineEventType,
    UserGrowRole,
)
from .exceptions import (
    PulsegrowAuthError,
    PulsegrowConnectionError,
    PulsegrowError,
    PulsegrowRateLimitError,
)
from .models import (
    Device,
    DeviceData,
    DeviceDataPoint,
    Hub,
    HubDataPoint,
    HubView,
    Invitation,
    LightReading,
    LightReadingsResponse,
    ProLightReadingPreview,
    Sensor,
    SensorDataPoint,
    SensorDataPointValue,
    SensorDataRange,
    SensorDetails,
    SensorParamSeries,
    TimelineEvent,
    TriggeredThreshold,
    TriggeredThresholds,
    UserUsage,
)

try:
    __version__ = _version("aiopulsegrow")
except PackageNotFoundError:  # pragma: no cover - not installed
    __version__ = "0.0.0"

__all__ = [
    # Client
    "PulsegrowClient",
    # Enums
    "DeviceType",
    "HubThresholdType",
    "ParSensorSubtype",
    "SensorThresholdType",
    "SensorType",
    "ThresholdType",
    "TimelineEventType",
    "UserGrowRole",
    # Exceptions
    "PulsegrowError",
    "PulsegrowAuthError",
    "PulsegrowConnectionError",
    "PulsegrowRateLimitError",
    # Models
    "Device",
    "DeviceData",
    "DeviceDataPoint",
    "Hub",
    "HubDataPoint",
    "HubView",
    "Invitation",
    "LightReading",
    "LightReadingsResponse",
    "ProLightReadingPreview",
    "Sensor",
    "SensorDataPoint",
    "SensorDataPointValue",
    "SensorDataRange",
    "SensorDetails",
    "SensorParamSeries",
    "TimelineEvent",
    "TriggeredThreshold",
    "TriggeredThresholds",
    "UserUsage",
]
