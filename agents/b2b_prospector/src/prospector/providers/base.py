from __future__ import annotations

from abc import ABC, abstractmethod
from prospector.schemas import RawPlace, SearchQuery


class PlaceProvider(ABC):
    name: str

    @abstractmethod
    async def search(self, query: SearchQuery) -> list[RawPlace]:
        """Busca estabelecimentos e retorna uma lista normalizada de RawPlace."""
        raise NotImplementedError