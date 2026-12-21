"""Tests for PulsegrowClient."""

from datetime import UTC, datetime

import pytest
import wirehawk
from wirehawk.testing import MockRouter

from aiopulsegrow import (
    DeviceData,
    DeviceDataPoint,
    Hub,
    LightReadingsResponse,
    PulsegrowAuthError,
    PulsegrowClient,
    PulsegrowConnectionError,
    PulsegrowError,
    PulsegrowRateLimitError,
    SensorDataPoint,
    SensorDataRange,
    SensorDetails,
    TriggeredThresholds,
)
from tests.fixtures.mock_data import ALL_DEVICES, HUB_DETAILS, RECENT_DATA, SENSOR_DETAILS

API_KEY = "test-api-key-123"
BASE_URL = "https://api.pulsegrow.com"


@pytest.fixture
async def client():
    """Create a test client."""
    async with wirehawk.AsyncClient() as session:
        client = PulsegrowClient(api_key=API_KEY, session=session)
        yield client


class TestClientInitialization:
    """Test client initialization."""

    async def test_init_with_session(self):
        """Test initialization with external session."""
        async with wirehawk.AsyncClient() as session:
            client = PulsegrowClient(api_key=API_KEY, session=session)
            assert client.api_key == API_KEY
            assert client.session is session
            assert client.base_url == BASE_URL

    async def test_init_without_session(self):
        """Test that wirehawk's shared default client is used without a session."""
        client = PulsegrowClient(api_key=API_KEY)
        assert client.api_key == API_KEY
        assert client.session is wirehawk.AsyncClient.default()
        assert client.base_url == BASE_URL

    async def test_custom_base_url(self):
        """Test initialization with custom base URL."""
        custom_url = "https://custom.api.com"
        client = PulsegrowClient(api_key=API_KEY, base_url=custom_url)
        assert client.base_url == custom_url

    async def test_base_url_trailing_slash(self):
        """Test that trailing slash is removed from base URL."""
        client = PulsegrowClient(api_key=API_KEY, base_url="https://api.test.com/")
        assert client.base_url == "https://api.test.com"

    async def test_requests_without_session(self, wirehawk_mock: MockRouter):
        """Test that requests work through the shared default client."""
        wirehawk_mock.get(f"{BASE_URL}/devices/ids", json=[1, 2])

        client = PulsegrowClient(api_key=API_KEY)
        assert await client.get_device_ids() == [1, 2]


