from dataclasses import asdict, dataclass, field

DRAFT, WAITING_FOR_LEAD, APPROVED = "draft", "waiting for marketing lead", "approved"


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    category: str
    stock: int
    price: float
    cost: float

    def margin_after(self, discount: int) -> float:
        """Share of the discounted price that is left after paying for the product."""
        price = self.price * (1 - discount / 100)
        return (price - self.cost) / price


@dataclass
class Brief:
    """What the manager has decided so far. Kept as fields, so chat history can't change it."""
    goal: str = ""
    segment: str = ""
    discount: int = 0
    must_include: list[str] = field(default_factory=list)
    must_leave_out: list[str] = field(default_factory=list)


@dataclass
class Draft:
    version: int
    products: list[str]
    discount: int
    segment: str
    audience: int
    message_ar: str
    message_en: str
    status: str = DRAFT


@dataclass
class Session:
    """One campaign conversation. Survives restarts, so a manager can come back tomorrow."""
    id: str
    manager_id: str
    category: str
    brief: Brief = field(default_factory=Brief)
    draft: Draft | None = None
    messages: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        return cls(**{**data, "brief": Brief(**data["brief"]), "draft": Draft(**data["draft"]) if data["draft"] else None})
