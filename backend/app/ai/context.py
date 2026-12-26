from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class AgentContext:
    customer_id: UUID