class TestErrorHandling:
    """Test error handling."""

    async def test_auth_error_401(self, client, wirehawk_mock: MockRouter):
        """Test authentication error handling."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            status=401,
            json={"error": "Unauthorized"},
        )

        with pytest.raises(PulsegrowAuthError, match="Authentication failed"):
            await client.get_device_ids()

    async def test_rate_limit_error_429(self, client, wirehawk_mock: MockRouter):
        """Test rate limit error handling."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            status=429,
            json={"error": "Rate limit exceeded"},
        )

        with pytest.raises(PulsegrowRateLimitError, match="Rate limit exceeded"):
            await client.get_device_ids()

    async def test_bad_request_400(self, client, wirehawk_mock: MockRouter):
        """Test bad request error handling."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            status=400,
            text="Invalid parameters",
        )

        with pytest.raises(PulsegrowError, match="Bad request"):
            await client.get_device_ids()

    async def test_server_error_500(self, client, wirehawk_mock: MockRouter):
        """Test server error handling."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            status=500,
            text="Internal server error",
        )

        with pytest.raises(PulsegrowError, match="API error 500"):
            await client.get_device_ids()

    async def test_connection_error(self, client, wirehawk_mock: MockRouter):
        """Test connection error handling."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            exc=wirehawk.ConnectError("Connection failed"),
        )

        with pytest.raises(PulsegrowConnectionError, match="Connection error"):
            await client.get_device_ids()

    async def test_timeout_error(self, client, wirehawk_mock: MockRouter):
        """Test request timeout handling."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            exc=wirehawk.ReadTimeout("timed out"),
        )

        with pytest.raises(PulsegrowConnectionError, match="Request timeout"):
            await client.get_device_ids()

    async def test_too_many_redirects(self, client, wirehawk_mock: MockRouter):
        """Test that a redirect loop is reported as a connection error."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            status=302,
            headers={"Location": f"{BASE_URL}/devices/ids"},
        )

        with pytest.raises(PulsegrowConnectionError, match="Connection error"):
            await client.get_device_ids()

    async def test_other_wirehawk_error(self, client, wirehawk_mock: MockRouter):
        """Test that remaining wirehawk errors become PulsegrowError."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            exc=wirehawk.PayloadTooLargeError("too large"),
        )

        with pytest.raises(PulsegrowError, match="Request failed"):
            await client.get_device_ids()

    async def test_invalid_base_url(self):
        """Test that a request wirehawk refuses to build becomes PulsegrowError."""
        client = PulsegrowClient(api_key=API_KEY, base_url="not a url")

        with pytest.raises(PulsegrowError, match="Request failed"):
            await client.get_device_ids()

    async def test_timeout_is_sent(self, wirehawk_mock: MockRouter):
        """Test that the configured total timeout is applied to requests."""
        route = wirehawk_mock.get(f"{BASE_URL}/devices/ids", json=[])

        client = PulsegrowClient(api_key=API_KEY, timeout=3.5)
        await client.get_device_ids()

        assert route.calls[0].request.timeout == wirehawk.Timeout(total=3.5)

    async def test_invalid_json(self, client, wirehawk_mock: MockRouter):
        """Test invalid JSON response handling."""
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            text="<html>not json</html>",
        )

        with pytest.raises(PulsegrowError, match="Invalid JSON response"):
            await client.get_device_ids()


class TestDeviceEndpoints:
    """Test device endpoints."""

    async def test_get_all_devices(self, client, wirehawk_mock: MockRouter):
        """Test getting all devices using real mock data."""
        wirehawk_mock.get(
            f"{BASE_URL}/all-devices",
            json=ALL_DEVICES,
        )

        result = await client.get_all_devices()
        assert isinstance(result, DeviceData)
        assert len(result.devices) == 1
        assert result.devices[0].id == 20447
        assert result.devices[0].name == "PulsePro"
        assert len(result.sensors) == 2
        assert [hub.id for hub in result.hubs] == [402]

    async def test_get_device_ids(self, client, wirehawk_mock: MockRouter):
        """Test getting device IDs."""
        expected_ids = [1, 2, 3, 4, 5]
        wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            json=expected_ids,
        )

        result = await client.get_device_ids()
        assert result == expected_ids

    async def test_get_device_details(self, client, wirehawk_mock: MockRouter):
        """Test getting device details using real mock data structure."""
        # DeviceDetailsDto has different required fields than DeviceViewDto
        api_response = [ALL_DEVICES["deviceViewDtos"][0]]
        wirehawk_mock.get(
            f"{BASE_URL}/devices/details",
            json=api_response,
        )

        result = await client.get_device_details()
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0].id == 20447
        assert result[0].name == "PulsePro"

    async def test_get_device_recent_data(self, client, wirehawk_mock: MockRouter):
        """Test getting recent device data using real mock data."""
        device_id = 20447
        wirehawk_mock.get(
            f"{BASE_URL}/devices/{device_id}/recent-data",
            json=RECENT_DATA,
        )

        result = await client.get_device_recent_data(device_id)
        assert isinstance(result, DeviceDataPoint)
        assert result.device_id == 20447
        assert result.temperature_f is not None
        assert result.humidity_rh is not None

    async def test_get_device_data_range(self, client, wirehawk_mock: MockRouter):
        """Test getting device data range."""
        device_id = 20447
        start = datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC)
        end = datetime(2024, 1, 2, 0, 0, 0, tzinfo=UTC)
        # Use RECENT_DATA as a template for range response
        api_response = [RECENT_DATA]

        wirehawk_mock.get(
            f"{BASE_URL}/devices/{device_id}/data-range",
            match_params={"start": start.isoformat(), "end": end.isoformat()},
            json=api_response,
        )

        result = await client.get_device_data_range(device_id, start, end)
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], DeviceDataPoint)
        assert result[0].device_id == 20447

    async def test_get_device_data_range_no_end(self, client, wirehawk_mock: MockRouter):
        """Test getting device data range without end date."""
        device_id = 20447
        start = datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC)
        api_response = [RECENT_DATA]

        wirehawk_mock.get(
            f"{BASE_URL}/devices/{device_id}/data-range",
            match_params={"start": start.isoformat()},
            json=api_response,
        )

        result = await client.get_device_data_range(device_id, start)
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], DeviceDataPoint)

    async def test_get_devices_range(self, client, wirehawk_mock: MockRouter):
        """Test getting all devices data range."""
        start = datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC)
        end = datetime(2024, 1, 2, 0, 0, 0, tzinfo=UTC)
        api_response = [RECENT_DATA]

        wirehawk_mock.get(
            f"{BASE_URL}/devices/range",
            match_params={"start": start.isoformat(), "end": end.isoformat()},
            json=api_response,
        )

        result = await client.get_devices_range(start, end)
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], DeviceDataPoint)
        assert result[0].device_id == 20447


