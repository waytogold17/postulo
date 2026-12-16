"""Common offer model shared by all sources."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import asdict, dataclass, field


@dataclass
class Offer:
    source: str
    source_id: str
    title: str
    company: str = ""
    location: str = ""
    contract: str = ""
    url: str = ""
    description: str = ""
    published: str = ""  # ISO date (YYYY-MM-DD) when known
    skills: list[str] = field(default_factory=list)
    score: int = 0
    reasons: list[str] = field(default_factory=list)
    already_seen: bool = False

    @property
    def key(self) -> str:
        return f"{self.source}:{self.source_id}"

    @property
    def fingerprint(self) -> str:
        """Cross-source duplicate key: same title + company + city."""
        base = "|".join(norm(x) for x in (self.title, self.company, self.location.split(" ")[0] if self.location else ""))
        return hashlib.sha256(base.encode()).hexdigest()[:16]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["key"] = self.key
        return d


def norm(text: str) -> str:
    text = unicodedata.normalize("NFD", text or "")
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text.lower()).strip()


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?:\+33\s?|0)[1-9](?:[\s.-]?\d{2}){4}")


def scrub(text: str, limit: int = 6000) -> str:
    """Drop emails and phone numbers (recruiter personal data) and cap length."""
    text = _EMAIL.sub("[email retiré]", text or "")
    text = _PHONE.sub("[téléphone retiré]", text)
    return text[:limit]
