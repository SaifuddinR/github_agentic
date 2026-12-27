"""Mean time to acknowledge and to resolve, per service."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from incidentdesk.models import Incident


def _mean(values: list[timedelta]) -> float | None:
    return round(sum(v.total_seconds() for v in values) / len(values) / 60, 1) if values else None


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise TypeError("incident timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def mttr_by_service(incidents: list[Incident], since: datetime) -> dict[str, dict]:
    since = since.astimezone(timezone.utc)
    ack, res = defaultdict(list), defaultdict(list)
    for incident in incidents:
        opened = _utc(incident.opened_at)
        if opened < since:
            continue
        slug = incident.service.slug
        if incident.acknowledged_at:
            ack[slug].append(_utc(incident.acknowledged_at) - opened)
        if incident.resolved_at:
            res[slug].append(_utc(incident.resolved_at) - opened - timedelta(seconds=incident.waiting_seconds))
    slugs = sorted(set(ack) | set(res))
    return {s: {"mtta_minutes": _mean(ack[s]), "mttr_minutes": _mean(res[s])} for s in slugs}