class TestSensorEndpoints:
    """Test sensor endpoints."""

    async def test_get_sensor_ids(self, client, wirehawk_mock: MockRouter):
        """Test getting sensor IDs."""
        expected_ids = [10, 20, 30]
        wirehawk_mock.get(
            f"{BASE_URL}/sensors/ids",
            json=expected_ids,
        )

        result = await client.get_sensor_ids()
        assert result == expected_ids

    async def test_get_sensor_recent_data(self, client, wirehawk_mock: MockRouter):
        """Test getting recent sensor data."""
        sensor_id = 1638
        api_response = {
            "dataPointDto": {
                "dataPointValues": [{"ParamName": "pH", "ParamValue": "6.2", "MeasuringUnit": ""}],
                "sensorId": 1638,
                "createdAt": "2024-01-01T00:00:00Z",
            }
        }
        wirehawk_mock.get(
            f"{BASE_URL}/sensors/{sensor_id}/recent-data",
            json=api_response,
        )

        result = await client.get_sensor_recent_data(sensor_id)
        assert isinstance(result, SensorDataPoint)
        assert result.sensor_id == 1638
        assert len(result.data_point_values) == 1
        assert result.data_point_values[0].param_name == "pH"
        assert result.data_point_values[0].param_value == "6.2"

    async def test_force_sensor_read(self, client, wirehawk_mock: MockRouter):
        """Test forcing sensor read."""
        sensor_id = 1696
        api_response = {
            "dataPointValues": [
                {"ParamName": "EC", "ParamValue": "0.85", "MeasuringUnit": "mS/cm"},
                {"ParamName": "Temperature", "ParamValue": "22.5", "MeasuringUnit": "°C"},
            ],
            "sensorId": 1696,
            "createdAt": "2024-01-01T00:00:00Z",
        }
        wirehawk_mock.get(
            f"{BASE_URL}/sensors/{sensor_id}/force-read",
            json=api_response,
        )

        result = await client.force_sensor_read(sensor_id)
        assert isinstance(result, SensorDataPoint)
        assert result.sensor_id == 1696
        assert len(result.data_point_values) == 2

    async def test_get_sensor_data_range(self, client, wirehawk_mock: MockRouter):
        """Test getting sensor data range."""
        sensor_id = 1638
        start = datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC)
        # Shape of the real API response (UniversalDataPointArrayDto)
        api_response = {
            "dataPointValues": [
                {"MeasuringUnit": "mS/cm", "ParamName": "EC", "ParamValues": "1.2, 1.25, n/a"},
                {
                    "MeasuringUnit": "°C",
                    "ParamName": "Temperature",
                    "ParamValues": "21.5, 21.6, 21.7",
                },
            ],
            "dataPointValuesCreatedAt": [
                "2024-01-01T00:00:00",
                "2024-01-01T00:02:00",
                "2024-01-01T00:04:00",
            ],
        }

        wirehawk_mock.get(
            f"{BASE_URL}/sensors/{sensor_id}/data-range",
            match_params={"start": start.isoformat()},
            json=api_response,
        )

        result = await client.get_sensor_data_range(sensor_id, start)
        assert isinstance(result, SensorDataRange)
        assert result.timestamps == [
            datetime(2024, 1, 1, 0, 0),
            datetime(2024, 1, 1, 0, 2),
            datetime(2024, 1, 1, 0, 4),
        ]
        ec, temp = result.params
        assert (ec.param_name, ec.measuring_unit) == ("EC", "mS/cm")
        assert ec.values == [1.2, 1.25, None]
        assert temp.values == [21.5, 21.6, 21.7]

    async def test_get_sensor_data_range_empty(self, client, wirehawk_mock: MockRouter):
        """Test a sensor data range without readings."""
        wirehawk_mock.get(
            f"{BASE_URL}/sensors/1638/data-range",
            json={"dataPointValues": [], "dataPointValuesCreatedAt": []},
        )

        result = await client.get_sensor_data_range(1638, datetime(2024, 1, 1, tzinfo=UTC))
        assert result == SensorDataRange(params=[], timestamps=[])

    async def test_get_sensor_details(self, client, wirehawk_mock: MockRouter):
        """Test getting sensor details using real mock data."""
        sensor_id = 1638
        wirehawk_mock.get(
            f"{BASE_URL}/sensors/{sensor_id}/details",
            json=[SENSOR_DETAILS],
        )

        result = await client.get_sensor_details(sensor_id)
        assert isinstance(result, list)
        assert len(result) == 1
        assert isinstance(result[0], SensorDetails)
        assert result[0].id == 1638


