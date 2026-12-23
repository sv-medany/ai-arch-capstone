"""Knowledge Index in Qdrant. Runs inside this process unless it gets a server URL."""
from uuid import uuid4

from qdrant_client import QdrantClient, models

from ...domain.models import Chunk

LIVE = "policies"                     # an alias, so a new index goes live in one step


def as_number(date: str) -> int:
    return int(date.replace("-", ""))


class QdrantIndex:
    def __init__(self, url: str = ":memory:"):
        self.db = QdrantClient(url)

    def replace_all(self, chunks: list[Chunk], vectors: list[list[float]], model: str) -> None:
        old = [a.collection_name for a in self.db.get_aliases().aliases if a.alias_name == LIVE]
        new = f"{LIVE}-{uuid4().hex[:8]}"
        self.db.create_collection(new, vectors_config=models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE))
        self.db.upsert(new, [
            models.PointStruct(id=n, vector=vector, payload={
                "id": c.id, "text": c.text, "language": c.language, "effective_from": c.effective_from, "effective_to": c.effective_to,
                "from_day": as_number(c.effective_from), "to_day": as_number(c.effective_to), "embedding_model": model})
            for n, (c, vector) in enumerate(zip(chunks, vectors, strict=True))])
        switch: list = [models.DeleteAliasOperation(delete_alias=models.DeleteAlias(alias_name=LIVE))] if old else []
        switch.append(models.CreateAliasOperation(create_alias=models.CreateAlias(collection_name=new, alias_name=LIVE)))
        self.db.update_collection_aliases(switch)
        for name in old:
            self.db.delete_collection(name)

    def nearest(self, vector: list[float], language: str, date: str, model: str, limit: int) -> list[Chunk]:
        rule = self._rule(language, date)
        rule.must.append(models.FieldCondition(key="embedding_model", match=models.MatchValue(value=model)))
        return [self._chunk(p) for p in self.db.query_points(LIVE, query=vector, query_filter=rule, limit=limit).points]

    def in_force(self, language: str, date: str) -> list[Chunk]:
        found, page = [], None
        while True:
            points, page = self.db.scroll(LIVE, scroll_filter=self._rule(language, date), limit=256, offset=page)
            found += map(self._chunk, points)
            if page is None:
                return found

    @staticmethod
    def _rule(language: str, date: str) -> models.Filter:
        day = as_number(date)
        return models.Filter(must=[
            models.FieldCondition(key="language", match=models.MatchValue(value=language)),
            models.FieldCondition(key="from_day", range=models.Range(lte=day)),
            models.FieldCondition(key="to_day", range=models.Range(gte=day))])

    @staticmethod
    def _chunk(point) -> Chunk:
        return Chunk(*(point.payload[k] for k in ("id", "text", "language", "effective_from", "effective_to")))
