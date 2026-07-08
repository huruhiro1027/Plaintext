import os
import sys
from unittest.mock import MagicMock

import pytest

# Ensure the application module (project_folder/app.py) is importable.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(PROJECT_ROOT, "project_folder")
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

# A GOOGLE_API_KEY must be present at import time, otherwise app.py raises.
os.environ.setdefault("GOOGLE_API_KEY", "test-key")

import app as app_module  # noqa: E402


@pytest.fixture
def app_mod():
    """The imported Flask application module under test."""
    return app_module


@pytest.fixture
def client(app_mod):
    """A Flask test client for exercising the HTTP routes."""
    app_mod.app.config.update(TESTING=True)
    return app_mod.app.test_client()


@pytest.fixture
def mock_model(app_mod, monkeypatch):
    """Replace the Gemini model with a MagicMock so no network calls happen."""
    fake_model = MagicMock()
    monkeypatch.setattr(app_mod, "model", fake_model)
    return fake_model
