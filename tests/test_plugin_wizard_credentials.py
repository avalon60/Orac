"""Verify wizard credential access never bootstraps persistent user state."""

# Author: Clive Bostock
# Date: 2026-11-15
# Description: Tests read-only credential access and compatible normal setup.

from pathlib import Path
import sys
from unittest.mock import patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from lib.user_security import UserSecurity  # noqa: E402
from model.plugin_registry import PluginRegistryError, PluginRegistryStore  # noqa: E402


def test_missing_read_only_credentials_do_not_create_directory(tmp_path: Path) -> None:
    """Missing credentials fail with guidance while the user home stays empty."""
    with patch("pathlib.Path.home", return_value=tmp_path):
        with pytest.raises(FileNotFoundError, match="configure.*connection"):
            UserSecurity("Orac", "dsn", create_missing=False)
    assert list(tmp_path.iterdir()) == []


def test_read_only_credentials_preserve_existing_file(tmp_path: Path) -> None:
    """Existing stored connection properties remain available without rewriting."""
    directory = tmp_path / ".Orac"
    directory.mkdir()
    credentials = directory / "dsn_credentials.ini"
    original = b"[orac]\nwallet_zip_path = example.zip\n"
    credentials.write_bytes(original)
    before = credentials.stat().st_mtime_ns
    with patch("pathlib.Path.home", return_value=tmp_path):
        security = UserSecurity("Orac", "dsn", create_missing=False)
        assert security.connection_property("orac", "wallet_zip_path") == "example.zip"
    assert credentials.read_bytes() == original
    assert credentials.stat().st_mtime_ns == before


def test_normal_credentials_keep_existing_bootstrap_behaviour(tmp_path: Path) -> None:
    """The default constructor still creates its credentials directory and file."""
    with patch("lib.user_security.os.path.expanduser", return_value=str(tmp_path)):
        security = UserSecurity("Orac", "dsn")
    assert security.user_config_file_path == tmp_path / ".Orac" / "dsn_credentials.ini"
    assert security.user_config_file_path.is_file()


def test_read_only_registry_failure_does_not_bootstrap_credentials(
    tmp_path: Path,
) -> None:
    """Registry access reports missing setup without changing the user's home."""
    registry = PluginRegistryStore(
        read_only_credentials=True, project_root=PROJECT_ROOT
    )
    with patch("pathlib.Path.home", return_value=tmp_path):
        with pytest.raises(PluginRegistryError):
            registry.list_all()
    assert list(tmp_path.iterdir()) == []
