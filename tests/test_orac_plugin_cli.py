"""Tests for the Orac plugin command-line interface."""

# Author: Clive Bostock
# Date: 28-Jun-2026
# Description: Verifies narrow foreground service-runner command behaviour.

from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))


def _load_orac_plugin_module():
    spec = importlib.util.spec_from_file_location(
        "orac_plugin_cli",
        PROJECT_ROOT / "src" / "controller" / "orac-plugin.py",
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class PluginRemovalCliTests(unittest.TestCase):
    """Confirmation must identify the plugin before any destructive request."""

    def setUp(self) -> None:
        self.cli = _load_orac_plugin_module()
        self.inventory = {
            "plugin_id": "alpha",
            "plugin_version": "1.0",
            "database": {
                "database_identity": "db:pdb",
                "schemas": [
                    {"schema_name": "ORAC_ALPHA", "present": 1},
                ],
            },
            "schema_disposition": "DROP",
            "apex": [],
            "directories": [],
        }

    def test_noninteractive_schema_drop_needs_both_acknowledgements(self) -> None:
        for flags, allowed in (
            ([], False),
            (["--yes"], False),
            (["--yes", "--confirm-schema-drop", "alpha"], True),
        ):
            with self.subTest(flags=flags):
                args = self.cli.build_parser().parse_args(["remove", "alpha", *flags])
                with patch.object(self.cli.sys.stdin, "isatty", return_value=False):
                    if allowed:
                        self.assertTrue(
                            self.cli._confirm_plugin_removal(args, self.inventory)
                        )
                    else:
                        with self.assertRaises(self.cli.PluginRemovalConfirmationError):
                            self.cli._confirm_plugin_removal(args, self.inventory)

    def test_keep_and_schema_less_confirmation_does_not_require_drop_ack(self) -> None:
        keep = self.cli.build_parser().parse_args(
            ["remove", "alpha", "--keep-schema", "--yes"]
        )
        self.assertTrue(self.cli._confirm_plugin_removal(keep, self.inventory))
        self.inventory["database"]["schemas"] = []
        plain = self.cli.build_parser().parse_args(["remove", "alpha", "--yes"])
        self.assertTrue(self.cli._confirm_plugin_removal(plain, self.inventory))

    def test_interactive_phrase_names_plugin_and_schema_destruction(self) -> None:
        args = self.cli.build_parser().parse_args(["remove", "alpha"])
        with (
            patch.object(self.cli.sys.stdin, "isatty", return_value=True),
            patch(
                "builtins.input", return_value="REMOVE alpha AND DROP SCHEMAS"
            ) as prompt,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(self.cli._confirm_plugin_removal(args, self.inventory))
            self.assertIn("REMOVE alpha AND DROP SCHEMAS", prompt.call_args.args[0])

    def test_invalid_schema_confirmation_arguments_exit_two_before_installer(
        self,
    ) -> None:
        for arguments in (
            ["--confirm-schema-drop", "other"],
            ["--keep-schema", "--confirm-schema-drop", "alpha"],
        ):
            with (
                self.subTest(arguments=arguments),
                patch.object(self.cli, "PluginInstaller") as installer,
                contextlib.redirect_stderr(io.StringIO()),
            ):
                with self.assertRaises(SystemExit) as error:
                    self.cli.main(["remove", "alpha", *arguments])
                self.assertEqual(error.exception.code, 2)
                installer.assert_not_called()

    def test_missing_confirmation_returns_two(self) -> None:
        with (
            patch.object(self.cli, "PluginInstaller") as installer,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            installer.return_value.remove.side_effect = (
                self.cli.PluginRemovalConfirmationError("declined")
            )
            self.assertEqual(self.cli.main(["remove", "alpha"]), 2)

    def test_installed_listing_and_source_inventory_are_explicit(self) -> None:
        parser = self.cli.build_parser()
        self.assertFalse(parser.parse_args(["list"]).source_packages)
        self.assertTrue(
            parser.parse_args(["list", "--source-packages"]).source_packages
        )
        self.assertTrue(
            parser.parse_args(["remove", "alpha", "--dry-run", "--json"]).dry_run
        )
        self.assertEqual(
            parser.parse_args(["history", "alpha", "--json"]).command, "history"
        )


class _Registry:
    def __init__(self, manifests):
        self._manifests = manifests

    def enabled_manifests(self):
        return list(self._manifests)

    def enabled_manifest(self, plugin_id):
        for manifest in self._manifests:
            if manifest.plugin_id == plugin_id:
                return manifest
        return None


class _TargetedRegistry:
    def __init__(self, manifest):
        self.manifest = manifest

    def enabled_manifest(self, plugin_id):
        return self.manifest if self.manifest.plugin_id == plugin_id else None

    def enabled_manifests(self):
        raise AssertionError("service run should not scan unrelated plugins")


class _LifecycleStore:
    def __init__(self) -> None:
        self.policy_updates: list[tuple[str, str, str]] = []

    def list_services(self):
        return [
            SimpleNamespace(
                service_id="drop_box:scanner",
                plugin_id="drop_box",
                service_code="scanner",
                effective_policy="manual",
                current_state="registered",
                owner_id="owner",
                lease_token="token",
                lease_expires_on="2026-07-02T12:01:00",
                lease_active_yn="Y",
                last_started_on="2026-07-02T12:00:00",
                last_heartbeat_on="2026-07-02T12:00:30",
                last_tick_on="2026-07-02T12:00:40",
                last_error_message=None,
                row_version=1,
            )
        ]

    def get_service(self, plugin_id, service_code):
        return self.list_services()[0]

    def set_service_policy(self, *, plugin_id, service_code, policy):
        self.policy_updates.append((plugin_id, service_code, policy))
        row = self.get_service(plugin_id, service_code)
        row.effective_policy = policy
        row.row_version = 2
        return row


class _ServiceManager:
    def __init__(self) -> None:
        self.registered = []
        self.started: list[tuple[str, str | None]] = []
        self.stopped: list[tuple[str, str | None]] = []
        self._state = "discovered"
        self._service_ids: tuple[str, ...] | None = None

    def register_manifests(self, manifests):
        self.registered = list(manifests)
        return self.status()

    def service_ids(self):
        if self._service_ids is not None:
            return self._service_ids
        return tuple(manifest.plugin_id for manifest in self.registered)

    def start(self, plugin_id, service_code=None):
        self.started.append((plugin_id, service_code))
        self._state = "running"
        return True

    def stop(self, plugin_id, service_code=None):
        self.stopped.append((plugin_id, service_code))
        self._state = "stopped"
        return True

    def status(self):
        return {
            "registered": len(self.registered),
            "services": {
                service_id: {
                    "plugin_id": manifest.plugin_id,
                    "service_code": (
                        service_id.split(":", 1)[1] if ":" in service_id else "default"
                    ),
                    "policy": "manual",
                    "state": self._state,
                    "tick_count": 1,
                    "last_error": None,
                }
                for manifest in self.registered
                for service_id in self.service_ids()
                if service_id == manifest.plugin_id
                or service_id.startswith(f"{manifest.plugin_id}:")
            },
        }


class OracPluginCliTests(unittest.TestCase):
    """Verify foreground plugin service command semantics."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the hyphenated CLI module once for this test class."""
        cls.cli = _load_orac_plugin_module()

    def test_wizard_dispatches_before_installer_and_maintenance_lock(self) -> None:
        """Interactive preview must not enter the mutating generic CLI setup."""
        directory = Path("/tmp/plugin packages")
        for arguments, expected_directory in (
            (["wizard"], None),
            (["wizard", "--directory", str(directory)], directory),
        ):
            with (
                self.subTest(arguments=arguments),
                patch("view.plugin_install_wizard.PluginInstallWizard") as wizard,
                patch.object(self.cli, "PluginExecutionLock") as lock,
                patch.object(self.cli, "PluginInstaller") as installer,
            ):
                wizard.return_value.run.return_value = 130
                self.assertEqual(self.cli.main(arguments), 130)
                wizard.assert_called_once_with(PROJECT_ROOT)
                wizard.return_value.run.assert_called_once_with(expected_directory)
                lock.assert_not_called()
                installer.assert_not_called()

    def test_wizard_rejects_noninteractive_input_before_registry_access(self) -> None:
        """A piped invocation cannot create an installer or read registry state."""
        with (
            patch.object(self.cli.sys.stdin, "isatty", return_value=False),
            patch("view.plugin_install_wizard.PluginRegistryStore") as registry,
            patch.object(self.cli, "PluginExecutionLock") as lock,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(self.cli.main(["wizard"]), 2)
            registry.return_value.list_all.assert_not_called()
            lock.assert_not_called()

    def test_parser_supports_service_run_duration_without_changing_status(self) -> None:
        parser = self.cli.build_parser()

        service_args = parser.parse_args(
            ["service", "run", "drop_box", "--duration-seconds", "90"]
        )
        status_args = parser.parse_args(["status", "drop_box"])

        self.assertEqual(service_args.command, "service")
        self.assertEqual(service_args.service_command, "run")
        self.assertEqual(service_args.plugin_id, "drop_box")
        self.assertIsNone(service_args.service_code)
        self.assertEqual(service_args.duration_seconds, 90)
        self.assertEqual(status_args.command, "status")
        self.assertEqual(status_args.plugin_id, "drop_box")

    def test_parser_supports_service_status_surface(self) -> None:
        parser = self.cli.build_parser()

        args = parser.parse_args(["service", "status", "drop_box", "scanner"])

        self.assertEqual(args.command, "service")
        self.assertEqual(args.service_command, "status")
        self.assertEqual(args.plugin_id, "drop_box")
        self.assertEqual(args.service_code, "scanner")

        health_args = parser.parse_args(
            ["service", "status", "drop_box", "scanner", "--require-running"]
        )
        self.assertTrue(health_args.require_running)

    def test_parser_supports_service_policy_surface(self) -> None:
        parser = self.cli.build_parser()

        args = parser.parse_args(["service", "policy", "drop_box", "scanner", "auto"])

        self.assertEqual(args.command, "service")
        self.assertEqual(args.service_command, "policy")
        self.assertEqual(args.plugin_id, "drop_box")
        self.assertEqual(args.service_code, "scanner")
        self.assertEqual(args.policy, "auto")

    def test_parser_rejects_invalid_service_policy(self) -> None:
        parser = self.cli.build_parser()

        with self.assertRaises(SystemExit):
            parser.parse_args(["service", "policy", "drop_box", "scanner", "always"])

    def test_parser_supports_plugin_inventory_list_json(self) -> None:
        parser = self.cli.build_parser()

        args = parser.parse_args(["list", "--json"])

        self.assertEqual(args.command, "list")
        self.assertTrue(args.json)

    def test_plugin_inventory_table_marks_installed_and_unpacked(self) -> None:
        table = self.cli._format_plugin_inventory(
            [
                {
                    "plugin_id": "alpha",
                    "name": "Alpha",
                    "installed": True,
                    "unpacked": True,
                    "installed_version": "1.0.0",
                    "unpacked_version": "1.0.0",
                    "enabled": True,
                    "installed_artifact_status": "present",
                    "install_status": "success",
                    "readiness_status": "success",
                    "error": None,
                },
                {
                    "plugin_id": "beta",
                    "name": "Beta",
                    "installed": False,
                    "unpacked": True,
                    "installed_version": None,
                    "unpacked_version": "1.0.0",
                    "enabled": True,
                    "installed_artifact_status": None,
                    "install_status": "not_installed",
                    "readiness_status": None,
                    "error": None,
                },
            ]
        )

        self.assertIn("PLUGIN", table)
        self.assertIn("ARTIFACT", table)
        self.assertIn("alpha", table)
        self.assertIn("beta", table)
        self.assertIn("not_installed", table)

    def test_plugin_inventory_table_reports_installed_artifact_errors(self) -> None:
        table = self.cli._format_plugin_inventory(
            [
                {
                    "plugin_id": "drop_box",
                    "name": "Drop Box",
                    "installed": False,
                    "unpacked": True,
                    "installed_artifact_status": "missing_installed_files",
                    "installed_artifact_error": (
                        "Registered plugin files are missing for 'drop_box'."
                    ),
                    "installed_version": "1.0.0",
                    "unpacked_version": "1.0.0",
                    "enabled": True,
                    "install_status": "success",
                    "readiness_status": "success",
                    "error": None,
                },
            ]
        )

        self.assertIn("missing_installed_files", table)
        self.assertIn("Inventory error: drop_box", table)

    def test_plugin_inventory_table_shows_installed_and_unpacked_versions(self) -> None:
        table = self.cli._format_plugin_inventory(
            [
                {
                    "plugin_id": "alpha",
                    "name": "Alpha",
                    "installed": True,
                    "unpacked": True,
                    "installed_version": "1.0.0",
                    "unpacked_version": "1.1.0",
                    "enabled": True,
                    "install_status": "success",
                    "readiness_status": "success",
                    "error": None,
                },
            ]
        )

        self.assertIn("INSTALLED_VERSION", table)
        self.assertIn("UNPACKED_VERSION", table)
        self.assertIn("1.0.0", table)
        self.assertIn("1.1.0", table)

    def test_service_status_surface_includes_lease_and_timestamps(self) -> None:
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            status = self.cli.show_plugin_service_status(
                lifecycle_store=_LifecycleStore(),
            )

        self.assertEqual(status, 0)
        payload = output.getvalue()
        for token in (
            "drop_box:scanner",
            "effective_policy",
            "current_state",
            "owner_id",
            "lease_token",
            "lease_expires_on",
            "last_started_on",
            "last_heartbeat_on",
            "last_tick_on",
            "last_error_message",
        ):
            self.assertIn(token, payload)

    def test_service_status_require_running_health_results(self) -> None:
        scenarios = (
            ("running", "Y", True, 0),
            ("stopped", "Y", True, 1),
            ("running", "N", True, 1),
            ("running", "Y", False, 1),
        )
        for state, lease_active, present, expected in scenarios:
            store = _LifecycleStore()
            rows = store.list_services()
            rows[0].current_state = state
            rows[0].lease_active_yn = lease_active
            if not present:
                rows = []
            store.list_services = lambda rows=rows: rows

            with self.subTest(
                state=state,
                lease_active=lease_active,
                present=present,
            ):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    status = self.cli.show_plugin_service_status(
                        plugin_id="drop_box",
                        service_code="scanner",
                        require_running=True,
                        lifecycle_store=store,
                    )
                self.assertEqual(status, expected)
                self.assertTrue(output.getvalue().strip().startswith("["))

    def test_service_policy_updates_hide_row_version_input(self) -> None:
        output = io.StringIO()
        store = _LifecycleStore()

        with contextlib.redirect_stdout(output):
            status = self.cli.set_plugin_service_policy(
                plugin_id="drop_box",
                service_code="scanner",
                policy="auto",
                lifecycle_store=store,
            )

        self.assertEqual(status, 0)
        self.assertEqual(store.policy_updates, [("drop_box", "scanner", "auto")])
        payload = output.getvalue()
        self.assertIn('"effective_policy": "auto"', payload)
        self.assertIn('"row_version": 2', payload)

    def test_service_policy_function_rejects_invalid_policy(self) -> None:
        with self.assertRaisesRegex(ValueError, "policy must be one of"):
            self.cli.set_plugin_service_policy(
                plugin_id="drop_box",
                service_code="scanner",
                policy="always",
                lifecycle_store=_LifecycleStore(),
            )

    def test_service_run_starts_only_named_foreground_service(self) -> None:
        manifest = SimpleNamespace(plugin_id="drop_box", runtime_mode="service")
        other_manifest = SimpleNamespace(
            plugin_id="home_assistant", runtime_mode="service"
        )
        service_manager = _ServiceManager()

        status = self.cli.run_plugin_service(
            "drop_box",
            duration_seconds=0.01,
            registry_store=_Registry([manifest, other_manifest]),
            service_manager=service_manager,
        )

        self.assertEqual(status, 0)
        self.assertEqual(service_manager.registered, [manifest])
        self.assertEqual(service_manager.started, [("drop_box", "default")])
        self.assertEqual(service_manager.stopped, [("drop_box", "default")])

    def test_service_run_uses_targeted_registry_lookup(self) -> None:
        manifest = SimpleNamespace(plugin_id="home_assistant", runtime_mode="service")
        service_manager = _ServiceManager()

        status = self.cli.run_plugin_service(
            "home_assistant",
            duration_seconds=0.01,
            registry_store=_TargetedRegistry(manifest),
            service_manager=service_manager,
        )

        self.assertEqual(status, 0)
        self.assertEqual(service_manager.registered, [manifest])
        self.assertEqual(service_manager.started, [("home_assistant", "default")])

    def test_service_run_maps_drop_box_alias_to_scanner_service(self) -> None:
        manifest = SimpleNamespace(plugin_id="drop_box", runtime_mode="service")
        service_manager = _ServiceManager()
        service_manager._service_ids = ("drop_box:scanner",)

        status = self.cli.run_plugin_service(
            "drop_box",
            duration_seconds=0.01,
            registry_store=_Registry([manifest]),
            service_manager=service_manager,
        )

        self.assertEqual(status, 0)
        self.assertEqual(service_manager.started, [("drop_box", "scanner")])
        self.assertEqual(service_manager.stopped, [("drop_box", "scanner")])

    def test_service_run_rejects_non_positive_duration(self) -> None:
        with self.assertRaisesRegex(ValueError, "duration-seconds"):
            self.cli.run_plugin_service(
                "drop_box",
                duration_seconds=0,
                registry_store=_Registry([]),
                service_manager=_ServiceManager(),
            )


if __name__ == "__main__":
    unittest.main()
