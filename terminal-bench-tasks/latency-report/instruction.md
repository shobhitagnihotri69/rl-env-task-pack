Our on-call engineer needs a repeatable incident report from the API gateway's access logs. Write a Python 3 script at `/app/report.py` that we can run against any log directory:

```
python3 /app/report.py <log_dir> <start> <end>
```

`<start>` and `<end>` are UTC timestamps like `2026-12-18T09:10:00Z`. The script must print one JSON object to stdout and exit 0.

The sample logs from the last incident are in `/app/logs/`. Your script will also be run on other log directories in the same format, so don't hard-code anything about this sample.

**Log files.** A log directory holds `access.log` plus rotated files `access.log.1`, `access.log.2.gz`, `access.log.3.gz` and so on. Files ending in `.gz` are gzip-compressed. Read all of them. Each line looks like this:

```
10.0.3.7 - - [18/Dec/2026:15:28:35 +0530] "GET /api/orders/72517?page=7 HTTP/1.1" 200 2202 rt=0.183
```

The timestamp carries its own UTC offset, and gateways in different regions write different offsets, so convert every timestamp to UTC. `rt` is the response time in seconds with exactly three decimals. Some lines are truncated or garbage because of crashed writers. Skip any line that does not fully match this format and count it.

**What to count.** Keep a request when its UTC time `t` satisfies `start <= t < end`. Ignore requests to `/healthz` (they are load-balancer probes). Group requests by endpoint key, which is the HTTP method, a space, and the path with these changes:
- drop the query string (everything from `?`)
- replace every path segment made only of digits with `{id}`
- replace every path segment that is a UUID (8-4-4-4-12 hex digits, any case) with `{uuid}`

For example, `GET /api/carts/0B2F...-.../items/42?x=1` becomes `GET /api/carts/{uuid}/items/{id}`.

**Output.** Print exactly these keys:

```json
{
  "total_requests": 1234,
  "skipped_lines": 7,
  "endpoints": {
    "GET /api/orders/{id}": {"count": 410, "p95_ms": 2210, "error_rate": 0.1317}
  }
}
```

- `total_requests`: kept requests across all endpoints (in the window, not `/healthz`).
- `skipped_lines`: malformed lines across all files, whatever their time. Blank lines are not counted.
- `count`: kept requests for that endpoint. Only list endpoints with at least one kept request.
- `p95_ms`: the 95th percentile of the endpoint's response times in whole milliseconds, by the nearest-rank method. Sort the times in milliseconds ascending and take the value at 1-based rank `ceil(0.95 * n)`.
- `error_rate`: the share of the endpoint's kept requests with status 500 or higher, rounded to 4 decimal places.

Use only the Python standard library.
