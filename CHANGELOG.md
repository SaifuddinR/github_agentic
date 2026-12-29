# Changelog

What changed for the people who use IncidentDesk: on-call engineers, support and the reporting team.

## Unreleased

- Mobile teams have a reference for incident and alert subscription API requests and responses.
- Mobile clients can create and list alert subscriptions by engineer.
- Existing databases can add the subscriptions table without seeding or resetting data.
- Mobile incident details now include an oldest-first event timeline.
- The mobile API lists unresolved incidents in newest-first pages of 20.
- Failed CI runs without an associated pull request no longer start an explanation job that cannot post a comment.
- Time zone conversions now follow the host's IANA timezone data.
- Customer-facing incidents now receive one priority level higher at any hour.
- Critical customer-facing incidents during maintenance now receive priority P2.
- A new implementer agent follows approved issue plans when making changes.
- `incidentdesk --version` prints the installed IncidentDesk version.

## 1.4.0

- The daily report counts incidents by the local calendar day.
- Monitoring alerts that repeat within ten minutes are marked as duplicates.
- Support emails use the customer's own time zone (`Reported-TZ`).

## 1.3.0

- Every service gets a weekly maintenance window, Sunday 02:00-04:00 service time.
- An incident opened during maintenance gets one priority level lower.
- The status page shows only customer-facing P1 and P2 incidents.

## 1.2.0

- The handoff note lists the open incidents of the rotation.
- The morning digest arrives at 08:00 in the recipient's own time zone.
- A P1 that nobody acknowledges escalates to the team lead after ten minutes.

## 1.1.0

- CSV export of incidents for the reporting team.
- `GET /incidents/{key}/timeline` with a `since` filter.

## 1.0.0

- First release: incidents, priorities, SLA tracking and postmortems.
