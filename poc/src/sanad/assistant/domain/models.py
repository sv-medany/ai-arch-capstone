"""The things Sanad works with."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Chunk:
    """One policy clause, with the dates it applies to."""
    id: str
    text: str
    language: str
    effective_from: str
    effective_to: str
    score: float = 0.0

    def in_force(self, date: str) -> bool:
        return self.effective_from <= date <= self.effective_to   # ISO dates sort correctly as text

    @property
    def body(self) -> str:
        """The clause without its heading."""
        return self.text.partition("\n")[2].replace("\n", " ")


@dataclass(frozen=True)
class Order:
    id: str
    item: str
    status: str
    bought: str


@dataclass
class Memory:
    """What we remember about a conversation: hybrid compaction."""
    pinned: dict = field(default_factory=dict)
    summary: str = ""
    recent: list = field(default_factory=list)      # [(question, answer), ...]


@dataclass
class Reply:
    answer: str
    trace: dict
