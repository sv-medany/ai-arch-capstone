from ....shared.persistence.database import Database
from ...domain.models import IngestionRun, RunStatus
from ...domain.repositories import IngestionRunRepository


class SqlIngestionRunRepository(IngestionRunRepository):
    def __init__(self, database: Database):
        self.database = database

    def add(self, run: IngestionRun) -> None:
        self.database.write("INSERT INTO ingestion_run (fingerprint, status, clauses, embedded, seconds, note) VALUES (?, ?, ?, ?, ?, ?)",
                            run.fingerprint, run.status.value, run.clauses, run.embedded, run.seconds, run.note)

    def latest(self, limit: int = 1) -> list[IngestionRun]:
        rows = self.database.read("SELECT fingerprint, status, clauses, embedded, seconds, note FROM ingestion_run ORDER BY id DESC LIMIT ?", limit)
        return [IngestionRun(row[0], RunStatus(row[1]), *row[2:]) for row in rows]
