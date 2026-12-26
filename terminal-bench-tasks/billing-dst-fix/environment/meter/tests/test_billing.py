from meter import daily_totals


def test_single_event_utc():
    events = [{"id": "e1", "ts": "2026-12-01T10:00:00Z", "amount": "2.50"}]
    assert daily_totals(events, "UTC") == {"2026-12-01": "2.50"}


def test_kolkata_rolls_into_next_day():
    events = [{"id": "e1", "ts": "2026-12-01T20:00:00Z", "amount": "1.00"}]
    assert daily_totals(events, "Asia/Kolkata") == {"2026-12-02": "1.00"}


def test_empty():
    assert daily_totals([], "UTC") == {}
