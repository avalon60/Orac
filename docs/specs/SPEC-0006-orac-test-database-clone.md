# SPEC-0006 On-demand Orac database test clones

- State: draft
- Owner area: Orac core
- Implementation authority: pending separate approval

## Problem and outcome

An engineer or agent needs a disposable copy of an existing Orac Oracle, APEX and ORDS installation to test database and application changes away from DEV. Provide a documented utility to copy an existing local instance and a small wrapper to manage the resulting test container. Keep the clone independent of Dockge, the source Compose project and the plugin lifecycle.

## Repository evidence

- [Orac Compose](../../resources/docker/oracle/docker-compose.yaml) defines the default host mount as `ORADATA_DIR=/u01/orac-db/oradata` and the container destination as `/opt/oracle/oradata`. A read-only Docker inspection confirmed that mapping as the live container's sole bind mount. The utility must discover the actual source mount and immutable image ID at runtime.
- [ORDS startup](../../resources/docker/oracle/startup/010-start-ords.sh) expects persistent ORDS configuration under `/opt/oracle/oradata/orac/ords/conf` and recreates the runtime symlink when needed. [ORDS setup](../../resources/docker/oracle/setup/020-setup-ords.sh) uses the database listener inside the container at `localhost:1521`.
- The inspected Oracle base image has a TERM handler that runs SQL*Plus `shutdown immediate`. Confirm clean shutdown independently of the exit status from `docker stop`. The source needs to recover promptly if a stop or copy fails.

## DAPEX analysis and Orac requirements

The local DAPEX checkout at `~/dapex` provides a two-stage workflow. A snapshot records the container image and an optional database archive. Each clone restores the archive to its own mount, so several test containers can share one snapshot without sharing writable database files. The table traces that design to the first Orac release and identifies the decisions that still need trial evidence.

| DAPEX behaviour and evidence | Requirement or decision for Orac |
| --- | --- |
| `bin/dapex-snapshot.sh` reads its source mount from registry or command options. If Oracle is running, it requires `-f` to stop the database through `dapex-stop.sh -O`. It archives the host mount and restarts Oracle before committing the container. | Discover the exact mount and image directly from Docker. Require explicit outage authority, verify a clean shutdown, copy the mount while Oracle is down and verify that the original source recovers before starting the clone. |
| `bin/dapex-snapshot.sh` stores the result as a Docker image plus a storage archive. Its snapshot registry records the archive path, source container, Oracle SID, PDB, APEX version and application schema. `bin/dapex-clone.sh` reads that metadata before restoring. | Record provenance and ownership in Docker labels and bind each clone to its own volume. Initially reuse the exact source image. Orac's documented database and ORDS state live on the mount, so a disposable source trial must determine whether any required runtime state is missing from that image and volume pair. Keep a reusable frozen baseline as a deferred extension. |
| `bin/dapex-clone.sh` extracts into a separate host directory using `sudo tar`, mounts it at `/opt/oracle/oradata`, remaps listener and APEX ports and writes clone registration data inside the container. | Preserve the separate writable mount and required file metadata. A labelled Docker volume and a temporary copy helper fit Orac's actual mount permissions without requiring host `sudo`. For the initial agent-only workflow use an isolated network namespace and in-container probes. Remapping ports is a candidate for a later host-browser mode. |
| `bin/dapex-start.sh` and `bin/dapex-stop.sh` manage the container, database and ORDS, and copy DAPEX-specific helpers into the container where needed. | Use the existing Orac image's startup and shutdown paths. Verify SQL and HTTP readiness explicitly before declaring success. The wrapper owns test targeting and lifecycle checks. |
| `bin/dapex-destroy.sh` checks the DAPEX registry and per-container locks, derives a host storage path and removes that storage and the container. | Preserve explicit ownership checks. Use Docker resource IDs, labels and mount identity to distinguish clone assets from source assets. Stop the clone before removing its container and volume. No path-derived recursive host deletion. |

The inspected snapshot and clone routines background `tar` and call `show_busy` in `etc/dapex-functions.env` to watch the process. The helper polls process presence. The shown call sites do not collect the archive command's exit status. For Orac, confirm copy completion explicitly and preserve a clear failure state before exposing a clone. DAPEX also restarts Oracle before the later image commit, so its two artefacts are captured at different points. Reusing the immutable Orac image avoids that ordering dependency if the trial confirms the mount is sufficient.

## Proposed scope and decisions

