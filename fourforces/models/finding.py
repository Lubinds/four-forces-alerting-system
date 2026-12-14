from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

FindingKind = Literal["observation", "forecast", "reported_notice"]


@dataclass
class Finding:
    text: str
    kind: FindingKind
    scope: str  # Geographic scope of the evidence, e.g. "Miami-Dade County".
    applies_at: str | None
    evidence_ids: list[str]
    conflict: bool = False
