"""Discover and review plugin installation candidates without executing plugins."""

# Author: Clive Bostock
# Date: 2026-11-15
# Description: Plans explicit terminal plugin installations using existing lifecycle APIs.
# Codex-assisted generated/modified.
# Codex SDK reviewability guardrails followed.

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from packaging.version import InvalidVersion, Version

from model.plugin_package import PluginPackageReader, source_package
from model.plugin_registry import inspect_registered_plugin_artifact
from model.plugin_routing.models import PluginManifest


@dataclass(frozen=True)
class InstallCandidate:
    """Describe one validated source and its content identity."""

    manifest: PluginManifest
    source: Path
    archive: bool
    fingerprint: str


@dataclass(frozen=True)
class InstallPlanItem:
    """Describe the action allowed by current registered installation state."""

    candidate: InstallCandidate
    state: str
    action: str
    reason: str
    current_verified: bool = False


def discover_candidates(
    directory: Path, *, packaged: bool
) -> tuple[list[InstallCandidate], list[str]]:
    """Read source metadata or safely inspect archives, retaining valid candidates.

    Args:
        directory: The single selected source root.
        packaged: Whether only distribution archives should be considered.

    Returns:
        Unambiguous candidates in stable order and individual discovery errors.
    """
    try:
        root = directory.expanduser().resolve()
        if not root.is_dir():
            return [], [f"Plugin directory does not exist: {root}"]
        # iterdir reports inaccessible directories instead of silently hiding them.
        paths = sorted(
            path
            for path in root.iterdir()
            if path.name.endswith(".tar.gz" if packaged else ".json")
        )
    except (OSError, RuntimeError) as exc:
        return [], [f"Unable to read plugin directory {directory}: {exc}"]
    candidates: list[InstallCandidate] = []
    errors: list[str] = []
    for path in paths:
        source = path if packaged else path.with_suffix("")
        try:
            candidates.append(read_candidate(source, archive=packaged))
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append(f"{path.name}: {exc}")
    ids = [item.manifest.plugin_id for item in candidates]
    duplicates = {plugin_id for plugin_id in ids if ids.count(plugin_id) > 1}
    for plugin_id in sorted(duplicates):
        errors.append(
            f"Duplicate plugin ID '{plugin_id}'; all ambiguous sources excluded."
        )
    return [
        item for item in candidates if item.manifest.plugin_id not in duplicates
    ], errors


def read_candidate(source: Path, *, archive: bool) -> InstallCandidate:
    """Validate one source through the existing package reader and hash its inputs."""
    source = source.expanduser().resolve()
    if archive:
        with TemporaryDirectory(prefix="orac-plugin-preview-") as temporary:
            package = PluginPackageReader().extract(source, Path(temporary))
    else:
        package = source_package(source)
    return InstallCandidate(package.manifest, source, archive, package.package_hash)


def build_plan(
    candidates: list[InstallCandidate], rows: list[dict[str, Any]]
) -> list[InstallPlanItem]:
    """Compare source versions with registry truth, refusing ambiguous state."""
    registry: dict[str, dict[str, Any]] = {}
    duplicates: set[str] = set()
    for registered in rows:
        plugin_id = str(registered.get("plugin_id") or "")
        if not plugin_id:
            raise ValueError("Plugin registry contains a row without a plugin ID.")
        if plugin_id in registry:
            duplicates.add(plugin_id)
        registry[plugin_id] = registered
    plan: list[InstallPlanItem] = []
    for candidate in candidates:
        manifest = candidate.manifest
        row = registry.get(manifest.plugin_id)
        state, action, reason = "not installed", "install", "New installation"
        current_verified = False
        try:
            offered = Version(manifest.version)
            if manifest.plugin_id in duplicates:
                raise ValueError(
                    "Duplicate registry rows require administrator diagnosis"
                )
            if row:
                current = Version(str(row.get("plugin_version") or ""))
                state = f"{current} ({'enabled' if row.get('enabled') == 'Y' else 'disabled'})"
                if row.get("enabled") not in {"Y", "N"}:
                    raise ValueError("Unknown registered enabled state")
                if row.get("install_status") not in {
                    "success",
                    "installing",
                    "failed",
                    "configuration_failed",
                    "secret_failed",
                    "dependency_failed",
                    "database_failed",
                    "readiness_failed",
                    "apex_failed",
                    "service_registration_failed",
                    "repository_install_failed",
                    "command_prerequisite_failed",
                }:
                    raise ValueError("Unknown registered installation state")
                if row.get("removal_id"):
                    raise ValueError("Removal is incomplete; resume removal first")
                if current > offered:
                    action, reason = (
                        "skip",
                        "A newer version is installed; downgrades are refused",
                    )
                elif current < offered:
                    action, reason = "upgrade", "Install the selected newer version"
                else:
                    artifact = inspect_registered_plugin_artifact(row)
                    if artifact.code in {"invalid_manifest", "manifest_hash_mismatch"}:
                        raise ValueError(artifact.message)
                    if row.get("install_status") == "success" and artifact.ok:
                        current_verified = True
                        action, reason = (
                            "skip",
                            "Current version already installed; enabled state preserved",
                        )
                    else:
                        action, reason = (
                            "repair",
                            "Retry failed or missing installation of the same version",
                        )
        except (InvalidVersion, ValueError) as exc:
            state, action, reason = "unverified", "blocked", str(exc)
        plan.append(InstallPlanItem(candidate, state, action, reason, current_verified))
    return plan
