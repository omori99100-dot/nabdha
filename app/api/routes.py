from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.models.subscription import Subscription
from app.models.analysis import AnalysisResult
from app.models.alert import AlertSent

router = APIRouter()


class SubscribeRequest(BaseModel):
    phone: str
    name: str
    city: str = ""
    interests: list[str] = []
    plan: str = "silver"


class UserResponse(BaseModel):
    id: int
    phone: str
    name: str
    city: str
    interests: list[str]


class StatsResponse(BaseModel):
    total_users: int
    active_subscriptions: int
    total_opportunities: int
    total_alerts_sent: int


@router.post("/subscribe")
async def subscribe(req: SubscribeRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.phone == req.phone))
    user = existing.scalar_one_or_none()

    if not user:
        user = User(phone=req.phone, name=req.name, city=req.city, interests=req.interests)
        db.add(user)
        await db.commit()
        await db.refresh(user)

    sub = Subscription(
        user_id=user.id,
        plan=req.plan,
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        active=True,
    )
    db.add(sub)
    await db.commit()

    return {"status": "ok", "user_id": user.id, "plan": req.plan}


@router.get("/user/{phone}", response_model=UserResponse)
async def get_user(phone: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/stats", response_model=StatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    users = await db.execute(select(func.count(User.id)))
    subs = await db.execute(
        select(func.count(Subscription.id)).where(Subscription.active == True)
    )
    opps = await db.execute(
        select(func.count(AnalysisResult.id)).where(
            AnalysisResult.extracted_json["is_opportunity"].as_boolean() == True
        )
    )
    alerts = await db.execute(select(func.count(AlertSent.id)))

    return StatsResponse(
        total_users=users.scalar() or 0,
        active_subscriptions=subs.scalar() or 0,
        total_opportunities=opps.scalar() or 0,
        total_alerts_sent=alerts.scalar() or 0,
    )


@router.get("/alerts/recent")
async def recent_alerts(limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AlertSent.id, AlertSent.alert_text, AlertSent.sent_at, AlertSent.channel)
        .order_by(AlertSent.sent_at.desc())
        .limit(limit)
    )
    return [{"id": r.id, "text": r.alert_text, "sent_at": r.sent_at, "channel": r.channel} for r in result.all()]
