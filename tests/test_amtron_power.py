from unittest.mock import patch

from conftest import MockResponse

import amtron_power


def test_get_charge_data_success_returns_float():
    with patch('amtron_power.requests.get') as mock_get:
        mock_get.return_value = MockResponse({'ActPwr': 11.5})
        result = amtron_power.get_charge_data()
        assert result == 11.5
        assert isinstance(result, float)


def test_get_charge_data_http_error_returns_zero_not_crash():
    with patch('amtron_power.requests.get') as mock_get:
        mock_get.return_value = MockResponse({}, status_code=403)
        assert amtron_power.get_charge_data() == 0.0


def test_get_charge_data_exception_returns_zero_not_crash():
    with patch('amtron_power.requests.get') as mock_get:
        mock_get.side_effect = Exception('timeout')
        assert amtron_power.get_charge_data() == 0.0


def test_get_charge_data_missing_actpwr_returns_zero():
    with patch('amtron_power.requests.get') as mock_get:
        mock_get.return_value = MockResponse({})
        assert amtron_power.get_charge_data() == 0.0
