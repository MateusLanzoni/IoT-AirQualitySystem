import unittest
from unittest.mock import patch

from components.adaptor.thingspeak import ThingSpeakProvider


class FakeResponse:
    status_code = 200

    def json(self):
        return {
            "feeds": [
                {"created_at": "2026-12-14T12:00:00Z", "field1": "room1", "field2": "21"},
                {"created_at": "2026-12-14T12:05:00Z", "field1": "room2", "field2": "24"},
                {"created_at": "2026-12-14T12:10:00Z", "field2": "28"},
            ]
        }


class FakeAsyncClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False

    async def get(self, *args, **kwargs):
        return FakeResponse()


class ThingSpeakRoomHistoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_history_only_returns_records_for_requested_room(self):
        provider = ThingSpeakProvider({
            "channels": [{
                "channel_id": "123",
                "read_api_key": "test-key",
                "fields": {
                    "field1": "airguard/{room_id}",
                    "field2": "airguard/{room_id}/telemetry/temperature/temp_1",
                },
            }]
        })

        with patch("components.adaptor.thingspeak.httpx.AsyncClient", return_value=FakeAsyncClient()):
            room1 = await provider.get_history("room1", "start", "end")
            room2 = await provider.get_history("room2", "start", "end")

        self.assertEqual([row["field2"] for row in room1], ["21"])
        self.assertEqual([row["field2"] for row in room2], ["24"])
