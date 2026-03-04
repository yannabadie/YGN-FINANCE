"""Keyword-based domain classifier for finance content.

Maps scraped titles and summaries to one or more ``Domain`` categories
using pre-compiled, case-insensitive regex patterns built from a
configurable keyword dictionary.
"""

from __future__ import annotations

import re
from typing import Pattern

from src.storage.models import Domain


class DomainClassifier:
    """Classify text into finance :class:`Domain` categories.

    Parameters
    ----------
    domain_keywords:
        Mapping of domain name (matching :class:`Domain` values) to a list
        of keywords.  Each keyword is escaped and compiled into a
        word-boundary regex with ``re.IGNORECASE``.
    """

    def __init__(self, domain_keywords: dict[str, list[str]]) -> None:
        self._patterns: dict[Domain, list[Pattern[str]]] = {}
        for domain_name, keywords in domain_keywords.items():
            domain = Domain(domain_name)
            self._patterns[domain] = [
                re.compile(rf"\b{re.escape(kw)}\b", re.IGNORECASE)
                for kw in keywords
            ]

    def classify(
        self, title: str, summary: str | None = None
    ) -> list[Domain]:
        """Return the list of :class:`Domain` enums matching *title*/*summary*.

        The title and optional summary are concatenated into a single
        search text.  Each domain's pre-compiled patterns are tested
        against the text; a domain is included in the result as soon as
        any of its patterns match.

        Parameters
        ----------
        title:
            The title of the content to classify.
        summary:
            Optional summary / abstract text.

        Returns
        -------
        list[Domain]
            Matching domains (may be empty).
        """
        text = title if summary is None else f"{title} {summary}"
        matched: list[Domain] = []
        for domain, patterns in self._patterns.items():
            if any(p.search(text) for p in patterns):
                matched.append(domain)
        return matched
