"""Verify terminal plugin selection and existing lifecycle transaction boundaries."""

# Author: Clive Bostock
# Date: 2026-11-15
# Description: Exercises source isolation, confirmation, reruns and installation/removal results.
# Codex-assisted generated/modified.
# Codex SDK reviewability guardrails followed.

from __future__ import annotations

import io
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from model.plugin_execution_lock import PluginExecutionLock
from model.plugin_install_wizard import build_plan, discover_candidates
from model.plugin_installer import PluginInstaller
from model.plugin_package import PluginPackageBuilder
from view.plugin_install_wizard import PluginInstallWizard
from test_plugin_installer import (
    _write_source_plugin,
    _Registry,
    _DatabaseDeployer,
    _DependencyInstaller,
    _CommandDependencyChecker,
)
import test_plugin_removal_foundations as removal_fixtures


class Terminal(io.StringIO):
    """Represent an interactive terminal for deterministic navigation tests."""

    def isatty(self) -> bool:
        """Identify this fixture as a terminal."""
        return True


def wizard(root: Path, script: str, *, registry=None, installer=None):
    """Build an isolated wizard and expose its output and lifecycle spy."""
    output = Terminal()
    registry = registry if registry is not None else _Registry()
    installer = installer if installer is not None else MagicMock()
    instance = PluginInstallWizard(
        root,
        registry=registry,
        installer_factory=installer,
        input_stream=Terminal(script),
        output_stream=output,
    )
    return instance, output, installer


def test_discovery_keeps_valid_sources_without_importing_plugin(tmp_path):
    source = _write_source_plugin(tmp_path, "alpha")
    (source / "plugin.py").write_text(
        "raise RuntimeError('must never import during preview')\nclass AlphaPlugin: pass\n"
    )
    (tmp_path / "plugins/broken.json").write_text("{")
    candidates, errors = discover_candidates(tmp_path / "plugins", packaged=False)
    assert [item.manifest.plugin_id for item in candidates] == ["alpha"]
    assert "broken.json" in errors[0]
    assert not (tmp_path / "var").exists()


