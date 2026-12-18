"""Pytest configuration for the CiteFlow AI backend."""

import asyncio
import sys

import pytest

# Ensure the backend/app package is importable when running pytest from backend/.
sys.path.insert(0, "")

from app.config import reset_settings_cache  # noqa: E402
from app.store import reset_store  # noqa: E402


@pytest.fixture(autouse=True)
def reset_config():
    reset_settings_cache()
    reset_store()


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
