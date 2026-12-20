from unittest.mock import patch

import scheduler


def test_interval_constants():
    assert scheduler.POWER_INTERVAL_SECONDS == 300        # 5 minutes
    assert scheduler.RECORDS_INTERVAL_SECONDS == 6 * 3600  # 6 hours


def test_run_power_job_writes_to_influx():
    with patch('scheduler.get_charge_data', return_value=11.5), \
            patch('scheduler.write_to_influx_charge_data', return_value=True) as mock_write:
        scheduler.run_power_job('DEV')
    mock_write.assert_called_once_with('DEV', 11.5)


def test_run_power_job_does_not_raise_on_write_failure():
    with patch('scheduler.get_charge_data', return_value=0.0), \
            patch('scheduler.write_to_influx_charge_data', return_value=False):
        # should not raise even when the write fails
        scheduler.run_power_job('DEV')


def test_run_records_job_calls_get_charging_data_with_6h_window():
    with patch('scheduler.get_charging_data') as mock_records:
        scheduler.run_records_job('DEV')
    mock_records.assert_called_once()
    args = mock_records.call_args.args
    assert args[0] == 'DEV'
    start, end = args[1], args[2]
    # window is roughly 6 hours (allow small execution-time delta)
    assert 6 * 3600 - 5 <= (end - start) <= 6 * 3600 + 5


def test_run_records_job_propagates_window_to_get_charging_data():
    with patch('scheduler.get_charging_data') as mock_records:
        scheduler.run_records_job('DEV')
    # end timestamp should be "now" (within a few seconds)
    import time
    _, _, end = mock_records.call_args.args
    assert abs(end - int(time.time())) <= 5