def test_package_only_does_not_fall_back_to_repository(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    directory = tmp_path / "package drop with spaces"
    directory.mkdir()
    instance, output, installer = wizard(tmp_path, "q\n")
    assert instance.run(directory) == 0
    assert "No valid plugins" in output.getvalue()
    assert "[ ] Alpha" not in output.getvalue()
    installer.assert_not_called()


def test_archive_discovery_rejects_unsafe_and_duplicate_inputs(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    directory = tmp_path / "packages"
    package = PluginPackageBuilder().package(tmp_path / "plugins/alpha", directory)
    shutil.copyfile(package, directory / "duplicate.tar.gz")
    (directory / "bad.tar.gz").write_bytes(b"invalid archive")
    candidates, errors = discover_candidates(directory, packaged=True)
    assert candidates == []
    assert any("Duplicate plugin ID" in error for error in errors)
    assert any("bad.tar.gz" in error for error in errors)


def test_archive_path_traversal_is_reported_and_never_extracted(tmp_path):
    import tarfile

    directory = tmp_path / "packages"
    directory.mkdir()
    with tarfile.open(directory / "unsafe.tar.gz", "w:gz") as archive:
        member = tarfile.TarInfo("../escaped")
        member.size = 1
        archive.addfile(member, io.BytesIO(b"x"))
    candidates, errors = discover_candidates(directory, packaged=True)
    assert not candidates and errors
    assert not (tmp_path / "escaped").exists()


@pytest.mark.parametrize(
    "script",
    [
        "q\n",
        "1\n1\na\nn\nr\nq\n",
        "1\n1\n1\nr\n\nq\n",
        "1\n1\na\nb\nq\n",
        "1\n1\na\nr\nq\n",
    ],
)
def test_navigation_and_default_no_create_no_managed_files(tmp_path, script):
    _write_source_plugin(tmp_path, "alpha")
    instance, _, installer = wizard(tmp_path, script)
    assert instance.run() == 0
    installer.assert_not_called()
    assert not (tmp_path / "var").exists()


def test_registry_failure_is_not_interpreted_as_empty_installation(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    registry = MagicMock()
    registry.list_all.side_effect = RuntimeError("Registry is unavailable")
    instance, output, installer = wizard(tmp_path, "1\n1\na\nr\ny\n", registry=registry)
    assert instance.run() == 1
    assert "Registry is unavailable" in output.getvalue()
    installer.assert_not_called()
    assert not (tmp_path / "var").exists()


@pytest.mark.parametrize(
    "row,action",
    [
        (
            {"plugin_version": "2.0", "enabled": "Y", "install_status": "success"},
            "skip",
        ),
        (
            {"plugin_version": "0.9", "enabled": "Y", "install_status": "success"},
            "upgrade",
        ),
        (
            {
                "plugin_version": "1.0",
                "enabled": "N",
                "install_status": "configuration_failed",
            },
            "repair",
        ),
        (
            {"plugin_version": "garbage", "enabled": "Y", "install_status": "success"},
            "blocked",
        ),
        (
            {"plugin_version": "1", "enabled": "?", "install_status": "success"},
            "blocked",
        ),
        (
            {"plugin_version": "1", "enabled": "Y", "install_status": "unknown"},
            "blocked",
        ),
        (
            {
                "plugin_version": "1",
                "enabled": "Y",
                "install_status": "success",
                "removal_id": "active",
            },
            "blocked",
        ),
    ],
)
def test_plan_uses_registry_truth_and_refuses_unsafe_states(tmp_path, row, action):
    _write_source_plugin(tmp_path, "alpha")
    candidates, _ = discover_candidates(tmp_path / "plugins", packaged=False)
    assert build_plan(candidates, [{"plugin_id": "alpha", **row}])[0].action == action


def test_current_disabled_plugin_is_skipped_without_enabling(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    candidates, _ = discover_candidates(tmp_path / "plugins", packaged=False)
    row = {
        "plugin_id": "alpha",
        "plugin_version": "1",
        "enabled": "N",
        "install_status": "success",
    }
    with patch(
        "model.plugin_install_wizard.inspect_registered_plugin_artifact",
        return_value=SimpleNamespace(ok=True, code="present"),
    ):
        plan = build_plan(candidates, [row])
    assert plan[0].action == "skip"
    assert "disabled" in plan[0].state


def test_content_change_after_review_requires_new_confirmation(tmp_path):
    source = _write_source_plugin(tmp_path, "alpha")
    instance, output, installer = wizard(tmp_path, "1\n1\na\nr\ny\nq\n")
    original_ask = instance._ask

    def ask(prompt):
        answer = original_ask(prompt)
        if prompt.startswith("Install these"):
            (source / "plugin.py").write_text("class AlphaPlugin: pass\n# changed\n")
        return answer

    instance._ask = ask
    assert instance.run() == 0
    assert "Source content changed" in output.getvalue()
    installer.assert_not_called()


def test_concurrent_upgrade_becomes_skip_under_lock(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    registry = MagicMock()
    registry.list_all.side_effect = [
        [],
        [
            {
                "plugin_id": "alpha",
                "plugin_version": "2",
                "enabled": "Y",
                "install_status": "success",
            }
        ],
    ]
    instance, output, installer = wizard(tmp_path, "1\n1\na\nc\ny\n", registry=registry)
    assert instance.run() == 0
    installer.return_value.install_source.assert_not_called()
    assert "SKIPPED" in output.getvalue()


def test_lock_refusal_never_runs_installer(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    instance, output, installer = wizard(tmp_path, "1\n1\na\nc\ny\n")
    with PluginExecutionLock(tmp_path):
        assert instance.run() == 1
    installer.assert_not_called()
    assert "maintenance is active" in output.getvalue()


def test_partial_failure_retries_only_failed_plugins_after_fresh_yes(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    _write_source_plugin(tmp_path, "bravo")
    factory = MagicMock()
    factory.return_value.install_source.side_effect = [
        SimpleNamespace(version="1", status="success", message="ready", warnings=()),
        SimpleNamespace(
            version="1",
            status="configuration_failed",
            message="configure bravo",
            warnings=(),
        ),
        SimpleNamespace(version="1", status="success", message="ready", warnings=()),
    ]
    instance, output, _ = wizard(
        tmp_path, "1\n1\na\nc\ny\nretry\ny\n", installer=factory
    )
    assert instance.run() == 0
    sources = [
        call.args[0].name for call in factory.return_value.install_source.call_args_list
    ]
    assert sources == ["alpha", "bravo", "bravo"]
    assert output.getvalue().count("Install these plugins?") == 2
    assert instance.results == {"alpha": "SUCCESS", "bravo": "SUCCESS"}


def test_real_installer_results_agree_with_registry_and_rerun_skips(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    registry = _Registry()

    def factory(**kwargs):
        return PluginInstaller(
            **kwargs,
            registry=registry,
            config_root=tmp_path / "config",
            dependency_installer=_DependencyInstaller(),
            command_dependency_checker=_CommandDependencyChecker(),
            database_deployer=_DatabaseDeployer(),
        )

    instance, output, _ = wizard(
        tmp_path, "1\n1\na\nc\ny\n", registry=registry, installer=factory
    )
    assert instance.run() == 0, output.getvalue()
    row = registry.rows["alpha"]
    assert row["install_status"] == "success"
    assert row["enabled"] is True
    # The Oracle adapter represents the boolean bind as Y/N on subsequent SELECTs.
    row["enabled"] = "Y"
    assert Path(row["installed_path"]).is_dir()
    second, out, spy = wizard(tmp_path, "1\n1\na\nc\nq\n", registry=registry)
    assert second.run() == 0
    spy.assert_not_called()
    assert "already installed" in out.getvalue()


@pytest.mark.parametrize("phrase", ["", "yes", "REMOVE other KEEP SCHEMAS"])
def test_installed_only_uninstall_cancel_has_no_mutations(tmp_path, phrase):
    registry = MagicMock()
    registry.list_all.return_value = [
        {
            "plugin_id": "alpha",
            "plugin_name": "Alpha",
            "plugin_version": "1",
            "enabled": "N",
            "install_status": "failed",
        }
    ]
    factory = MagicMock()
    factory.return_value.preview_removal.return_value = SimpleNamespace(
        inventory={"database": {"schemas": []}}
    )
    instance, output, _ = wizard(
        tmp_path, f"2\n1\n\n{phrase}\nb\nq\n", registry=registry, installer=factory
    )
    assert instance.run() == 0
    assert "artifact missing_installed_path" in output.getvalue()
    factory.return_value.remove.assert_not_called()
    assert not (tmp_path / "var").exists()


def test_wizard_real_remove_preserves_developer_sources_and_registry_agrees():
    fixture = removal_fixtures.PluginRemovalOrchestrationTests()
    fixture.setUp()
    try:
        fixture.registry.list_all.side_effect = lambda: (
            [dict(fixture.row)] if fixture.row else []
        )
        factory = MagicMock(return_value=fixture.installer)
        instance, output, _ = wizard(
            fixture.root,
            "2\n1\n\nREMOVE alpha KEEP SCHEMAS\nq\n",
            registry=fixture.registry,
            installer=factory,
        )
        assert instance.run() == 0, output.getvalue()
        assert fixture.row is None
        assert instance.results["alpha"] == "REMOVED"
        assert (fixture.root / "plugins/alpha/retained.txt").is_file()
        assert fixture.operations[0]["schema_disposition"] == "KEEP"
    finally:
        fixture.doCleanups()


def test_non_tty_rejected_without_registry_read_or_mutation(tmp_path):
    registry = MagicMock()
    instance, _, installer = wizard(tmp_path, "", registry=registry)
    instance.input = io.StringIO("")
    assert instance.run() == 2
    registry.list_all.assert_not_called()
    installer.assert_not_called()


def test_before_each_install_detects_changes_from_previous_install(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    second = _write_source_plugin(tmp_path, "bravo")
    factory = MagicMock()

    def install(source):
        (second / "plugin.py").write_text(
            "class AlphaPlugin: pass\n# edited while alpha installed\n"
        )
        return SimpleNamespace(
            version="1", status="success", message="ready", warnings=()
        )

    factory.return_value.install_source.side_effect = install
    instance, output, _ = wizard(tmp_path, "1\n1\na\nc\ny\n\n", installer=factory)
    assert instance.run() == 1
    assert factory.return_value.install_source.call_count == 1
    assert instance.results == {"alpha": "SUCCESS", "bravo": "FAILED"}
    assert "Source content changed" in output.getvalue()


def test_interruption_preserves_completed_results_and_releases_lock(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    _write_source_plugin(tmp_path, "bravo")
    factory = MagicMock()
    factory.return_value.install_source.side_effect = [
        SimpleNamespace(version="1", status="success", message="ready", warnings=()),
        KeyboardInterrupt(),
    ]
    instance, output, _ = wizard(tmp_path, "1\n1\na\nc\ny\n", installer=factory)
    assert instance.run() == 130
    assert instance.results == {"alpha": "SUCCESS"}
    assert "alpha | SUCCESS" in output.getvalue()
    with PluginExecutionLock(tmp_path, exclusive=True):
        pass


def test_discovery_permission_errors_are_actionable(tmp_path):
    with patch.object(Path, "iterdir", side_effect=PermissionError("denied")):
        candidates, errors = discover_candidates(tmp_path, packaged=True)
    assert candidates == []
    assert "Unable to read plugin directory" in errors[0]


def test_package_path_with_spaces_and_source_back_switch(tmp_path):
    source = _write_source_plugin(tmp_path, "alpha")
    directory = tmp_path / "package drop"
    PluginPackageBuilder().package(source, directory)
    instance, output, installer = wizard(tmp_path, f"1\n2\n{directory}\nb\n1\n1\nq\n")
    assert instance.run() == 0
    assert str(directory) in output.getvalue()
    assert str(tmp_path / "plugins") in output.getvalue()
    installer.assert_not_called()


def test_removal_scope_change_is_rejected_before_existing_installer_writes():
    fixture = removal_fixtures.PluginRemovalOrchestrationTests()
    fixture.setUp()
    try:
        preview = fixture.installer.preview_removal("alpha", keep_schema=True)
        assert not (fixture.root / "var/plugins/execution.lock").exists()
        fixture.runner.schema_removal_inventory.return_value = {
            **fixture.runner.schema_removal_inventory.return_value,
            "database_identity": "different:pdb",
        }
        with pytest.raises(Exception, match="not confirmed"):
            fixture.installer.remove(
                "alpha",
                keep_schema=True,
                confirmed_by="operator",
                confirm=lambda inventory: inventory == preview.inventory,
            )
        fixture.registry.begin_removal.assert_not_called()
        fixture.vault.delete_plugin.assert_not_called()
    finally:
        fixture.doCleanups()


def test_wizard_drop_requires_exact_destructive_phrase(tmp_path):
    registry = MagicMock()
    row = {
        "plugin_id": "alpha",
        "plugin_name": "Alpha",
        "plugin_version": "1",
        "enabled": "Y",
        "install_status": "success",
    }
    registry.list_all.side_effect = [[row], []]
    factory = MagicMock()
    factory.return_value.preview_removal.return_value = SimpleNamespace(
        inventory={"database": {"schemas": [{"present": 1, "schema_name": "ALPHA"}]}}
    )
    factory.return_value.remove.return_value = SimpleNamespace(
        status="removed", message="done"
    )
    instance, output, _ = wizard(
        tmp_path,
        "2\n1\n2\nREMOVE alpha AND DROP SCHEMAS\nq\n",
        registry=registry,
        installer=factory,
    )
    assert instance.run() == 0
    assert factory.return_value.remove.call_args.kwargs["keep_schema"] is False
    assert "AND DROP SCHEMAS" in output.getvalue()


def test_partial_removal_resume_retains_original_disposition_and_confirmation():
    fixture = removal_fixtures.PluginRemovalOrchestrationTests()
    fixture.setUp()
    try:
        fixture.runner.clean_up_schemas.side_effect = RuntimeError(
            "temporary unavailable"
        )
        with pytest.raises(Exception):
            fixture.installer.remove(
                "alpha",
                keep_schema=False,
                confirmed_by="operator",
                confirm=lambda _: True,
            )
        assert fixture.row["removal_id"]
        fixture.runner.clean_up_schemas.side_effect = None
        fixture.registry.list_all.side_effect = lambda: (
            [dict(fixture.row)] if fixture.row else []
        )
        instance, output, _ = wizard(
            fixture.root,
            "2\n1\nREMOVE alpha\nq\n",
            registry=fixture.registry,
            installer=MagicMock(return_value=fixture.installer),
        )
        assert instance.run() == 0, output.getvalue()
        assert fixture.operations[0]["schema_disposition"] == "DROP"
        assert "schema disposition remains DROP" in output.getvalue()
        assert fixture.row is None
    finally:
        fixture.doCleanups()


def test_resume_callback_refuses_changed_scope_without_advancing_cleanup():
    fixture = removal_fixtures.PluginRemovalOrchestrationTests()
    fixture.setUp()
    try:
        fixture.runner.clean_up_schemas.side_effect = RuntimeError(
            "temporary unavailable"
        )
        with pytest.raises(Exception):
            fixture.installer.remove(
                "alpha",
                keep_schema=True,
                confirmed_by="operator",
                confirm=lambda _: True,
            )
        calls = fixture.runner.clean_up_schemas.call_count
        with pytest.raises(Exception, match="scope changed"):
            fixture.installer.remove(
                "alpha",
                keep_schema=True,
                confirmed_by="operator",
                confirm=lambda _: False,
            )
        assert fixture.runner.clean_up_schemas.call_count == calls
    finally:
        fixture.doCleanups()


def test_default_repository_is_checkout_root_from_unrelated_cwd(tmp_path, monkeypatch):
    _write_source_plugin(tmp_path, "alpha")
    elsewhere = tmp_path / "unrelated"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    instance, output, installer = wizard(tmp_path, "1\n\nq\n")
    assert instance.run() == 0
    assert "Alpha (alpha) 1.0.0" in output.getvalue()
    installer.assert_not_called()


def test_valid_package_directory_executes_only_selected_archive(tmp_path):
    source = _write_source_plugin(tmp_path, "alpha")
    directory = tmp_path / "package drop with spaces"
    package = PluginPackageBuilder().package(source, directory)
    factory = MagicMock()
    factory.return_value.install_archive.return_value = SimpleNamespace(
        version="1", status="success", message="ready", warnings=()
    )
    instance, output, _ = wizard(tmp_path, "a\nc\ny\n", installer=factory)
    assert instance.run(directory) == 0, output.getvalue()
    factory.return_value.install_archive.assert_called_once_with(package)
    factory.return_value.install_source.assert_not_called()


def test_registered_manifest_corruption_blocks_equal_version_repair(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    candidates, _ = discover_candidates(tmp_path / "plugins", packaged=False)
    row = {
        "plugin_id": "alpha",
        "plugin_version": "1",
        "enabled": "Y",
        "install_status": "success",
    }
    with patch(
        "model.plugin_install_wizard.inspect_registered_plugin_artifact",
        return_value=SimpleNamespace(
            ok=False,
            code="manifest_hash_mismatch",
            message="Tampered registered manifest",
        ),
    ):
        assert build_plan(candidates, [row])[0].action == "blocked"


def test_all_skipped_review_reports_summary_without_confirmation(tmp_path):
    _write_source_plugin(tmp_path, "alpha")
    registry = _Registry()
    registry.rows["alpha"] = {
        "plugin_id": "alpha",
        "plugin_version": "2",
        "enabled": "Y",
        "install_status": "success",
    }
    instance, output, installer = wizard(tmp_path, "1\n1\na\nc\nq\n", registry=registry)
    assert instance.run() == 0
    assert "alpha | SKIPPED" in output.getvalue()
    assert "Skipped: 1" in output.getvalue()
    assert "Install these plugins?" not in output.getvalue()
    installer.assert_not_called()


def test_newer_skip_does_not_erase_prior_failed_result_without_health_verification(
    tmp_path,
):
    _write_source_plugin(tmp_path, "alpha")
    registry = _Registry()
    registry.rows["alpha"] = {
        "plugin_id": "alpha",
        "plugin_version": "2",
        "enabled": "N",
        "install_status": "configuration_failed",
    }
    instance, _, installer = wizard(tmp_path, "1\n1\na\nc\nq\n", registry=registry)
    instance.results["alpha"] = "FAILED"
    assert instance.run() == 1
    assert instance.results["alpha"] == "FAILED"
    installer.assert_not_called()
