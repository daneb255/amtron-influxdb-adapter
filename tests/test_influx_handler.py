from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import influx_handler


def _reset_client():
    influx_handler._client = None


def test_write_charge_data_uses_utc_timezone():
    _reset_client()
    mock_client = MagicMock()
    mock_write_api = MagicMock()
    mock_client.write_api.return_value = mock_write_api

    with patch.object(influx_handler, '_get_client', return_value=mock_client):
        influx_handler.write_to_influx_charge_data('DEV', 11.0)

    record = mock_write_api.write.call_args.kwargs['record'][0]
    ts = record['time']
    assert ts.tzinfo is not None, 'timestamp must be timezone-aware'
    assert ts.tzinfo == timezone.utc
    assert record['fields']['act_pwr'] == 11.0
    assert record['tags']['device_id'] == 'DEV'


def test_write_charge_data_returns_false_on_error():
    _reset_client()
    mock_client = MagicMock()
    mock_client.write_api.side_effect = Exception('influx down')

    with patch.object(influx_handler, '_get_client', return_value=mock_client):
        assert influx_handler.write_to_influx_charge_data('DEV', 1.0) is False


def test_write_charge_records_passes_through_fields():
    _reset_client()
    mock_client = MagicMock()
    mock_write_api = MagicMock()
    mock_client.write_api.return_value = mock_write_api
    start = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)

    with patch.object(influx_handler, '_get_client', return_value=mock_client):
        ok = influx_handler.write_to_influx_charge_records(
            'DEV', 'rfid123', start, 4600, 3600, 10.0, 2.0
        )

    assert ok is True
    record = mock_write_api.write.call_args.kwargs['record'][0]
    assert record['measurement'] == 'amtron_charge_records'
    assert record['tags'] == {'device_id': 'DEV', 'rfid_tag': 'rfid123'}
    assert record['time'] == start
    assert record['fields'] == {
        'end': 4600, 'duration': 3600, 'wh': 10.0, 'costs': 2.0
    }


def test_client_is_reused_across_calls():
    _reset_client()
    with patch('influx_handler.influxdb_client.InfluxDBClient') as mock_cls:
        mock_cls.return_value = MagicMock()
        influx_handler._get_client()
        influx_handler._get_client()
        # Only one client constructed despite two calls
        assert mock_cls.call_count == 1
