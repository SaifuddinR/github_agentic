"""Mobile incident list endpoint."""

import re
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BeforeValidator, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from incidentdesk.db import get_session
from incidentdesk.models import Incident
from incidentdesk.schemas import MobileIncidentDetail, MobileIncidentItem, MobileIncidentPage, TimelineEventOut

router = APIRouter(prefix="/mobile/v1/incidents", tags=["mobile incidents"])
_PAGE_SIZE = 20
_MAX_OFFSET = 2**63 - 1
_PAGE_PATTERN = re.compile(r"[0-9]+")


def _parse_page(value: object) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and _PAGE_PATTERN.fullmatch(value):
        return int(value)
    raise ValueError("page must be an integer")


PageNumber = Annotated[
    int, BeforeValidator(_parse_page), Field(ge=1, strict=True, json_schema_extra={"minimum": 1})
]


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _to_item(incident: Incident) -> MobileIncidentItem:
    return MobileIncidentItem(
        key=incident.key,
        title=incident.title,
        service=incident.service.slug,
        priority=incident.priority,
        status=incident.status,
        opened_at=_utc(incident.opened_at),
    )


@router.get("", response_model=MobileIncidentPage)
def list_mobile_incidents(
    page: PageNumber = 1,
    session: Session = Depends(get_session),
) -> MobileIncidentPage:
    offset = (page - 1) * _PAGE_SIZE
    if offset > _MAX_OFFSET:
        return MobileIncidentPage(items=[], next_page=None)

    query = (
        select(Incident)
        .options(joinedload(Incident.service))
        .where(Incident.status != "resolved")
        .order_by(Incident.opened_at.desc(), Incident.id.desc())
        .limit(_PAGE_SIZE + 1)
        .offset(offset)
    )
    incidents = list(session.scalars(query))
    has_next_page = len(incidents) > _PAGE_SIZE
    return MobileIncidentPage(
        items=[_to_item(incident) for incident in incidents[:_PAGE_SIZE]],
        next_page=page + 1 if has_next_page else None,
    )


@router.get("/{key}", response_model=MobileIncidentDetail)
def get_mobile_incident(key: str, session: Session = Depends(get_session)):
    incident = session.scalar(
        select(Incident)
        .options(joinedload(Incident.service), selectinload(Incident.events))
        .where(Incident.key == key)
    )
    if incident is None:
        return JSONResponse(status_code=404, content={"error": "not_found"})

    item = _to_item(incident)
    return MobileIncidentDetail(
        **item.model_dump(),
        timeline=[
            TimelineEventOut(at=_utc(event.at), kind=event.kind, note=event.note)
            for event in sorted(incident.events, key=lambda event: _utc(event.at))
        ],
    )
