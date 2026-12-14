from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SourceKind = Literal["official", "media", "lookup"]


@dataclass
class Source:
    id: str  # Assigned by this script (S1, S2, ...), never by the model.
    publisher: str  # Host, e.g. "cityofdoral.com".
    title: str
    url: str | None
    kind: SourceKind
    retrieved_at: str | None = None
    published_at: str | None = None  # Agency notice date.
    observed_at: str | None = None  # Measurement time.
    expires_at: str | None = None  # Only when the notice states one.
    scope: str | None = None  # Jurisdiction implied by the publisher, when known.
    snippet: str | None = None  # Quoted source text: shown on cards, later sent to Claude.
