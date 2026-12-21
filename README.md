# aiopulsegrow

[![HTTP: wirehawk](https://badgen.net/badge/HTTP/wirehawk/099e98?icon=https://wirehawk.net/_static/wirehawk.svg)](https://wirehawk.net/)

Async Python client for the Pulsegrow API - designed for Home Assistant integrations.

## Features

- Fully async using [`wirehawk`](https://wirehawk.net/)
- Type-safe with full type hints
- Comprehensive API coverage for all Pulsegrow endpoints
- Uses wirehawk's shared default client, or one you pass in (nothing to close)
- Extensive test coverage
- Automatic rate limit handling
- ISO 8601 datetime support

## Installation

```bash
pip install aiopulsegrow
```

## Quick Start

```python
import asyncio
from aiopulsegrow import PulsegrowClient

async def main():
    # Uses wirehawk's shared default client; nothing to close
    client = PulsegrowClient(api_key="your-api-key")

    # Get all devices
    devices = await client.get_all_devices()
    print(f"Found {len(devices.devices)} devices")

    # Get recent data for a device
    data = await client.get_device_recent_data(device_id=123)
    print(f"Temperature: {data.temperature_c}°C")

asyncio.run(main())
```

## Using your own wirehawk client

Without a `session`, `PulsegrowClient` uses wirehawk's process-wide default
client. Its cookie jar and proxy settings (taken from `HTTPS_PROXY` and
friends) are shared with every other user of it. Pass your own
`wirehawk.AsyncClient` to isolate them, for example when several Pulsegrow
accounts are used in one process:

```python
from aiopulsegrow import PulsegrowClient
from wirehawk import AsyncClient

# Create the HTTP client once and reuse it
session = AsyncClient()
client = PulsegrowClient(api_key="your-api-key", session=session)

devices = await client.get_all_devices()

# PulsegrowClient holds no resources of its own: whoever created the
# wirehawk client closes it
await session.close()
```

## Enumerations

The library provides helpful enumerations for working with device types, sensor types, events, and thresholds:

```python
from aiopulsegrow import DeviceType, SensorType, TimelineEventType

# Check device type
if device.device_type == DeviceType.PULSE_PRO:
    print("This is a PulsePro device with advanced light sensors")

# Check sensor type
if sensor.sensor_type == SensorType.PH10:
    print("This is a pH sensor")

# Check event type
if event.timeline_event_type == TimelineEventType.SENSOR_CALIBRATED:
    print("Sensor was calibrated")
```

Available enums:
- `DeviceType` - Device types (PULSE_ONE, PULSE_PRO, PULSE_HUB, SENSOR, CONTROL, PULSE_ZERO)
- `SensorType` - Sensor models (PH10, EC1, PAR1, VWC1, VWC2, VWC3, etc.)
- `TimelineEventType` - Event types (NOTE, NOTIFICATION, FEEDING, SENSOR_CALIBRATED, etc.)
- `ThresholdType` - Device threshold types (LIGHT, TEMPERATURE, HUMIDITY, VPD, etc.)
- `SensorThresholdType` - Sensor threshold types (PH, EC1_EC, PAR1_PPFD, etc.)
- `HubThresholdType` - Hub threshold types (POWER, CONNECTIVITY)
- `ParSensorSubtype` - PAR sensor models (SQ522, SQ618)
- `UserGrowRole` - User roles (OWNER, ADMIN, EDITOR, VIEWER)

All enums are sourced from the official Pulsegrow API specification.

## API Methods

### Devices

- `get_all_devices()` - Get all devices, sensors and hubs with latest data
- `get_device_ids()` - List all device IDs
- `get_device_details()` - Get detailed device information
- `get_device_recent_data(device_id)` - Get last data point for a device
- `get_device_data_range(device_id, start, end=None)` - Get data within timeframe
- `get_devices_range(start, end=None)` - Get all device data (max 7 days)

### Sensors

- `get_sensor_ids()` - List all sensor IDs
- `get_sensor_recent_data(sensor_id)` - Get last data point for a sensor
- `force_sensor_read(sensor_id)` - Trigger immediate sensor reading
- `get_sensor_data_range(sensor_id, start, end=None)` - Get sensor data in range, as one
  value series per parameter plus their timestamps (`SensorDataRange`)
- `get_sensor_details(sensor_id)` - Get sensor configuration

### Hubs

- `get_hub_ids()` - List all hub IDs
- `get_hub_details(hub_id)` - Get hub details

### Light Readings (Pro)

- `get_light_readings(device_id, page=None)` - Get light spectrum readings
- `trigger_light_reading(device_id)` - Trigger Pro light measurement

### Timeline & Thresholds

- `get_timeline(event_types=None, start_date=None, end_date=None, count=None, page=None)` - Get grow events
- `get_triggered_thresholds()` - Get threshold violations, split into `ongoing` and
  `resolved` (`TriggeredThresholds`)

### Users

- `get_users()` - Get user usage information
- `get_invitations()` - Get pending invitations

## Authentication

All requests require an API key. Get yours from your Pulsegrow account settings.

```python
client = PulsegrowClient(api_key="your-api-key-here", session=session)
```

## Rate Limits

- Hobbyist: 4,800 datapoints/day
- Enthusiast: 24,000 datapoints/day
- Professional: 120,000 datapoints/day

## Error Handling

```python
from aiopulsegrow import PulsegrowError

try:
    data = await client.get_device_recent_data(device_id=123)
except PulsegrowError as err:
    print(f"API error: {err}")
```

## Development

```bash
# Clone the repository
git clone https://github.com/yourusername/aiopulsegrow.git
cd aiopulsegrow

# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=aiopulsegrow --cov-report=html

# Format code
ruff format aiopulsegrow tests

# Lint and fix issues
ruff check --fix aiopulsegrow tests

# Type checking
mypy aiopulsegrow
```

### Generating Mock Data from Real API

You can fetch real data from your Pulsegrow account to generate realistic test fixtures:

```bash
python scripts/fetch_mock_data.py YOUR_API_KEY
```

This will create `tests/fixtures/mock_data.py` with real API responses that you can use in tests. See [scripts/README.md](scripts/README.md) for more details.

## License

Apache License 2.0 - see [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
