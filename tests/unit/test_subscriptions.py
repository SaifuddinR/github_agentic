import pytest
from pydantic import ValidationError
from sqlalchemy import select

from incidentdesk.models import Subscription
from incidentdesk.schemas import SubscriptionIn, SubscriptionOut


@pytest.mark.parametrize("priority", ["P1", "P2", "P3", "P4"])
def test_subscription_accepts_each_priority(priority):
    subscription = SubscriptionIn(engineer="a.reyes", services=["login-service"], min_priority=priority)
    assert subscription.min_priority == priority


@pytest.mark.parametrize("field", ["engineer", "services", "min_priority"])
def test_subscription_requires_each_field(field):
    values = {"engineer": "a.reyes", "services": ["login-service"], "min_priority": "P2"}
    del values[field]
    with pytest.raises(ValidationError):
        SubscriptionIn(**values)


@pytest.mark.parametrize("priority", ["P0", "P5", "p1", "", None])
def test_subscription_rejects_invalid_priority(priority):
    with pytest.raises(ValidationError):
        SubscriptionIn(engineer="a.reyes", services=["login-service"], min_priority=priority)


@pytest.mark.parametrize("services", [[], ["login-service", "login-service"]])
def test_subscription_allows_empty_and_repeated_services(services):
    subscription = SubscriptionIn(engineer="", services=services, min_priority="P2")
    assert subscription.engineer == ""
    assert subscription.services == services


@pytest.mark.db
def test_subscription_database_round_trip(db):
    services = ["checkout-api", "login-service", "checkout-api"]
    subscription = Subscription(engineer="a.reyes", services=services, min_priority="P2")
    db.add(subscription)
    db.commit()
    subscription_id = subscription.id
    assert subscription_id is not None

    db.expunge_all()
    stored = db.scalar(select(Subscription).where(Subscription.id == subscription_id))
    assert SubscriptionOut.model_validate(stored).model_dump() == {
        "id": subscription_id,
        "engineer": "a.reyes",
        "services": services,
        "min_priority": "P2",
    }
