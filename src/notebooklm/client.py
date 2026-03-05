"""NotebookLM client wrapper for multi-notebook management.

Wraps the notebooklm-py library to provide:
- Notebook name-to-ID caching with JSON persistence
- Source dispatch by type (URL, YouTube, text)
- Source count and rotation helpers
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from src.storage.models import DiscoveredSource, SourceType

logger = logging.getLogger(__name__)


class NLMClient:
    """Wrapper around the notebooklm-py client for multi-notebook management.

    Provides notebook caching (name -> id mapping) and source dispatch
    that routes DiscoveredSource objects to the correct notebooklm-py
    add method based on source type.

    Args:
        nlm_client: An instance of notebooklm.NotebookLMClient (or AsyncMock).
        notebooks_cache: Optional pre-populated name->id cache dict.
    """

    def __init__(
        self,
        nlm_client,
        notebooks_cache: dict[str, str] | None = None,
    ) -> None:
        self._client = nlm_client
        self._cache: dict[str, str] = notebooks_cache or {}
        self.cache_path: Path = Path("data/notebooks.json")

    async def get_or_create_notebook(self, name: str) -> str:
        """Get a notebook ID by name, creating it if it doesn't exist.

        Checks the in-memory cache first, then lists existing notebooks
        on the NotebookLM account.  Creates a new notebook only when
        no match is found.  The cache is persisted to disk after every
        creation.

        Args:
            name: The desired notebook name (e.g. "YGN-Trading").

        Returns:
            The notebook ID string.
        """
        # 1. Check in-memory cache
        if name in self._cache:
            logger.debug("Notebook '%s' found in cache: %s", name, self._cache[name])
            return self._cache[name]

        # 2. List existing notebooks on the account
        notebooks = await self._client.notebooks.list()
        for nb in notebooks:
            if nb.title == name:
                self._cache[name] = nb.id
                self._save_cache()
                logger.info("Found existing notebook '%s' -> %s", name, nb.id)
                return nb.id

        # 3. Create a new notebook
        notebook = await self._client.notebooks.create(name)
        self._cache[name] = notebook.id
        self._save_cache()
        logger.info("Created new notebook '%s' -> %s", name, notebook.id)
        return notebook.id

    async def push_source(self, notebook_id: str, source: DiscoveredSource) -> None:
        """Push a discovered source to a NotebookLM notebook.

        Dispatches to the appropriate notebooklm-py method based on
        the source type:
        - YOUTUBE: sources.add_url (auto-detects YouTube internally)
        - TWITTER: sources.add_text (tweets are pushed as text content)
        - All others: sources.add_url

        Args:
            notebook_id: Target notebook ID.
            source: The DiscoveredSource to push.
        """
        if source.source_type == SourceType.YOUTUBE:
            logger.debug("Pushing YouTube source to %s: %s", notebook_id, source.url)
            await self._client.sources.add_url(notebook_id, source.url)
        elif source.source_type == SourceType.TWITTER:
            logger.debug("Pushing Twitter source as text to %s: %s", notebook_id, source.title)
            content = source.summary or source.url
            await self._client.sources.add_text(notebook_id, source.title, content)
        else:
            logger.debug("Pushing URL source to %s: %s", notebook_id, source.url)
            await self._client.sources.add_url(notebook_id, source.url)

    async def get_source_count(self, notebook_id: str) -> int:
        """Get the number of sources in a notebook.

        Args:
            notebook_id: The notebook ID to query.

        Returns:
            Number of sources currently in the notebook.
        """
        sources = await self._client.sources.list(notebook_id)
        return len(sources)

    async def remove_oldest_source(self, notebook_id: str) -> None:
        """Remove the oldest source from a notebook.

        Lists all sources and deletes the last one (oldest) to make
        room for new sources when the notebook is at capacity.

        Args:
            notebook_id: The notebook ID to remove from.
        """
        sources = await self._client.sources.list(notebook_id)
        if sources:
            oldest = sources[-1]
            logger.info(
                "Removing oldest source '%s' (%s) from notebook %s",
                oldest.title,
                oldest.id,
                notebook_id,
            )
            await self._client.sources.delete(notebook_id, oldest.id)

    def _save_cache(self) -> None:
        """Persist the notebook name->id cache to a JSON file."""
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self._cache, indent=2))
            logger.debug("Saved notebook cache to %s", self.cache_path)
        except OSError as exc:
            logger.warning("Failed to save notebook cache: %s", exc)

    def load_cache(self) -> None:
        """Load the notebook name->id cache from disk if it exists."""
        if self.cache_path.exists():
            try:
                self._cache = json.loads(self.cache_path.read_text())
                logger.debug(
                    "Loaded notebook cache from %s: %d entries",
                    self.cache_path, len(self._cache),
                )
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Failed to load notebook cache: %s", exc)
                self._cache = {}
