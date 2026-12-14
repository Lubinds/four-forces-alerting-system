from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from .finding import Finding
from .source import Source

SearchState = Literal["matched", "no_match", "unavailable", "disabled"]


@dataclass
class Brief:
    scope: str
    topic: str
    language: str
    generated_at: str
    searched_at: str | None
    cached: bool
    search_state: SearchState
    findings: list[Finding] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    generated_by: str = "template"  # Claude model ID, or "template".
    usage: dict = field(default_factory=dict)  # Provider credits/tokens for this run.
