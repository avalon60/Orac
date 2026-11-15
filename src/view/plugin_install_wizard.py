"""Provide the keyboard-driven post-core plugin installation terminal workflow."""

# Author: Clive Bostock
# Date: 2026-11-15
# Description: Runs explicit selection, review, confirmation and sequential installation.
# Codex-assisted generated/modified.
# Codex SDK reviewability guardrails followed.

from __future__ import annotations

from pathlib import Path
import sys
import getpass
import json
from typing import Any, Callable, TextIO

from model.plugin_execution_lock import PluginExecutionLock
from model.plugin_installer import PluginInstaller
from model.plugin_install_wizard import (
    InstallCandidate,
    build_plan,
    discover_candidates,
    read_candidate,
)
from model.plugin_registry import (
    PluginRegistryStore,
    inspect_registered_plugin_artifact,
    _default_session,
)
from model.plugin_service_lifecycle import PluginServiceLifecycleStore


class PluginInstallWizard:
    """Run an injectable terminal workflow with no persistent writes before Yes."""

    def __init__(
        self,
        project_root: Path,
        *,
        registry: Any = None,
        installer_factory: Callable[..., Any] = PluginInstaller,
        input_stream: TextIO | None = None,
        output_stream: TextIO | None = None,
    ) -> None:
        """Bind the checkout root, read-only registry and terminal streams."""
        self.root = project_root.resolve()
        self.registry = (
            registry
            if registry is not None
            else PluginRegistryStore(read_only_credentials=True, project_root=self.root)
        )
        self.installer_factory = installer_factory
        self.input = input_stream if input_stream is not None else sys.stdin
        self.output = output_stream if output_stream is not None else sys.stdout
        self.results: dict[str, str] = {}

    def _write(self, message: str) -> None:
        print(message, file=self.output, flush=True)

    def _ask(self, message: str) -> str:
        self._write(message)
        line = self.input.readline()
        if not line:
            raise EOFError
        return line.strip().lower()

    def run(self, directory: Path | None = None) -> int:
        """Run the wizard, returning standard completion, error or interrupt codes."""
        if not self.input.isatty() or not self.output.isatty():
            self._write(
                "The plugin wizard needs an interactive terminal. Use bin/orac-plugin.sh install for scripted installation."
            )
            return 2
        self._write("Orac Plugin Wizard — select, review and confirm each change")
        try:
            while True:
                if directory is None:
                    task = self._ask(
                        "Plugin wizard: [1] Install/upgrade (default), [2] Manage installed plugins, [q] Quit"
                    )
                    if task in {"q", "quit"}:
                        return self._exit_code()
                    if task == "2":
                        self._manage_installed()
                        continue
                    if task not in {"", "1"}:
                        continue
                if directory is not None:
                    packaged, source = True, directory
                    directory = None
                else:
                    choice = self._ask(
                        "Plugin source: [1] Repository plugins (default), [2] Packaged plugins, [q] Quit"
                    )
                    if choice in {"q", "quit"}:
                        return self._exit_code()
                    if choice in {"b", "back"}:
                        continue
                    if choice not in {"", "1", "2"}:
                        continue
                    packaged = choice == "2"
                    if packaged:
                        self._write(
                            "Package directory (back returns to source selection):"
                        )
                        raw = self.input.readline()
                        if not raw:
                            raise EOFError
                        if raw.strip().lower() == "back":
                            continue
                        source = Path(raw.strip()).expanduser()
                    else:
                        source = self.root / "plugins"
                candidates, errors = discover_candidates(source, packaged=packaged)
                self._write(f"Source: {source.expanduser().resolve()}")
                for error in errors:
                    self._write(f"Discovery error: {error}")
                if not candidates:
                    self._write(
                        "No valid plugins found. Choose another source or quit."
                    )
                    continue
                outcome = self._select(candidates)
                if outcome == "quit":
                    return self._exit_code()
        except EOFError:
            self._write("Input ended. No further changes requested.")
            return self._exit_code()
        except KeyboardInterrupt:
            self._write("Interrupted. Completed installation results are preserved.")
            self._summary()
            return 130
        except Exception as exc:
            self._write(f"Wizard stopped: {exc}")
            self._summary()
            return 1

    def _exit_code(self) -> int:
        self._summary()
        return 1 if "FAILED" in self.results.values() else 0

    def _summary(self) -> None:
        if not self.results:
            return
        self._write("Plugin | Result")
        for plugin_id, status in self.results.items():
            self._write(f"{plugin_id} | {status}")
        counts = {
            status: list(self.results.values()).count(status)
            for status in ("SUCCESS", "SKIPPED", "FAILED", "REMOVED")
        }
        self._write(
            f"Installed: {counts['SUCCESS']}; Skipped: {counts['SKIPPED']}; Failed: {counts['FAILED']}; Removed: {counts['REMOVED']}"
        )

    def _select(self, candidates: list[InstallCandidate]) -> str:
        selected: set[int] = set()
        while True:
            for index, candidate in enumerate(candidates, 1):
                mark = "x" if index in selected else " "
                m = candidate.manifest
                self._write(
                    f"{index}. [{mark}] {m.name} ({m.plugin_id}) {m.version} — {m.description}"
                )
            choice = self._ask(
                "Toggle numbers (spaces/commas); [A] All, [N] None, [R] Review, [C] Continue, [B] Back, [Q] Quit:"
            )
            if choice in {"q", "quit", "back", "b"}:
                return "back" if choice in {"back", "b"} else "quit"
            if choice in {"all", "a"}:
                selected = set(range(1, len(candidates) + 1))
            elif choice in {"none", "n"}:
                selected.clear()
            elif choice in {"review", "r", "c", "continue"}:
                if not selected:
                    self._write("Select at least one plugin first.")
                    continue
                chosen = [candidates[index - 1] for index in sorted(selected)]
                outcome = self._review(chosen)
                if outcome != "selection":
                    return outcome
            else:
                try:
                    indexes = {int(part) for part in choice.replace(",", " ").split()}
                    if not indexes or not indexes <= set(range(1, len(candidates) + 1)):
                        raise ValueError
                    selected.symmetric_difference_update(indexes)
                except ValueError:
                    self._write(
                        "Enter displayed plugin numbers or a navigation command."
                    )

    def _review(self, candidates: list[InstallCandidate]) -> str:
        while True:
            # A failed SELECT is never treated as an empty registry.
            plan = build_plan(candidates, self.registry.list_all())
            self._write("Review selected plugins:")
            for item in plan:
                m = item.candidate.manifest
                self._write(
                    f"  Schemas: {', '.join(schema.schema_name for schema in m.database_schemas) or 'none'}; bridge dependencies: {', '.join(dep for schema in m.database_schemas for dep in schema.bridge_api_dependencies) or 'none'}; APEX apps: {', '.join(app.alias for app in m.apex_apps) or 'none'}; configuration keys: {len(m.configuration_required)} required; secrets: {', '.join(m.secrets.key_names()) if m.secrets else 'none'}"
                )
                commands = [
                    f"{d.command} {d.version_specifier}" for d in m.command_dependencies
                ]
                self._write(
                    f"{m.plugin_id} | {m.name} | {m.version}\n  Source: {item.candidate.source}\n  Current: {item.state}\n  Dependencies: Python {', '.join(m.python_dependencies) or 'none'}; commands {', '.join(commands) or 'none'}; database {'required' if m.database_required else 'optional/not required'}\n  Core compatibility: no core version constraint declared; installer readiness checks apply\n  Action: {item.action} — {item.reason}"
                )
            actionable = [
                item for item in plan if item.action in {"install", "upgrade", "repair"}
            ]
            if any(item.action == "blocked" for item in plan):
                self._write(
                    "Resolve blocked state before installation. Returning to selection."
                )
                return "selection"
            if not actionable:
                for item in plan:
                    plugin_id = item.candidate.manifest.plugin_id
                    if self.results.get(
                        plugin_id
                    ) != "FAILED" or item.current_verified:
                        self.results[plugin_id] = "SKIPPED"
                self._write("Nothing needs installation. No changes made.")
                self._summary()
                return "selection"
            self._write(
                "Installation may update configuration, dependencies, database/APEX assets and plugin registration. Stop governed Orac runners first; leave Oracle running."
            )
            answer = self._ask(
                "Install these plugins? [y/N] (back returns to selection, quit exits)"
            )
            if answer in {"q", "quit"}:
                return "quit"
            if answer not in {"y", "yes"}:
                return "selection"
            failed: list[InstallCandidate] = []
            with PluginExecutionLock(self.root, exclusive=True):
                fresh = build_plan(candidates, self.registry.list_all())
                # Validate every selected input before starting any installation.
                for item in fresh:
                    current = read_candidate(
                        item.candidate.source, archive=item.candidate.archive
                    )
                    if current.fingerprint != item.candidate.fingerprint:
                        self._write(
                            "Source content changed after review. Choose and review the source again."
                        )
                        return "back"
                if any(item.action == "blocked" for item in fresh):
                    self._write(
                        "Registered state changed and is now blocked. Review again."
                    )
                    return "selection"
                if any(
                    (old.action != new.action or old.state != new.state)
                    and new.action != "skip"
                    for old, new in zip(plan, fresh)
                ):
                    self._write("Registered state changed after review. Review again.")
                    return "selection"
                installer = self.installer_factory(project_root=self.root)
                for item in fresh:
                    candidate = item.candidate
                    plugin_id = candidate.manifest.plugin_id
                    if item.action == "skip":
                        self._write(f"{plugin_id}: skipped — {item.reason}")
                        if self.results.get(
                            plugin_id
                        ) != "FAILED" or item.current_verified:
                            self.results[plugin_id] = "SKIPPED"
                        continue
                    self._write(
                        f"Installing {plugin_id} {candidate.manifest.version} ({item.action})..."
                    )
                    try:
                        current = read_candidate(
                            candidate.source, archive=candidate.archive
                        )
                        if current.fingerprint != candidate.fingerprint:
                            raise ValueError(
                                "Source content changed; return to source selection and review again"
                            )
                        result = (
                            installer.install_archive(candidate.source)
                            if candidate.archive
                            else installer.install_source(candidate.source)
                        )
                        self._write(
                            f"{plugin_id} {result.version}: {result.status} — {result.message}"
                        )
                        for warning in result.warnings:
                            self._write(f"Warning: {warning}")
                        success = result.status == "success"
                    except Exception as exc:
                        success = False
                        self._write(f"{plugin_id}: failed — {exc}")
                    self.results[plugin_id] = "SUCCESS" if success else "FAILED"
                    if not success:
                        failed.append(candidate)
            self._summary()
            if not failed:
                self._write("Selected installations completed.")
                return "quit"
            self._write(
                "Completed results are preserved. Diagnose failures with bin/orac-plugin.sh status PLUGIN_ID and bin/orac-ctl.sh logs db; retain the installer diagnostics above."
            )
            if (
                self._ask(
                    "Type retry to review failed plugins only, or Enter/quit to finish:"
                )
                != "retry"
            ):
                return "quit"
            candidates = failed

    def _manage_installed(self) -> None:
        """List registry-owned installations and delegate one removal at a time."""
        while True:
            rows = self.registry.list_all()
            if not rows:
                self._write(
                    "No registered plugins. Source packages are not installed plugins."
                )
                return
            rows = sorted(rows, key=lambda row: str(row.get("plugin_id") or ""))
            for index, row in enumerate(rows, 1):
                artifact = inspect_registered_plugin_artifact(row)
                self._write(
                    f"{index}. {row.get('plugin_id')} | {row.get('plugin_name')} | {row.get('plugin_version')} | enabled {row.get('enabled')} | {row.get('install_status')} | artifact {artifact.code}"
                    + (
                        " | removal incomplete (resume)"
                        if row.get("removal_id")
                        else ""
                    )
                )
            choice = self._ask("Enter one plugin number to uninstall/resume, or back:")
            if choice in {"b", "back", "q", "quit", ""}:
                return
            try:
                index = int(choice)
                if not 1 <= index <= len(rows):
                    raise ValueError
            except ValueError:
                self._write("Enter one displayed plugin number.")
                continue
            row = rows[index - 1]
            plugin_id = str(row.get("plugin_id") or "")
            try:
                keep_schema = True
                if row.get("removal_id"):
                    operation = next(
                        (
                            item
                            for item in self.registry.removal_history(plugin_id)
                            if item.get("removal_id") == row["removal_id"]
                        ),
                        None,
                    )
                    if not operation or operation.get("schema_disposition") not in {
                        "KEEP",
                        "DROP",
                    }:
                        raise ValueError(
                            "Incomplete removal has no valid original operation; diagnose with history."
                        )
                    keep_schema = operation["schema_disposition"] == "KEEP"
                    self._write(
                        f"Resume original removal; schema disposition remains {operation['schema_disposition']}."
                    )
                else:
                    disposition = self._ask(
                        "Dedicated schemas: [1] Keep locked and detached (default), [2] Drop permanently, [b] Back"
                    )
                    if disposition in {"b", "back", "q", "quit"}:
                        continue
                    if disposition not in {"", "1", "2"}:
                        continue
                    keep_schema = disposition != "2"
                # Preview needs registry and service SELECTs, never credential creation.
                previewer = self.installer_factory(
                    project_root=self.root,
                    registry=self.registry,
                    service_lifecycle=PluginServiceLifecycleStore(
                        session_factory=lambda: _default_session(
                            create_missing=False, project_root=self.root
                        )
                    ),
                )
                preview = previewer.preview_removal(plugin_id, keep_schema=keep_schema)
                inventory = preview.inventory
                self._write(
                    "Removal inventory (APEX apps, files, configuration, secrets and routing entries will be removed):"
                )
                self._write(
                    json.dumps(inventory, indent=2, default=str, sort_keys=True)
                )
                phrase = "REMOVE " + plugin_id
                if not keep_schema and any(
                    item.get("present") == 1
                    for item in inventory["database"]["schemas"]
                ):
                    phrase += " AND DROP SCHEMAS"
                elif keep_schema:
                    phrase += " KEEP SCHEMAS"
                self._write(
                    f"Uninstall? Default No. Type exactly '{phrase}' to confirm, or Enter to cancel:"
                )
                raw = self.input.readline()
                if not raw:
                    raise EOFError
                if raw.strip() != phrase:
                    self._write("Removal cancelled. No changes made.")
                    continue
                installer = self.installer_factory(project_root=self.root)
                self._write(f"Removing {plugin_id}...")
                result = installer.remove(
                    plugin_id,
                    keep_schema=keep_schema,
                    confirmed_by=getpass.getuser(),
                    confirm=lambda fresh: fresh == inventory,
                )
                self._write(f"{plugin_id}: {result.status} — {result.message}")
                self.results[plugin_id] = "REMOVED"
            except (EOFError, KeyboardInterrupt):
                raise
            except Exception as exc:
                self.results[plugin_id] = "FAILED"
                self._write(
                    f"{plugin_id}: removal failed — {exc}. Inspect status/history, then select it again to resume safely."
                )
