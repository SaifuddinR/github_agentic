"""Mobile alert subscription endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from incidentdesk.db import get_session
from incidentdesk.models import Service, Subscription
from incidentdesk.schemas import SubscriptionIn, SubscriptionOut

router = APIRouter(prefix="/mobile/v1/subscriptions", tags=["mobile subscriptions"])


@router.post("", response_model=SubscriptionOut, status_code=201)
def create_subscription(body: SubscriptionIn, session: Session = Depends(get_session)):
    requested = set(body.services)
    existing = set(session.scalars(select(Service.slug).where(Service.slug.in_(requested))))
    if requested - existing:
        raise HTTPException(422, "Unknown service")

    subscription = Subscription(**body.model_dump())
    session.add(subscription)
    session.commit()
    session.refresh(subscription)
    return subscription


@router.get("", response_model=list[SubscriptionOut])
def list_subscriptions(engineer: str, session: Session = Depends(get_session)):
    return list(session.scalars(
        select(Subscription).where(Subscription.engineer == engineer).order_by(Subscription.id)
    ))
