from abc import ABC, abstractmethod

from .models import Item, Offer, ServiceState


class OfferReader(ABC):
    @abstractmethod
    def live(self) -> list[Offer]:
        """Returns nothing if the campaign service is down, so the shop keeps working at normal prices."""


class ItemRepository(ABC):
    @abstractmethod
    def all(self) -> list[Item]: ...


class CustomerRepository(ABC):
    @abstractmethod
    def find(self, customer_id: str) -> tuple[str, str] | None:
        """Returns the customer's name and segment."""


class ServiceMonitor(ABC):
    @abstractmethod
    def check(self) -> list[ServiceState]: ...
