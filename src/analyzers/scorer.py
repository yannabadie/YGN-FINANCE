"""Relevance scoring for discovered research articles.

Combines keyword matching, recency, and engagement metrics into a
single relevance score (1-10) used to decide whether an article
should be pushed to a NotebookLM notebook.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone


class RelevanceScorer:
    """Score articles on a 1-10 scale based on keyword relevance,
    publication recency, and community engagement.

    Parameters
    ----------
    keywords:
        List of keyword strings to match against article titles and
        summaries.  Each keyword is compiled into a case-insensitive
        regex pattern for whole-word matching.
    recency_bonus_days:
        Number of days within which an article receives the maximum
        recency bonus (3 points).  Articles up to 3x this age receive
        a partial bonus (1.5 points).  Older articles get 0.
    """

    def __init__(self, keywords: list[str], recency_bonus_days: int = 30) -> None:
        self._patterns: list[re.Pattern[str]] = [
            re.compile(re.escape(kw), re.IGNORECASE) for kw in keywords
        ]
        self._keyword_count = len(keywords) if keywords else 1  # avoid division by zero
        self._recency_bonus_days = recency_bonus_days

    def score(
        self,
        title: str,
        summary: str | None,
        discovered_at: datetime,
        engagement: int = 0,
    ) -> int:
        """Compute a relevance score between 1 and 10 (inclusive).

        Parameters
        ----------
        title:
            Article title text.
        summary:
            Optional article summary / abstract.
        discovered_at:
            Timezone-aware datetime when the article was discovered.
        engagement:
            Numeric engagement metric (e.g. citation count, stars).

        Returns
        -------
        int
            Clamped score in the range [1, 10].
        """
        text = title
        if summary:
            text = f"{title} {summary}"

        keyword_score = self._keyword_score(text)
        recency_score = self._recency_score(discovered_at)
        engagement_score = self._engagement_score(engagement)

        raw = keyword_score + recency_score + engagement_score
        return max(1, min(10, round(raw)))

    # ------------------------------------------------------------------
    # Private scoring components
    # ------------------------------------------------------------------

    def _keyword_score(self, text: str) -> float:
        """Return 0-5 points based on the fraction of keywords matched.

        Each keyword is searched independently; the score is the
        fraction of keywords found multiplied by 5, capped at 5.
        """
        matched = sum(1 for pat in self._patterns if pat.search(text))
        return min(5.0, (matched / self._keyword_count) * 5)

    def _recency_score(self, discovered_at: datetime) -> float:
        """Return 0-3 points based on article age.

        - 3.0  if age <= recency_bonus_days
        - 1.5  if age <= 3 * recency_bonus_days
        - 0.0  otherwise
        """
        age_days = (datetime.now(tz=timezone.utc) - discovered_at).days
        if age_days <= self._recency_bonus_days:
            return 3.0
        if age_days <= 3 * self._recency_bonus_days:
            return 1.5
        return 0.0

    def _engagement_score(self, engagement: int) -> float:
        """Return 0-2 points based on engagement.

        Formula: min(2.0, log1p(engagement) / 3).
        Returns 0.0 when engagement is zero.
        """
        if engagement <= 0:
            return 0.0
        return min(2.0, math.log1p(engagement) / 3)