- Add `bin/orac-clone.sh` for the physical copy and new test container creation. Take explicit source and test container names. Support a dry run that reports the image, source mount, destination volume and expected source outage without stopping or creating resources.
- Add a small `bin/orac-test-db.sh` wrapper for create, status, stop, start and destroy, or use equivalent verbs if that avoids duplicated lifecycle code. Create calls the clone utility and waits for SQL and ORDS readiness. Status reports the test identity and test access commands. Start reuses the clone volume. Destroy explicitly removes only resources owned by that clone.
- Use a fresh, labelled Docker named volume for the clone. Copy through a transient helper with no network, a read-only source mount and a writable clone volume. Preserve numeric ownership, permissions, symlinks and sparse database files. Use the exact running source image ID. Source environment values, credential files outside the data tree and container logs are not inputs to the image or wrapper.
- Start with Docker `--network none` for the agent-only workflow. Use `docker exec` for SQL and for ORDS HTTP probes inside the clone. Target the clone by its verified Docker identity and use local database access or explicit loopback EZCONNECT. Existing saved connections and copied TNS aliases are unsuitable for selecting the clone. Keep host browser access and public API egress as explicit follow-up decisions. If host browser access is required, verify a localhost access mechanism and its egress boundary before offering it.
- Publish the operator guide from [the core docs index](../README.md). Include prerequisites, examples, the source outage window, test SQL and ORDS access, teardown, credential handling and recovery commands. No changes to live Compose, Dockge registration, plugin manifests or startup defaults.

## Implementation sequence

1. Inspect source identity, mount, supported image and layout, running state, destination availability and Docker locality. Refuse collisions and unsupported mount layouts before beginning the outage. Print the approximate data size and check destination space on the filesystem backing Docker volumes. The inspected live mount currently holds about 15 GiB. Validate the disposable volume and helper before stopping the source where practical.
2. Require explicit permission for the planned source outage. Stop the source cleanly with a bounded wait, and check the current shutdown result before copying. Abort on uncertain or forced termination. If a copy is interrupted, stop and verify the copy helper before restarting the source, and mark the partial copy unusable. Restart the same source container by its immutable ID on both success and failure, and verify source health before starting the clone. Preserve the original failure and report a separate restart or health failure with a recovery command.
3. Start the clone on its dedicated volume. Validate container and volume ownership, verify the Oracle PDB is open read-write and probe `/ords/r/orac/orac-administration1042/login` for HTTP 200 and its expected login title. The HTTP check establishes server readiness. The observed page references APEX assets on Oracle's CDN, so offline browser rendering needs its own check. Log only the minimum status and identity needed to distinguish the source from the clone. A copied database contains the source data and persisted ORDS credentials. Keep it local and subject to the same access restrictions as the source.
4. Add lifecycle operations that check the exact test container and volume identities and their labels before acting. Require an explicit destructive action to remove clone data. Health and diagnostics should distinguish a startup timeout from a failed database or ORDS check.
5. Exercise the workflow with mocked Docker first, then on an approved disposable source. Test the live DEV source only with a separately agreed outage window.

## Acceptance criteria

- Dry run discovers the actual source storage and reports the planned target without mutating either.
- A healthy supported source can be cloned with the exact source image and its own database volume. Source recovery is verified before clone startup. SQL confirms the expected PDB is open and ORDS serves an APEX endpoint.
- An initially stopped or unhealthy source, uncertain shutdown, failed copy, occupied name, wrong mount or foreign resource is handled explicitly. A failed snapshot cannot be used to start a clone. A failed copy or interrupted run attempts and reports source recovery.
- The clone cannot share the source mount, join the live Compose stack, or contact DEV services by default. SQL writes made to the clone are visible in the clone only.
- Start and stop preserve clone data. Destroy removes only the exact, explicitly selected clone resources. Tests cover unrelated resources, path/name collisions, missing labels, restart failure, and teardown safety.
- Shell syntax and mocked lifecycle tests pass. Document the results of a disposable-source trial, including elapsed copy time and independent source and clone health. If an authorised trial is unavailable, keep runtime acceptance pending.

## Deferred decisions

- Whether the agent-only workflow also needs host-browser access for interactive APEX checks, and controlled provider egress for tests that require it.
- Whether the measured outage justifies adding a reusable frozen baseline or a storage-level snapshot workflow.
- Whether the first trial identifies any required startup state outside the inspected database bind mount.
