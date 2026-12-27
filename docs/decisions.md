# Decisions

## 24: Preserve pytz until timezone-data compatibility is resolved

The session-one migration is blocked because the installed system timezone data does not always agree with pytz's bundled data. For example, at 2026-09-25 12:00 UTC, pytz reports 13:00 in Africa/Casablanca while the system `zoneinfo` reports 12:00. Changing the data source or accepting changed behavior requires a decision before migrating.

## 24: Proceed with the standard-library timezone database

Supersedes the blocking decision above for this migration: session one proceeds using `zoneinfo` and the host's IANA timezone data, as requested. Timezone-rule updates can therefore change conversions independently of application code; pytz's bundled database will not be replicated. Wall-time tests retain the pre-migration expected choices for the selected Chicago, Dublin, and Lord Howe transitions.

## 24: Separate wall-clock schedules from elapsed-time arithmetic

Session two reconstructs recurring handoffs and digest times from local calendar values so they remain at the configured wall-clock hour. Elapsed durations, report boundaries, and ordering are calculated or compared in UTC because `ZoneInfo` datetimes sharing one zone can compare or subtract by wall time across a DST fold. The spring maintenance window retains its baseline two-hour elapsed duration by advancing its start instant in UTC.

## 24: Interpret naive database report timestamps as UTC

Daily report boundaries are UTC-aware, while SQLite can return `DateTime(timezone=True)` values without `tzinfo`. Treat naive incident timestamps as UTC during report filtering, consistent with the repository's UTC storage convention, instead of failing an aware/naive comparison.

## 24: Use UTC instants for response and resolution durations

Session three converts incident timestamps to UTC before calculating MTTA and MTTR. This preserves elapsed durations across repeated local hours, consistent with the earlier decision to separate wall-clock schedules from elapsed-time arithmetic. Naive incident timestamps remain rejected rather than being silently interpreted in the host timezone. The pytz dependency and doctor check are removed after the remaining imports are migrated.
