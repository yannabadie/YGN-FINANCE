"""Tests for the notebook rotation manager."""

from unittest.mock import AsyncMock

import pytest

from src.notebooklm.rotation import RotationManager


@pytest.mark.asyncio
async def test_rotation_not_needed():
    """When source count (30) is below max (50), rotation is not needed."""
    nlm_client = AsyncMock()
    manager = RotationManager(nlm_client=nlm_client, max_sources=50)
    nlm_client.get_source_count.return_value = 30
    needs = await manager.needs_rotation("nb-123")
    assert needs is False


@pytest.mark.asyncio
async def test_rotation_needed():
    """When source count (50) equals max (50), rotation is needed."""
    nlm_client = AsyncMock()
    manager = RotationManager(nlm_client=nlm_client, max_sources=50)
    nlm_client.get_source_count.return_value = 50
    needs = await manager.needs_rotation("nb-123")
    assert needs is True


@pytest.mark.asyncio
async def test_ensure_capacity_removes_when_full():
    """When at capacity, ensure_capacity should remove the oldest source."""
    nlm_client = AsyncMock()
    manager = RotationManager(nlm_client=nlm_client, max_sources=50)
    nlm_client.get_source_count.return_value = 50
    await manager.ensure_capacity("nb-123")
    nlm_client.remove_oldest_source.assert_called_once_with("nb-123")