class TestHubEndpoints:
    """Test hub endpoints."""

    async def test_get_hub_ids(self, client, wirehawk_mock: MockRouter):
        """Test getting hub IDs."""
        expected_ids = [100, 200]
        wirehawk_mock.get(
            f"{BASE_URL}/hubs/ids",
            json=expected_ids,
        )

        result = await client.get_hub_ids()
        assert result == expected_ids

    async def test_get_hub_details(self, client, wirehawk_mock: MockRouter):
        """Test getting hub details using real mock data."""
        hub_id = 402
        wirehawk_mock.get(
            f"{BASE_URL}/hubs/{hub_id}",
            json=HUB_DETAILS,
        )

        result = await client.get_hub_details(hub_id)
        assert isinstance(result, Hub)
        assert result.id == 402
        assert result.name == "PulseHub"


class TestLightReadingEndpoints:
    """Test light reading endpoints."""

    async def test_get_light_readings(self, client, wirehawk_mock: MockRouter):
        """Test getting light readings."""
        device_id = 123
        api_response = {"lightReadings": [], "currentPage": 0, "totalPages": 0}
        wirehawk_mock.get(
            f"{BASE_URL}/api/light-readings/{device_id}",
            json=api_response,
        )

        result = await client.get_light_readings(device_id)
        assert isinstance(result, LightReadingsResponse)

    async def test_get_light_readings_with_page(self, client, wirehawk_mock: MockRouter):
        """Test getting light readings with page parameter."""
        device_id = 123
        page = 2
        api_response = {"lightReadings": [], "currentPage": 2, "totalPages": 5}
        wirehawk_mock.get(
            f"{BASE_URL}/api/light-readings/{device_id}?page={page}",
            json=api_response,
        )

        result = await client.get_light_readings(device_id, page=page)
        assert isinstance(result, LightReadingsResponse)
        assert result.current_page == 2

    async def test_trigger_light_reading(self, client, wirehawk_mock: MockRouter):
        """Test triggering light reading."""
        device_id = 123
        expected_result = {"success": True}
        wirehawk_mock.get(
            f"{BASE_URL}/api/devices/{device_id}/trigger-light-reading",
            json=expected_result,
        )

        result = await client.trigger_light_reading(device_id)
        assert result is not None


