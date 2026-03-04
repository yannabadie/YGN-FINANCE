"""Tests for NLMClient wrapper (NotebookLM client abstraction)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.notebooklm.client import NLMClient
from src.storage.models import DiscoveredSource, Domain, SourceType


def _make_source(
    url: str = "https://arxiv.org/abs/2401.00001",
    title: str = "Finance Paper",
    source_type: SourceType = SourceType.ARXIV,
) -> DiscoveredSource:
    """Helper factory for creating DiscoveredSource instances."""
    return DiscoveredSource(
        url=url,
        title=title,
        summary="A summary",
        domains=[Domain.TRADING],
        score=8,
        source_type=source_type,
    )


@pytest.mark.asyncio
class TestNLMClient:
    """Tests for the NLMClient wrapper class."""

    async def test_nlm_client_get_or_create_notebook(self, tmp_path):
        """get_or_create_notebook creates notebook when list returns empty."""
        # Arrange: mock nlm_client with notebooks API
        mock_nlm = AsyncMock()
        # list returns empty -> no existing notebooks
        mock_nlm.notebooks.list.return_value = []
        # create returns a mock notebook with id="nb-123"
        mock_notebook = MagicMock()
        mock_notebook.id = "nb-123"
        mock_notebook.title = "YGN-Trading"
        mock_nlm.notebooks.create.return_value = mock_notebook

        client = NLMClient(mock_nlm)
        client.cache_path = tmp_path / "notebooks.json"

        # Act
        result = await client.get_or_create_notebook("YGN-Trading")

        # Assert
        assert result == "nb-123"
        mock_nlm.notebooks.create.assert_called_once_with("YGN-Trading")

    async def test_nlm_client_push_url_source(self, tmp_path):
        """push_source dispatches ARXIV sources to sources.add_url."""
        # Arrange
        mock_nlm = AsyncMock()
        client = NLMClient(mock_nlm)
        client.cache_path = tmp_path / "notebooks.json"

        source = _make_source(
            url="https://arxiv.org/abs/2401.00001",
            title="Finance Paper",
            source_type=SourceType.ARXIV,
        )

        # Act
        await client.push_source("nb-123", source)

        # Assert: add_url was called with notebook_id and url
        mock_nlm.sources.add_url.assert_called_once_with("nb-123", source.url)

    async def test_nlm_client_push_youtube_source(self, tmp_path):
        """push_source dispatches YOUTUBE sources to sources.add_url (auto-detects YouTube)."""
        # Arrange
        mock_nlm = AsyncMock()
        client = NLMClient(mock_nlm)
        client.cache_path = tmp_path / "notebooks.json"

        source = _make_source(
            url="https://www.youtube.com/watch?v=abc123",
            title="Finance Video",
            source_type=SourceType.YOUTUBE,
        )

        # Act
        await client.push_source("nb-456", source)

        # Assert: add_url is called (notebooklm-py's add_url auto-detects YouTube)
        mock_nlm.sources.add_url.assert_called_once_with("nb-456", source.url)
