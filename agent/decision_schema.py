from typing import Literal

from pydantic import BaseModel, Field


class Decision(BaseModel):
    decision: Literal["buy", "sell", "hold"]
    confidence: float = Field(ge=0.0, le=1.0, description="0-1 confidence score")
    rationale: str = Field(description="2-3 sentence explanation")
    key_factors: list[str] = Field(description="Top 3-5 factors driving the decision")
