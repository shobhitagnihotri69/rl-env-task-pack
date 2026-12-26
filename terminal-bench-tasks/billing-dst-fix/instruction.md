Finance escalated three invoice complaints about our usage-billing code in `/app/meter`. `meter.daily_totals(events, tz_name)` groups metered usage events into the customer's local calendar days and returns invoice lines like `{"2026-12-01": "12.34"}`.

1. Customers in New York, Los Angeles, London, Berlin and Sydney say usage near midnight lands on the wrong day for part of the year. Days must follow the real local time of each event, including daylight saving changes. `tz_name` is an IANA zone name; support any zone Python's `zoneinfo` knows, not just the ones in the current table.
2. Some daily totals are a cent short. Each event's `amount` is a decimal string with up to 4 decimal places. Add amounts exactly, then round each day's total to cents with halves rounded up (`0.125` becomes `0.13`). Output stays a string with exactly 2 decimals.
3. Our webhook retries sometimes deliver the same event more than once. Events with the same `id` are the same event: count each `id` once, keeping the first one seen.

Keep the function's name, arguments and return format the same, keep the existing tests in `/app/meter/tests` passing, and use only the standard library in the package. Run the tests with `cd /app/meter && python -m pytest -q`.
