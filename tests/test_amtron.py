from unittest.mock import patch

from conftest import MockResponse

import amtron


def _make_transaction(uid, start, stop, wh, costs):
    return {
        'Uid': uid,
        'Start': start,
        'Stop': stop,
        'ChgNrg': wh,
        'ChgCosts': costs,
    }


def test_get_device_data_success():
    with patch('amtron.requests.get') as mock_get:
        mock_get.return_value = MockResponse({'DevName': 'AMTRON-TEST'})
        assert amtron.get_device_data() == 'AMTRON-TEST'


def test_get_device_data_http_error_returns_empty():
    with patch('amtron.requests.get') as mock_get:
        mock_get.return_value = MockResponse({}, status_code=403)
        assert amtron.get_device_data() == ''


def test_get_device_data_exception_returns_empty():
    with patch('amtron.requests.get') as mock_get:
        mock_get.side_effect = Exception('connection refused')
        assert amtron.get_device_data() == ''


def test_fetch_all_transactions_paginates_until_empty():
    """Read must paginate: 10 + 10 + 5 records, then an empty page ends it."""
    page1 = [_make_transaction(f'uid{i}', 1000 + i, 2000 + i, 5000, 1500)
             for i in range(10)]
    page2 = [_make_transaction(f'uid{i}', 1000 + i, 2000 + i, 5000, 1500)
             for i in range(10, 20)]
    page3 = [_make_transaction(f'uid{i}', 1000 + i, 2000 + i, 5000, 1500)
             for i in range(20, 25)]

    responses = [
        MockResponse({'RemEntries': 25}),          # Open
        MockResponse({'Transactions': page1}),     # Read 1
        MockResponse({'Transactions': page2}),     # Read 2
        MockResponse({'Transactions': page3}),     # Read 3
        MockResponse({'Transactions': []}),        # Read 4 -> empty, stop
        MockResponse({}),                          # Close
    ]

    with patch('amtron.requests.get') as mock_get:
        mock_get.side_effect = responses
        result = amtron._fetch_all_transactions(start=0, end=9999)

    assert len(result) == 25
    # Open + 4 Reads + Close = 6 requests
    assert mock_get.call_count == 6


def test_fetch_all_transactions_sends_correct_state_sequence():
    responses = [
        MockResponse({'RemEntries': 1}),
        MockResponse({'Transactions': [_make_transaction('a', 1, 2, 1, 1)]}),
        MockResponse({'Transactions': []}),
        MockResponse({}),
    ]
    with patch('amtron.requests.get') as mock_get:
        mock_get.side_effect = responses
        amtron._fetch_all_transactions(start=0, end=9999)

    states = [c.kwargs['params']['State'] for c in mock_get.call_args_list]
    assert states == ['Open', 'Read', 'Read', 'Close']


def test_fetch_all_transactions_always_closes_on_error():
    """Even when a Read fails, State=Close must still be sent."""
    responses = [
        MockResponse({'RemEntries': 5}),           # Open ok
        MockResponse({}, status_code=500),         # Read fails
        MockResponse({}),                          # Close (finally)
    ]
    with patch('amtron.requests.get') as mock_get:
        mock_get.side_effect = responses
        try:
            amtron._fetch_all_transactions(start=0, end=9999)
        except Exception:
            pass

    states = [c.kwargs['params']['State'] for c in mock_get.call_args_list]
    assert 'Close' in states
    assert states[-1] == 'Close'


def test_fetch_all_transactions_empty_when_no_records():
    responses = [
        MockResponse({'RemEntries': 0}),           # Open
        MockResponse({'Transactions': []}),        # Read -> empty
        MockResponse({}),                          # Close
    ]
    with patch('amtron.requests.get') as mock_get:
        mock_get.side_effect = responses
        result = amtron._fetch_all_transactions(start=0, end=9999)
    assert result == []


def test_get_charging_data_accumulates_and_writes_per_transaction():
    t1 = _make_transaction('rfid1', 1000, 4600, 10000, 2000)   # 3600s, 10.0 kWh
    t2 = _make_transaction('rfid2', 5000, 5800, 5000, 1000)    # 800s, 5.0 kWh
    responses = [
        MockResponse({'RemEntries': 2}),               # Open
        MockResponse({'Transactions': [t1, t2]}),      # Read
        MockResponse({'Transactions': []}),            # Read -> empty
        MockResponse({}),                              # Close
    ]
    with patch('amtron.requests.get') as mock_get, \
            patch('amtron.write_to_influx_charge_records') as mock_write:
        mock_get.side_effect = responses
        mock_write.return_value = True
        total_wh, total_costs = amtron.get_charging_data('DEV', 0, 9999)

    # Totals are summed across transactions
    assert total_wh == 15.0
    assert total_costs == 3.0
    # Each transaction written individually with its OWN values (not running sum)
    assert mock_write.call_count == 2
    first_call = mock_write.call_args_list[0].args
    assert first_call[5] == 10.0   # wh of transaction 1
    assert first_call[6] == 2.0    # costs of transaction 1
    second_call = mock_write.call_args_list[1].args
    assert second_call[5] == 5.0   # wh of transaction 2 (not 15.0)


def test_get_charging_data_skips_transaction_without_stop():
    open_tx = _make_transaction('rfid1', 1000, 0, 10000, 2000)  # Stop=0 -> skip
    responses = [
        MockResponse({'RemEntries': 1}),
        MockResponse({'Transactions': [open_tx]}),
        MockResponse({'Transactions': []}),
        MockResponse({}),
    ]
    with patch('amtron.requests.get') as mock_get, \
            patch('amtron.write_to_influx_charge_records') as mock_write:
        mock_get.side_effect = responses
        total_wh, _ = amtron.get_charging_data('DEV', 0, 9999)
    assert total_wh == 0.0
    mock_write.assert_not_called()


def test_get_charging_data_duration_in_seconds():
    tx = _make_transaction('rfid1', 1000, 4600, 10000, 2000)  # 3600 s
    responses = [
        MockResponse({'RemEntries': 1}),
        MockResponse({'Transactions': [tx]}),
        MockResponse({'Transactions': []}),
        MockResponse({}),
    ]
    with patch('amtron.requests.get') as mock_get, \
            patch('amtron.write_to_influx_charge_records') as mock_write:
        mock_get.side_effect = responses
        amtron.get_charging_data('DEV', 0, 9999)
    # duration is args index 4
    assert mock_write.call_args_list[0].args[4] == 3600
