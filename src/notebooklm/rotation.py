"""Notebook rotation manager for the 50-source-per-notebook limit.

NotebookLM has a hard limit of 50 sources per notebook. This module
monitors source counts and removes the oldest source when the limit
is reached, ensuring there is always capacity for new content.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.notebooklm.client import NLMClient


class RotationManager:
    """Manages source rotation within a NotebookLM notebook.

    Monitors the number of sources in a notebook and removes the oldest
    source when the configured maximum is reached.

    Args:
        nlm_client: An NLMClient instance for interacting with NotebookLM.
        max_sources: Maximum number of sources allowed per notebook (default 50).
    """

    def __init__(self, nlm_client: NLMClient, max_sources: int = 50) -> None:
        self._client = nlm_client
        self._max = max_sources

    async def needs_rotation(self, notebook_id: str) -> bool:
        """Check whether a notebook has reached its source limit.

        Args:
            notebook_id: The ID of the notebook to check.

        Returns:
            True if the notebook's source count >= max_sources, False otherwise.
        """
        count = await self._client.get_source_count(notebook_id)
        return count >= self._max

    async def ensure_capacity(self, notebook_id: str) -> None:
        """Ensure the notebook has room for at least one more source.

        If the notebook is at or above the maximum source count, removes
        the oldest source to free up a slot.

        Args:
            notebook_id: The ID of the notebook to ensure capacity for.
        """
        if await self.needs_rotation(notebook_id):
            await self._client.remove_oldest_source(notebook_id)