class TestTimelineAndThresholdEndpoints:
    """Test timeline and threshold endpoints."""

    async def test_get_timeline_default(self, client, wirehawk_mock: MockRouter):
        """Test getting timeline with default parameters."""
        api_response = []
        wirehawk_mock.get(
            f"{BASE_URL}/api/timeline",
            json=api_response,
        )

        result = await client.get_timeline()
        assert isinstance(result, list)

    async def test_get_timeline_with_params(self, client, wirehawk_mock: MockRouter):
        """Test getting timeline with parameters."""
        start_date = datetime(2024, 1, 1, 0, 0, 0, tzinfo=UTC)
        api_response = [
            {
                "timelineEventType": 1,
                "display": True,
                "id": 1,
                "title": "Test event",
            }
        ]

        wirehawk_mock.get(
            f"{BASE_URL}/api/timeline",
            match_params={
                "startDate": start_date.isoformat(),
                "count": "10",
                "page": "0",
                "eventTypes": ["watering", "feeding"],
            },
            json=api_response,
        )

        result = await client.get_timeline(
            event_types=["watering", "feeding"],
            start_date=start_date,
            count=10,
            page=0,
        )
        assert len(result) == 1

    async def test_get_triggered_thresholds(self, client, wirehawk_mock: MockRouter):
        """Test getting triggered thresholds."""
        # Shape of the real API response (SortedTriggeredThresholdsDto)
        api_response = {
            "ongoing": [
                {
                    "id": 7,
                    "createdAt": "2024-01-01T00:00:00Z",
                    "resolvedAt": None,
                    "resolved": False,
                    "thresholdType": 1,
                    "deviceId": 123,
                    "lowOrHigh": True,
                }
            ],
            "resolved": [],
            "growId": 17513,
        }
        wirehawk_mock.get(
            f"{BASE_URL}/api/triggered-thresholds",
            json=api_response,
        )

        result = await client.get_triggered_thresholds()
        assert isinstance(result, TriggeredThresholds)
        assert result.grow_id == 17513
        assert result.resolved == []
        assert len(result.ongoing) == 1
        assert result.ongoing[0].id == 7
        assert result.ongoing[0].device_id == 123


class TestUserEndpoints:
    """Test user endpoints."""

    async def test_get_users(self, client, wirehawk_mock: MockRouter):
        """Test getting users."""
        api_response = [{"userId": 1}]
        wirehawk_mock.get(
            f"{BASE_URL}/users",
            json=api_response,
        )

        result = await client.get_users()
        assert len(result) == 1

    async def test_get_invitations(self, client, wirehawk_mock: MockRouter):
        """Test getting invitations."""
        # Fields per the OpenAPI spec (ViewInvitationDto)
        api_response = [
            {
                "id": 1,
                "growId": 17513,
                "sendingUserId": 5,
                "sendingUserEmail": "owner@example.com",
                "statusId": 0,
                "invitedUserId": None,
                "invitedUserEmail": "test@example.com",
                "role": 2,
                "dateSent": "2024-01-01T00:00:00Z",
                "dateAccepted": None,
                "dateDeclined": None,
                "dateCancelled": None,
            }
        ]
        wirehawk_mock.get(
            f"{BASE_URL}/invitations",
            json=api_response,
        )

        result = await client.get_invitations()
        assert len(result) == 1
        invitation = result[0]
        assert invitation.invited_user_email == "test@example.com"
        assert invitation.sending_user_email == "owner@example.com"
        assert invitation.grow_id == 17513
        assert invitation.role == 2
        assert invitation.date_sent == datetime(2024, 1, 1, tzinfo=UTC)
        assert invitation.date_accepted is None


class TestRequestHeaders:
    """Test that correct headers are sent."""

    async def test_api_key_header(self, client, wirehawk_mock: MockRouter):
        """Test that API key is sent in header."""
        route = wirehawk_mock.get(
            f"{BASE_URL}/devices/ids",
            match_headers={"x-api-key": API_KEY},
            json=[1, 2, 3],
        )

        result = await client.get_device_ids()

        # Verify the result
        assert result == [1, 2, 3]

        # Verify exactly one request was made
        assert route.call_count == 1
