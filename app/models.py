from typing import List, Optional
from pydantic import BaseModel, Field


class SourceResult(BaseModel):
    source: str
    status: str
    answer: Optional[str] = None
    error: Optional[str] = None


class FactCheckResult(BaseModel):
    question: str
    answer: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str
    sources: List[SourceResult]