from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class AgentExecutionResult:
    agent_name: str
    stage_number: int
    output: Dict[str, Any]
    provider_mode: str = "sandbox"
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    logs: List[str] = field(default_factory=list)
