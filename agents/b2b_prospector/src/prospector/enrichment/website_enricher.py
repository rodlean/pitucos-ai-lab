from __future__ import annotations

import asyncio
import random
import re
from html.parser import HTMLParser
import httpx
from prospector.enrichment.cache import EnrichmentCache
from prospector.schemas import EnrichedLead, RawPlace, WebsiteSnapshot


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

_SIGNAL_KEYWORDS: dict[str, tuple[str, ...]] = {
    "natural_food": ("natural", "artesanal", "sem conservantes", "petisco", "bifinho", "desidratado"),
    "grooming_care": ("banho e tosa", "banho", "tosa", "estetica", "estética", "creche", "day care"),
    "veterinary": ("veterinaria", "veterinária", "clinica", "clínica", "vacina", "consulta"),
    "ecommerce": ("loja virtual", "compre online", "carrinho", "frete", "delivery"),
}


class _HTMLTextExtractor(HTMLParser):
    """Extrator leve de título, meta description e texto visível sem dependências externas."""

    def __init__(self) -> None:
        super().__init__()
        self._ignore_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.meta_description: str | None = None
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in {"script", "style", "noscript", "svg"}:
            self._ignore_depth += 1
            return
        if tag_l == "title":
            self._in_title = True
        elif tag_l == "meta":
            attr_map = {k.lower(): (v or "") for k, v in attrs}
            if attr_map.get("name", "").lower() == "description" and attr_map.get("content"):
                self.meta_description = " ".join(attr_map["content"].split())

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l in {"script", "style", "noscript", "svg"} and self._ignore_depth > 0:
            self._ignore_depth -= 1
        elif tag_l == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._ignore_depth > 0:
            return
        cleaned = " ".join(data.split())
        if not cleaned:
            return
        if self._in_title:
            self.title_parts.append(cleaned)
        else:
            self.text_parts.append(cleaned)

    def build_snapshot(self, url: str, max_chars: int = 1500) -> WebsiteSnapshot:
        full_text = " ".join(self.text_parts)
        excerpt = full_text[:max_chars]
        title = " ".join(self.title_parts).strip() or None

        corpus_lower = f"{title or ''} {self.meta_description or ''} {full_text}".casefold()
        signals = [
            label
            for label, keywords in _SIGNAL_KEYWORDS.items()
            if any(kw.casefold() in corpus_lower for kw in keywords)
        ]
        emails = sorted(set(_EMAIL_RE.findall(full_text)))[:5]

        return WebsiteSnapshot(
            url=url,
            title=title,
            meta_description=self.meta_description,
            text_excerpt=excerpt,
            found_emails=emails,
            detected_signals=signals,
        )


class WebsiteEnricher:
    """Enriquece RawPlace com dados públicos do site usando retry (backoff + jitter), semáforo e cache."""

    def __init__(
        self,
        cache: EnrichmentCache | None = None,
        max_concurrency: int = 5,
        timeout_seconds: float = 10.0,
        max_retries: int = 3,
        base_backoff_seconds: float = 0.5,
        user_agent: str = "ai-b2b-prospector/0.2 (+local-enrichment)",
    ) -> None:
        self.cache = cache
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.base_backoff_seconds = base_backoff_seconds
        self.user_agent = user_agent

    async def enrich_many(self, places: list[RawPlace]) -> list[EnrichedLead]:
        tasks = [self.enrich_one(place) for place in places]
        return await asyncio.gather(*tasks)

    async def enrich_one(self, place: RawPlace) -> EnrichedLead:
        if not place.website:
            return EnrichedLead(place=place, status="no_website", attempts=0)

        url = place.website
        if self.cache is not None:
            cached = self.cache.get(url)
            if cached is not None:
                return EnrichedLead(place=place, status="cached", attempts=0, website_data=cached)

        async with self.semaphore:
            attempts = 0
            last_error: str | None = None

            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=True,
                headers={"User-Agent": self.user_agent},
            ) as client:
                while attempts < self.max_retries:
                    attempts += 1
                    try:
                        response = await client.get(url)
                        if response.status_code == 429 or response.status_code >= 500:
                            raise httpx.HTTPStatusError(
                                f"Status transitório {response.status_code}",
                                request=response.request,
                                response=response,
                            )
                        response.raise_for_status()

                        parser = _HTMLTextExtractor()
                        parser.feed(response.text)
                        snapshot = parser.build_snapshot(url=str(response.url))

                        if self.cache is not None:
                            self.cache.set(url, snapshot)

                        return EnrichedLead(
                            place=place,
                            status="enriched",
                            attempts=attempts,
                            website_data=snapshot,
                        )
                    except (httpx.TimeoutException, httpx.RequestError, httpx.HTTPStatusError) as exc:
                        last_error = str(exc)
                        if attempts >= self.max_retries:
                            break
                        sleep_for = self._compute_backoff(attempts)
                        await asyncio.sleep(sleep_for)

            return EnrichedLead(
                place=place,
                status="failed",
                attempts=attempts,
                error=last_error or "Falha desconhecida no enriquecimento.",
            )

    def _compute_backoff(self, attempt: int) -> float:
        exponential = self.base_backoff_seconds * (2 ** (attempt - 1))
        jitter = random.uniform(0.0, self.base_backoff_seconds)
        return exponential + jitter