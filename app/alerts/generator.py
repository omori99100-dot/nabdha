from datetime import datetime
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analysis import AnalysisResult
from app.models.user import User
from app.models.subscription import Subscription
from app.models.alert import AlertSent
import structlog

logger = structlog.get_logger()

ALERT_TEMPLATES = {
    "currency": "🔄 فرصة {item}: {price} {currency} في {city}. {summary}",
    "gold": "✨ فرصة ذهب: {price} {currency} في {city}. {summary}",
    "real_estate": "🏠 فرصة عقارية: {price} {currency} في {city}. {summary}",
    "default": "⚡ فرصة: {item} بسعر {price} {currency} في {city}. {summary}",
}


class AlertGenerator:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def get_pending_opportunities(self, limit: int = 100) -> list[dict]:
        result = await self.db.execute(
            select(AnalysisResult.id, AnalysisResult.extracted_json)
            .where(
                and_(
                    AnalysisResult.extracted_json["is_opportunity"].as_boolean() == True,
                    AnalysisResult.id.notin_(
                        select(AlertSent.opportunity_id).where(AlertSent.opportunity_id.isnot(None))
                    ),
                )
            )
            .limit(limit)
        )
        rows = result.all()
        return [{"id": row.id, "data": row.extracted_json} for row in rows]

    async def match_users(self, opportunity: dict) -> list[dict]:
        data = opportunity["data"]
        item = data.get("item", "")
        city = data.get("city", "")

        query = select(User.id, User.phone, User.name).where(
            User.interests.any(item)
        )
        if city:
            query = query.where(User.city.ilike(f"%{city}%"))

        query = query.where(
            User.id.in_(
                select(Subscription.user_id).where(
                    and_(
                        Subscription.active == True,
                        Subscription.end_date >= datetime.now().date(),
                    )
                )
            )
        )

        result = await self.db.execute(query)
        return [{"id": r.id, "phone": r.phone, "name": r.name} for r in result.all()]

    def format_alert(self, data: dict) -> str:
        item = data.get("item", "")
        if "ذهب" in item:
            template = ALERT_TEMPLATES["gold"]
        elif "دولار" in item or "عمل" in item:
            template = ALERT_TEMPLATES["currency"]
        elif "عقار" in item or "شقة" in item or "أرض" in item:
            template = ALERT_TEMPLATES["real_estate"]
        else:
            template = ALERT_TEMPLATES["default"]

        return template.format(
            item=item,
            price=data.get("price", "?"),
            currency=data.get("currency", ""),
            city=data.get("city", "العراق"),
            summary=data.get("summary", ""),
        )

    async def record_alert(self, user_id: int, text: str, opportunity_id: int, channel: str = "whatsapp"):
        alert = AlertSent(
            user_id=user_id,
            alert_text=text,
            opportunity_id=opportunity_id,
            channel=channel,
        )
        self.db.add(alert)
        await self.db.commit()

    async def run_cycle(self) -> int:
        opportunities = await self.get_pending_opportunities()
        if not opportunities:
            return 0

        sent_count = 0
        for opp in opportunities:
            users = await self.match_users(opp)
            alert_text = self.format_alert(opp["data"])

            for user in users:
                try:
                    await self.send_whatsapp(user["phone"], alert_text)
                    await self.record_alert(user["id"], alert_text, opp["id"])
                    sent_count += 1
                    logger.info("alert_sent", user=user["id"], opportunity=opp["id"])
                except Exception as e:
                    logger.error("alert_send_failed", user=user["id"], error=str(e))

        return sent_count

    async def send_whatsapp(self, phone: str, text: str):
        from twilio.rest import Client
        from app.core.config import get_settings

        settings = get_settings()
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        client.messages.create(
            from_=settings.TWILIO_WHATSAPP_TO,
            to=f"whatsapp:{phone}",
            body=text,
        )
