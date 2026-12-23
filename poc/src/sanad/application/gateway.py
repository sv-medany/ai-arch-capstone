"""LLM Gateway: the only way to reach a model. Tries hosts in order and skips a sick one."""
import time

from ..domain.guards import mask
from ..domain.ports import ChatModel, ModelUnavailable


class LLMGateway:
    def __init__(self, hosts: list[ChatModel], max_failures: int = 3, rest_seconds: float = 60, clock=time.monotonic):
        self.hosts, self.max_failures, self.rest_seconds, self.clock = hosts, max_failures, rest_seconds, clock
        self.failures = {h.name: 0 for h in hosts}
        self.resting_until = {h.name: 0.0 for h in hosts}

    def complete(self, system: str, user: str) -> tuple[str, str]:
        """Returns (text, host name). Raises ModelUnavailable if every host fails."""
        safe = mask(user)                                      # second personal-data check
        for host in self.hosts:
            if self.clock() < self.resting_until[host.name]:
                continue                                       # circuit open
            try:
                text = host.complete(system, safe)
                self.failures[host.name] = 0
                return text, host.name
            except ModelUnavailable:
                self.failures[host.name] += 1
                if self.failures[host.name] >= self.max_failures:
                    self.resting_until[host.name] = self.clock() + self.rest_seconds
        raise ModelUnavailable("no model host is available")
