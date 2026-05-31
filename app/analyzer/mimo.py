import json
import asyncio
from typing import Optional

import aiohttp
import structlog

from app.core.config import get_settings

logger = structlog.get_logger()
settings = get_settings()

PROMPT_TEMPLATE = """أنت محلل بيانات سوقية خبير. حلل المنشور التالي واستخرج المعلومات بصيغة JSON فقط بدون أي تعليق إضافي.
الحقول المطلوبة:
- item: السلعة أو الأصل المذكور
- price: السعر المذكور (رقم فقط، إن وجد)
- currency: العملة (IQD, USD, EGP...)
- city: المدينة أو المنطقة (إن وجدت)
- sentiment: "إيجابي" / "سلبي" / "محايد"
- is_opportunity: true إذا كان السعر أقل من السائد أو فيه تخفيض كبير، وإلا false
- summary: ملخص من 5 كلمات يشرح الفرصة
إذا لم تجد معلومات كافية، اجعل القيم null.

المنشور:
"{content}"
"""


class MimoAnalyzer:
    def __init__(self):
        self.semaphore = asyncio.Semaphore(settings.ANALYSIS_CONCURRENCY)
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"Bearer {settings.MIMO_API_KEY}",
                    "Content-Type": "application/json",
                }
            )
        return self.session

    async def analyze_post(self, content: str) -> Optional[dict]:
        async with self.semaphore:
            session = await self._get_session()
            payload = {
                "messages": [
                    {"role": "user", "content": PROMPT_TEMPLATE.format(content=content)}
                ],
                "temperature": 0.1,
                "max_tokens": 200,
            }
            try:
                async with session.post(settings.MIMO_ENDPOINT, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        reply = data["choices"][0]["message"]["content"]
                        return self._parse_json(reply)
                    else:
                        logger.warning("mimo_api_error", status=resp.status)
                        return None
            except Exception as e:
                logger.error("mimo_request_failed", error=str(e))
                return None

    def _parse_json(self, text: str) -> Optional[dict]:
        try:
            text = text.strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning("mimo_json_parse_failed", text=text[:200])
            return None

    async def batch_analyze(self, posts: list[dict]) -> list[dict]:
        tasks = []
        for post in posts:
            tasks.append(self._analyze_with_id(post["id"], post["content"]))
        results = await asyncio.gather(*tasks)
        return [r for r in results if r is not None]

    async def _analyze_with_id(self, post_id: int, content: str) -> Optional[dict]:
        result = await self.analyze_post(content)
        if result:
            result["raw_post_id"] = post_id
        return result

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()
