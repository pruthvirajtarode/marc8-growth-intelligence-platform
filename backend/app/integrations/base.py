from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class AdapterResult(BaseModel):
    provider: str
    mode: str  # live | sandbox | not_configured
    success: bool = True
    data: Dict[str, Any] = Field(default_factory=dict)
    source_url: Optional[str] = None
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    error: Optional[str] = None
