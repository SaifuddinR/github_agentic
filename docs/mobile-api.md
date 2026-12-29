# Mobile API

The mobile API is available under `/mobile/v1` and returns JSON.

## List incidents

`GET /mobile/v1/incidents`

The optional `page` query parameter is a positive integer, defaulting to `1`.
Each page contains up to 20 incidents. Resolved incidents are excluded, but
open, acknowledged, and waiting incidents can be included. Results are ordered by
`opened_at` descending, then incident ID descending for equal timestamps.

Each item contains the incident `key`, `title`, service slug (`service`),
`priority`, `status`, and UTC timestamp (`opened_at`). `next_page` is the next
page number when more results exist, or `null` on the last page. A successful
response has status `200`.

The example from #41 shows one item from the first page when there are more
results; the other 19 items on that page are omitted:

```json
{
  "items": [{
    "key": "INC-4821",
    "title": "Login fails for some customers",
    "service": "login-service",
    "priority": "P1",
    "status": "acknowledged",
    "opened_at": "2026-10-13T19:00:00Z"
  }],
  "next_page": 2
}
```

Proven by: `tests/api/test_mobile_incidents.py::test_list_returns_mobile_item_fields_and_utc_timestamp`
and `tests/api/test_mobile_incidents.py::test_page_size_and_next_page`.

An empty or out-of-range page returns `200` with:

```json
{"items": [], "next_page": null}
```

Proven by: `tests/api/test_mobile_incidents.py::test_very_large_page_returns_empty_page`.

An invalid `page`, including zero, a negative number, or a non-integer, returns
`422` with a framework validation error.

Proven by: `tests/api/test_mobile_incidents.py::test_invalid_page_returns_422`.

## Get an incident

`GET /mobile/v1/incidents/{key}`

Replace `key` with the incident key. The `200` response contains the same
incident fields as the list and a `timeline` array. Each event contains a UTC
timestamp `at`, a `kind`, and a `note`. Events are ordered oldest first; the
timeline is empty when there are no events.

The #42 response for `INC-4821` is:

```json
{
  "key": "INC-4821",
  "title": "Login fails for some customers",
  "service": "login-service",
  "priority": "P1",
  "status": "acknowledged",
  "opened_at": "2026-10-13T19:00:00Z",
  "timeline": [{
    "at": "2026-10-13T19:00:00Z",
    "kind": "opened",
    "note": ""
  }]
}
```

Proven by: `tests/api/test_mobile_incidents.py::test_detail_returns_mobile_incident_fields_and_timeline`.

An unknown key returns `404`:

```json
{"error": "not_found"}
```

Proven by: `tests/api/test_mobile_incidents.py::test_detail_returns_exact_not_found_response`.

## Create an alert subscription

`POST /mobile/v1/subscriptions`

Send a JSON body with all three fields:

| Field | Type | Description |
| --- | --- | --- |
| `engineer` | string | Engineer identifier. |
| `services` | array of strings | Service slugs; every slug must already exist. |
| `min_priority` | string | One of `P1`, `P2`, `P3`, or `P4`. |

An empty engineer string and an empty services array are accepted.

The #43 request is:

```json
{"engineer": "a.reyes", "services": ["login-service"], "min_priority": "P2"}
```

Proven by: `tests/api/test_subscriptions.py::test_list_returns_only_requested_engineers_subscriptions`.

A successful request returns `201` with the submitted fields and a generated
integer `id`. The ID below is illustrative:

```json
{"id": 1, "engineer": "a.reyes", "services": ["login-service"], "min_priority": "P2"}
```

Proven by: `tests/api/test_subscriptions.py::test_list_returns_only_requested_engineers_subscriptions`
and `tests/api/test_subscriptions.py::test_create_returns_documented_fields`.

If any service slug is unknown, the entire subscription is rejected with
`422`. The router returns:

```json
{"detail": "Unknown service"}
```

Proven by: `tests/api/test_subscriptions.py::test_unknown_service_rejects_entire_subscription`
(status and rejection); the response detail is set by the subscription router.

Missing fields, invalid field types, and an invalid priority also return `422`,
but use framework validation errors rather than the unknown-service response.

Proven by: `tests/api/test_subscriptions.py::test_create_requires_all_fields`
and `tests/api/test_subscriptions.py::test_create_rejects_invalid_priority`.

## List alert subscriptions

`GET /mobile/v1/subscriptions?engineer=a.reyes`

The `engineer` query parameter is required. A `200` response is an array of
subscription objects for that engineer, ordered by ID. For example, after
creating the #43 subscription, it can contain:

```json
[{"id": 1, "engineer": "a.reyes", "services": ["login-service"], "min_priority": "P2"}]
```

Proven by: `tests/api/test_subscriptions.py::test_list_returns_only_requested_engineers_subscriptions`.

The ID is generated; its value can differ. If there are no matching
subscriptions, the response is:

```json
[]
```

Proven by: `tests/api/test_subscriptions.py::test_list_with_no_subscriptions_returns_empty_array`.

Omitting `engineer` returns `422` with a framework validation error.

Proven by: `tests/api/test_subscriptions.py::test_list_requires_engineer`.
