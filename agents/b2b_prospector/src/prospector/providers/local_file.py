from __future__ import annotations

import csv
import json
from pathlib import Path
from prospector.providers.base import PlaceProvider
from prospector.schemas import RawPlace, SearchQuery


class ProviderError(Exception):
    """Erro controlado ao consultar ou ler uma fonte de estabelecimentos."""


class LocalFileProvider(PlaceProvider):
    name = "local_file"

    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)

    async def search(self, query: SearchQuery) -> list[RawPlace]:
        if not self.file_path.exists():
            raise ProviderError(f"Arquivo de origem não encontrado: {self.file_path}")

        suffix = self.file_path.suffix.lower()
        if suffix == ".json":
            rows = self._read_json()
        elif suffix == ".csv":
            rows = self._read_csv()
        else:
            raise ProviderError(f"Formato não suportado para LocalFileProvider: {suffix}")

        places = [RawPlace(source=self.name, **row) for row in rows]
        filtered = self._filter_places(places, query)
        return filtered[: query.limit]

    def _read_json(self) -> list[dict]:
        try:
            data = json.loads(self.file_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProviderError(f"Falha ao ler JSON '{self.file_path}': {exc}") from exc

        if not isinstance(data, list):
            raise ProviderError("O JSON de estabelecimentos deve conter uma lista de objetos.")
        return data

    def _read_csv(self) -> list[dict]:
        try:
            with self.file_path.open("r", encoding="utf-8", newline="") as f:
                return list(csv.DictReader(f))
        except (OSError, csv.Error) as exc:
            raise ProviderError(f"Falha ao ler CSV '{self.file_path}': {exc}") from exc

    @staticmethod
    def _filter_places(places: list[RawPlace], query: SearchQuery) -> list[RawPlace]:
        result: list[RawPlace] = []
        city_q = query.city.casefold()
        hood_q = query.neighborhood.casefold() if query.neighborhood else None

        for p in places:
            if p.city and city_q not in p.city.casefold():
                continue
            if hood_q and p.neighborhood and hood_q not in p.neighborhood.casefold():
                continue
            if query.category != "unknown" and p.category != "unknown" and p.category != query.category:
                continue
            result.append(p)
        return result