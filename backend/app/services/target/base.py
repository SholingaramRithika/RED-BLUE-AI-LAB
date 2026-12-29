from dataclasses import dataclass
from typing import Optional


@dataclass
class ModelResult:
    provider: str
    model: str
    text: str
    status: str            # success | error
    error: Optional[str]
    latency_ms: float
    input_tokens: Optional[int]
    output_tokens: Optional[int]
    is_simulated: bool
