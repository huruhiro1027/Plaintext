"""Tests for the import-time API key guard in app.py."""

import importlib
import sys

import pytest


def test_import_without_api_key_raises(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    # Prevent python-dotenv from repopulating the key from a .env file.
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    sys.modules.pop("app", None)

    with pytest.raises(ValueError):
        importlib.import_module("app")

    # Restore a valid module state for any subsequently collected tests.
    sys.modules.pop("app", None)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    importlib.import_module("app")
