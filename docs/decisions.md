# Decisions

## 24: Preserve pytz until timezone-data compatibility is resolved

The session-one migration is blocked because the installed system timezone data does not always agree with pytz's bundled data. For example, at 2026-09-25 12:00 UTC, pytz reports 13:00 in Africa/Casablanca while the system `zoneinfo` reports 12:00. Changing the data source or accepting changed behavior requires a decision before migrating.
