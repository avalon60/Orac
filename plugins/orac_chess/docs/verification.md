# Administration verification record

The current DEV identity is application **10030**. Earlier deployment records
below, including the first 08-Nov-2026 layout import, describe historical states.

## Association video playback starts (ORAC-CHESS-21)

Run the Chess Python suites and `node --test plugins/orac_chess/browser/apex.test.mjs`.
Check the viewer, ECO and recovery exports with their generators' `--check`
options. Use the offline seed check in [Current Chess installation seeds](bootstrap-seeds.md).

The authorised database fixture is `db/acceptance/verify_subject_videos.sql`.
It rolls back its rows and checks the four subject kinds, pair versions, URL
rendering, linked-create atomicity and rejection against a drifted stored URL.
Fresh and upgrade database installs, APEX imports, authenticated browser
checks and live provider playback require a separately authorised environment.
For application rollback, restore the previous APEX export while retaining
the additive columns and their data.

## Relationship controls HTML output — ORAC-CHESS-8, 22-Nov-2026

The relationship generator now explicitly renders its stylesheet/module bootstrap
as HTML, preventing APEX static-content defaults from printing the markup below
Related videos. Both normal and recovery exports include the correction on
pages 11, 21, 41, 51 and their preserved, hidden drawer copies 211, 221, 241,
251. Existing component IDs, sources, asset paths and authorisation remain intact.

Validation: 18 focused relationship/viewer tests passed; viewer and recovery
generator checks and `git diff --check` passed independently. A fresh DEV app
10030 export is preserved in `/tmp/orac-chess-8/before/f10030.sql`. The prepared
`scoped.sql` replaces exactly eight Relationship controls regions; masking those
regions proves the rest of the live export is unchanged before host import
metadata. The authorised receipt-aware import completed into DEV FREEPDB1,
workspace ORAC, application 10030, parsing schema ORAC_APX_PUB. The maintenance
runner restored Orac afterwards. Host SQLcl verified the installed identity and
matching application/registry receipt marker. A fresh post-import export proved
exactly eight controls attributes changed, bootstrap sources were preserved,
1,265 other components were unchanged and the component inventory was equal.
Evidence: `/tmp/orac-chess-8/import.log`, `installed-metadata.log`,
`postdeployment-verification.json`, and the `before/` and `after/` exports.

The authenticated browser session has expired, so rendered-page verification
and the opening 192 video result remain unverified.

## Report descriptors and related ECO visibility — 14-Nov-2026

User-approved scoped import completed into DEV FREEPDB1, workspace ORAC,
application 10030, parsing schema ORAC_APX_PUB through the receipt-aware host
APEX importer. The live app was exported first; only three shared entity LOVs,
14 report-column LOV bindings/headings and two Related ECO region Never
conditions were applied. Other pending repository app changes were excluded.

Fresh installed-source export verified all 14 escaped LOV mappings and both
Never conditions. Existing linked worksheet columns, worksheet definitions and
default report definitions match the pre-import export exactly. A verification
check caught the host's zero-offset import behaviour; original component IDs
were restored before final verification. Installed APEX source parsing passed
all 97 sources. Orac was paused for the maintenance lock and restarted with its
TCP bridge ready; Oracle remained running.

Evidence and pre-import backup: `/tmp/chess-report-lov-import-20261114/`.
Browser refresh reached the sign-in page, so authenticated visual checks of
names, filtering, sorting, downloads and Edit navigation remain pending.

## Opening detail selector — 13-Nov-2026

Both packaged exports rename the detail region to **Opening Synopsis** and add
one native **View** selector for Opening Synopsis, ECO Codes and Opening Gambit.
Opening Synopsis has the first display sequence; Show All and remembered
selection are disabled. Existing form items, save/delete/cancel actions and
gambit link/unlink controls retain their region connections.

Local verification: 46 focused Opening/Variation selector, administration, ECO
and APEX callback tests passed. ECO and recovery generator checks and scoped
`git diff --check` passed. Only the page 11 disclosure gains selector membership
through the shared ECO template. No database or APEX import was performed.
Authenticated desktop and narrow-screen verification remains pending after an
authorised import: check the default tab, switch all three views, confirm ECO
disclosure and gambit report actions, and save an Opening edit.

## Parent opening dropdown — 10-Nov-2026

DEV application 10030, page 11 now excludes the current opening and all its
descendants from `P11_PARENT_OPENING_ID`. Valid ancestors and unrelated openings
remain selectable; a new opening lists all openings and `- None -` remains.
Both packaged exports carry the same filter. The live page was exported before
importing a copy with only this LOV changed; unrelated pending repository changes
were not deployed. Backup: `/tmp/chess-parent-lov-20261110/opening-page-before.sql`.

Host SQLcl verified SYSTEM / FREEPDB1 and the ORAC workspace, ORAC_APX_PUB owner
and ORAC_CHESS_ADMIN alias before import. Installed metadata matches the filter.
Read-only Oracle fixtures against the installed SQL passed self/descendant,
valid-parent and null-ID cases. All 26 administration tests passed. Refreshing
the authenticated Vienna Game form confirmed its own name disappeared from the
parent dropdown, leaving `- None -` for the current catalogue.

## Governed reference query source — 08-Nov-2026

Version 0.3.0 adds disabled query source assets, narrow projections and READ grants,
a shared Core service and Query Chess page 120. Read-only DEV inspection used
CSV environment `dev` / connection `orac`; the verified session was ORAC in
FREEPDB1, current schema ORAC. No CHESS_QUERY objects were visible. Live contents,
provenance/classification, effective executor grants/dependencies, Oracle fresh
install/upgrade/rollback and authenticated APEX workflows remain unverified.
No schema/application deployment or enablement was performed. See
[reference querying](reference-query.md) and the [Core release gate](../../../docs/relational-query.md).

## Application ID correction and app 100 purge — 08-Nov-2026

The user explicitly authorised removal of application 100 and installation of
the enhanced Chess application as reserved ID 10030, including complete removal
of app-specific runtime metadata. The manifest now declares `application_id:
10030`. Both normal and read-only recovery exports default to that ID. Workspace
`ORAC`, alias `ORAC_CHESS_ADMIN`, parsing schema `ORAC_APX_PUB`, authentication,
authorisation, plugin registration and the Chess schema remain the same.

The host maintenance lock covered each mutation. Preflight verified the exact
DEV PDB, plugin registration, old receipt and application marker, no application
at 10030, and no app 100 automations. A complete SQLcl export and exact registry
snapshot were retained privately before removal. The platform
`APEX_APPLICATION_INSTALL.REMOVE_APPLICATION` API removed only app 100 after
disabling it and checking active APEX requests. The old receipt required the
existing host SYS administrative boundary: the protected receipt trigger rejects
SYSTEM updates. Through `orac_api.plugin_apex_apps_v`, the exact old receipt was
cleared first, then its installed ID, in one guarded transaction. No trigger or
database package was changed. The normal host importer then performed a fresh
10030 installation and generated a new installation receipt.

The first SYSTEM receipt-clear attempt was rejected after platform removal; its
transaction rolled back. The guarded SYS correction committed but SQL*Plus did
not emit its expected output marker. A separate host SQLcl inspection verified
the cleared registration before normal import; mutation was not blindly retried.

| Check | Verified result |
| --- | --- |
| Application, declaration, receipt and menu | All use 10030; marker matches; menu opens page 1 |
| Former app 100 | Absent globally; pages, regions, items, processes, settings and automations all zero |
| Current registry and navigation | No installed ID, declared ID, receipt application ID or list target referencing 100 |
| App 100 runtime state | Session-state and collections zero; no app 100 session callback reference |
| App 100 interactive-report preferences | 30 exact `FSP_IR_100_P…_W…` preferences backed up and removed through `APEX_UTIL.REMOVE_PREFERENCE`; zero remain |
| Enhanced ECO layout | Shared wrapping CSS on pages 11, 21 and 31; all eight disclosure regions present |
| Installed SQL/PLSQL sources | 84 parsed successfully for app 10030 without executing workflows |
| Managed readiness | `bin/orac-plugin.sh check orac_chess` passed |
| Data preservation | 500 catalogue descriptions, five opening assignments, empty gambit/variation assignments and games matched byte for byte |
| Liquibase history | All 408 rows and checksums matched byte for byte; no database deployment or checksum reset |
| Chess object validity | Zero invalid objects |

Workspace sessions are shared across applications and have no owning application
column; they were preserved. App 100 has no remaining session state, collections
or callback ownership. Historical activity logs were retained. Restricted
recovery evidence is in `/tmp/chess-id-correction-20261108/` (directory mode 0700,
files 0600); this is a private backup, not a live or deployable legacy app.

Local validation passed 99 tests across `test_orac_chess_administration.py`,
`test_orac_chess_eco.py`, `test_orac_chess_mle_runtime.py`,
`test_orac_chess_schema.py`, `test_orac_chess_seed.py` and
`test_orac_chess_validator.py`. The ECO APEX and MLE recovery generators both
passed `--check`. The new regression verifies manifest/export/recovery identity
and all eight disclosure wrappers. Earlier responsive fixture evidence below
still applies to the unchanged CSS. Authenticated app 10030 visual and workflow
checks require an authorised browser session and remain unverified.

## ECO badge layout — 08-Nov-2026

An APEX-only import used the existing host installer and receipt reconciliation
for application 100 in the ORAC workspace, parsing schema ORAC_APX_PUB. The
managed readiness check passed, the current receipt marker matched, and the
installed metadata contained the shared CSS on pages 11, 21 and 31 and the
wrapper in all eight ECO regions. The APEX source parser passed 84 sources.
Catalogue descriptions, all three direct assignment sets, games and all 408
Liquibase history entries and checksums matched before and after the import.
No database deployment was run.

A rendered local HTML fixture using the shared CSS was checked in Chrome at a
desktop width and at 320 pixels. Collapsed badges shared rows and wrapped; the
first, middle and last disclosures could be open together, with long Unicode and
unbroken text below their own summaries and no horizontal overflow. Tab, Space
and Enter worked, and closing one disclosure left the others open. This fixture
is not an authenticated Universal Theme runtime test. The existing application
session redirected to login after the import, so live appearance, editor refresh
and authenticated browser accessibility remain unverified.

## ECO DEV upgrade — 07-Nov-2026

The managed host install and a repeat install succeeded on Oracle AI Database
26ai Free 23.26.0.0.0, `FREEPDB1`. The existing application remains ID 100,
alias `ORAC_CHESS_ADMIN`, workspace `ORAC`, parsing schema `ORAC_APX_PUB`.
The host reattested the receipt during import; the current receipt identity and
application marker matched, and `bin/orac-plugin.sh check orac_chess` passed.

A pre-upgrade snapshot contained 500 catalogue descriptions, five opening ECO
assignments, no games and 376 Liquibase entries. After both installs, all
catalogue descriptions, those assignments and all 376 original checksums matched;
history had 408 rows after each install, with no checksum changes on repeat. The
new gambit and variation mapping tables remained empty after fixture rollback.
The ten new or amended ECO constraints were enabled and validated. The consumer
had SELECT without grant option on the two new mapping views and no direct grants
on their base tables. Checked ECO tables, views and API packages were valid.

The first managed attempt applied the database changes but the APEX import failed
because the new hidden items used an unsupported protection value. The export and
shared template were corrected to APEX 24.2's accepted unrestricted value;
the subsequent install and repeat both succeeded. The installed APEX source parse
check passed for 84 sources. A rollback-only DEV probe run as SYSTEM through the
public APIs checked ordinary-save mapping preservation for all three subjects,
duplicate and stale rejection, invalid variation PGN, nullable game ECO and
explicit empty clears. It rolled back its fixtures. The owner-only acceptance
scripts were not run as SYSTEM or through a changed current schema.

The existing browser tab's authenticated session had expired, so no authenticated
browser or accessibility test was performed. Fresh-schema installation, an
isolated populated upgrade, missing-catalogue game rejection, full acceptance
scripts, keyboard and narrow-screen interaction, selector empty-value handling,
filter and pagination retention, and full Unicode rendering remain unverified.
No schema rebuild, checksum reset, fresh database creation or application-ID
migration was performed.

## Earlier administration verification — 03-Nov-2026

This historical record describes the safe fallback at that date; it does not
assert that the PGN writer was available then.

## Deployed identity and objects

Verified target: `SYSTEM`, database/container `FREEPDB1`, Oracle AI Database 26ai
Free 23.26.0.0.0. Deployment used the existing managed host plugin lifecycle,
not direct owner-schema installation or a recreated baseline.

| Item | Observed result |
| --- | --- |
| Application | **100 — Orac Chess Administration** |
| Workspace / parsing schema | `ORAC` / `ORAC_APX_PUB` |
| Stable alias | `ORAC_CHESS_ADMIN` |
| URL | `http://localhost:8042/ords/r/orac/orac_chess_admin/` |
| Pages | 20 including Global Page 0 and Login 9999; all 18 business pages authorized |
| Canonical asset | `apex/orac_chess_admin.sql`, actual SQLcl export of verified app 100 |
| Export adjustments | Standard display-name prologue; host receipt value sanitized to `UNATTESTED` |
| Private data tables | 21 `CHESS_*` tables: 20 baseline plus `CHESS_ADMIN_CONTROL` |
| Optimistic versions | Eight principal-table columns, also projected through eight read views |
| Public packages | `CHESS_ADMIN_API`, `CHESS_VARIATION_API`, `CHESS_GAME_API`, `CHESS_IMAGE_API` |
| Private packages | `CHESS_ADMIN_TAPI`, `CHESS_VALIDATION_API` |
| Object grants | Exactly 20 SELECT grants on views and 4 EXECUTE grants on public packages to `ORAC_APX_PUB` |
| PUBLIC object grants | Zero |
| Invalid objects / Java objects / disabled constraints | Zero / zero / zero |
| Image listing BLOB columns | Zero |
| Persisted image limit | 10,485,760 bytes |
| Live plugin state | Enabled `Y`; installation/readiness `success`; database `already_deployed` |
| Principal entity rows after cleanup | All eight principal entities empty |

The dictionary's 16 non-null `ROW_VERSION` entries comprise eight base-table
columns and eight view projections. They are not 16 altered base tables.
Applications 1042, 1043 and 10042 retained their existing identities.

The active controller contains **257 changesets**, including the unchanged
161-changeset baseline and 96 administration changesets. DEV history contains
**332 rows** because 75 executed feasibility-spike changesets remain recorded.
No history rows or checksums were cleared. The inactive diagnostic Java chain
must not be enabled as an upgrade without a separately reviewed forward plan.

The manifest's existing `enabled: false` default is preserved. Managed installation
produced the observed live enabled state; no explicit enable command was issued.
The original live enabled state was not captured, so its preservation is not
asserted. Oracle's pre-existing user-level `INHERIT PRIVILEGES` grant to PUBLIC
was observed through `ALL_TAB_PRIVS` and preserved; it is not a Chess object grant
introduced by this release.

## Executed checks

| Check | Actual result |
| --- | --- |
| Source, deployment and export boundary tests | 13 passed |
| Inactive authoritative Java candidate corpus | 29 cases passed locally against pinned sources; included in the source tests |
| Public API acceptance as SYSTEM | `CHESS_ADMIN_ACCEPTANCE_PASSED checks=47`; exit 0; rollback complete |
| Public API acceptance as ORAC_APX_PUB | `CHESS_ADMIN_ACCEPTANCE_PASSED checks=51`; exit 0; rollback complete; approved task-scoped consumer connection |
| Privileged control companion | `CHESS_ADMIN_CONTROL_PASSED`; configuration and plugin state restored by rollback |
| Installed APEX source parsing | 74 SQL/PLSQL sources parsed successfully in app 100; no UI workflow executed |
| Two-session concurrency | Passed with measured 30.01-second lock wait; opposite reparent rejected as cycle, stale post-wait version rejected |
| Concurrency cleanup | Both precisely identified fixture rows removed through public APIs |
| Java source reproducibility | 101 generated assets verified against pinned source checksums |
| Managed upgrade and actual-export roundtrip | Repeated success targeting the same receipted application 100; no invalid objects |
| Public browser rendering | Login redirect, title, heading, username/password/remember/sign-in controls rendered without error; reconfirmed 03-Nov |

The API harness covers long CLOB preservation, optimistic versions, hierarchy
cycles, exact duplicate aliases/ECO, invalid identities and required values,
all five concept categories and all six commentary kinds, safe URLs, simultaneous
video subjects, association timestamps, restrictive deletion, unlink preservation,
PNG CRC/structure and JPEG baseline/progressive structure, malformed JPEG coding
tables, metadata-only image preservation, failed replacement rollback, controlled
image deletion and fail-closed PGN APIs. The consumer run additionally proves
base table SELECT/DML and private package execution are denied.

The separate control harness verifies a persisted smaller image limit, rejection
of nonpositive/fractional limits, restoration of the prior limit, and disabled
plugin availability rejection with rollback restoring the initial availability.
No committed fixture, configuration change, test account or credential remains.
The acceptance scripts propagate errors to a nonzero SQLcl exit; earlier failed
assertions returned exit 7 before correction. These are rollback acceptance
harnesses, not utPLSQL suite results.

The repeat-install checks exposed unchanged bodies remaining invalid after
replaceable package specifications changed. The final controller therefore
compiles the six bodies in dependency order at every managed deployment. The
final successful roundtrip and dictionary checks include that correction.

## Historical Java PGN gate

The source-only Oracle JVM spike failed with **ORA-29536**, encountering the
Java interface `default` method in pinned Commons Lang 3.12.0
`org/apache/commons/lang3/function/FailableBiConsumer.java` (generated source
parser line 43). The runtime Java version did not establish source-DDL parser
compatibility. SQLcl annotation parsing was first handled with generated static
CLOB source-DDL blocks; the subsequent Oracle source parser incompatibility
remained a genuine blocker.

Pinned chesslib 1.3.6 commit
`c270a79e9a201357581de9a5d0360275f535b4b8` and Commons Lang 3.12.0 commit
`105a350b154eac7c3f3a6bac94ec2cfb0fbe232b`, upstream licenses, SHA256 checksums,
the strict candidate adapter and regression corpus are retained. Diagnostic
loading assets are under `db/diagnostics`, outside the active controller.
Exactly 74 temporary source units and their 98 derived classes were inventoried
and removed; the final dictionary contains zero Java objects.

At that recorded deployment, games and variations were visibly read-only and
their public save/delete APIs raised `-20020` before mutation. No alternative service, browser-only validator,
homegrown chess engine, JAR loader or broad Java permissions were substituted.
The local candidate corpus is not evidence of Oracle-side PGN validation.

## Remaining verification and limits

- **Authenticated browser workflows were not run.** No authorized account/session
  or credentials were available. Login rendering and metadata/source parsing do
  not prove save/cancel/dialog/LOV workflows or authorized image delivery in a
  browser. No new accounts or credentials were created.
- **Fresh isolated runtime installation was not run.** No approved empty target
  schema/container and provisioning route were available. Static controller
  reachability and successful baseline upgrades do not substitute for that test.
- **utPLSQL integration/execution was not completed.** The framework is absent;
  separate `UTPLSQL_DEV` provisioning/topology confirmation remains pending.
  It was neither installed nor bundled by this plugin.
- Image validation is bounded format/structure validation with a 16-megapixel
  limit, not full PNG deflate/JPEG entropy or pixel decoding. Safe MIME,
  sanitized disposition, `nosniff` and private/no-store delivery are retained.
- All maintenance currently takes the common control-row lock. This serializes
  writes deliberately and limits write throughput in exchange for simple,
  verified hierarchy correctness.
- Authenticated fill-empty-header interaction, rendering and modal workflow
  remain unverified. Production API, concurrency and withdrawal/reapplication
  runtime results are recorded below.

No LOGGER instrumentation, ingestion, MCP, transcript/YouTube API, AI, engine,
full-study framework or unrelated core changes were introduced. No git commit
was made; unrelated pre-existing workspace changes were preserved.

## MLE integration runtime, 07-Nov-2026

Duration/date UX changes were subsequently deployed through the host importer
to application 100. Duration entry and display use MM:SS or H:MM:SS while the
API/storage and report sorting retain numeric seconds. Installed metadata
confirmed DD-Mon-YYYY masks on both date pickers and both date report columns.
Twenty-five focused Chess tests passed. Source-derived Oracle assertions passed
for nullable/valid/invalid durations, numeric limits, formatting round trips,
leap-day/date rejection and English months under a French-language session.
The enhanced installed-source check passed all 75 sources after deployment.
These checks do not substitute for a new authenticated rendered-browser test.

Subsequent video UI changes were imported through the host receipt path into
application 100: URL sequence 11 precedes editable External Video ID sequence
12; the YouTube change action is bound to URL and Platform; the report URL link
has `target="_blank" rel="noopener noreferrer"`. Installed metadata confirmed
these settings. Thirteen administration tests passed, including execution of
the exported JavaScript against supported URLs, invalid/spoofed URLs and manual
ID preservation. Recovery generation and whitespace checks passed. Browser
verification stopped at sign-in after the import reset the existing session;
rendered interaction and responsive layout are not claimed here. Planning and
implementation used the balanced profile's gpt-6.1-sol/low roles; independent
review remained disabled and no separate tester was configured.

Video Platform was subsequently changed to a static LOV at the stakeholder's
request. Host import retained application 100; installed metadata confirmed
`P41_PLATFORM` is a Select List with `STATIC:YouTube;YouTube` and default
`YouTube`. Ten administration tests and the recovery generator check passed.
This metadata check does not claim a new authenticated browser test.

Final combined local regression run after the browser-discovered fixes:
82 tests and 79 subtests passed (Chess plus host provisioning).

The bounded proof passed twice against Oracle with 44 corpus/boundary cases and
CLOB transport above 64K; see [MLE feasibility](mle-feasibility.md). The stakeholder
then approved the scoped DEV upgrade, acceptance, concurrency and recovery work.
The production integration was installed through the managed lifecycle.

| Check | Observed result |
| --- | --- |
| Managed upgrade | Passed after correcting plugin-local Python imports and APEX export arguments |
| Private MLE objects | All 7 VALID; owner provisioning reconciled narrow CREATE MLE |
| Liquibase history | 332 before integration, 340 after; baseline/diagnostic history retained |
| Application identity | Installed 100, alias ORAC_CHESS_ADMIN, receipt 100; no installed 10030 |
| Production facade corpus | 45 cases passed, including null/Unicode, 4Mi and depth64/65 |
| ORAC_APX_PUB public API acceptance | 60 checks passed; rollback fixtures; private/base DML denial included |
| Unavailable-runtime check | Passed with MLE disabled only in its consumer session; -20020 and no game mutation |
| Installed APEX source parse | 75 sources passed for application 100 |
| Parent/child concurrency | Passed, observed lock wait 34.09 seconds |
| Competing-root concurrency | Passed, observed lock wait 33.45 seconds |
| Concurrency cleanup | Reserved fixtures remaining 0 |
| Read-only recovery import | Passed, application 100 retained and edit buttons 0 |
| Runtime withdrawal | Passed, 7 private MLE objects removed, invalid objects 0, history 340 retained |
| Withdrawn write refusal | Passed, public PGN writer failed closed |
| Managed reapplication | Passed through ordinary runAlways canonical runtime/writer path |

These results were reported by the coordinating agent from approved runtime
execution. This record does not claim an isolated fresh install or authenticated
browser workflow. Post-reapplication production corpus 45 and consumer API 60 checks passed
again. Canonical export reinstallation and managed readiness passed. The latest UI
corrections were then installed successfully, and the strengthened source checker
passed all 75 sources.

The source export was replaced from the actual application 100 SQLcl export using
`-expOriginalIds` on 07-Nov-2026. Its original default remains 10030, while host
receipt/import selection retains installed 100. The standard display-name prologue
is preserved and the packaged ORAC_INSTALL_RECEIPT is reset to UNATTESTED.
Recovery export was regenerated from that canonical export.

Local verification: 20 Chess Python tests passed, including production typed CLOB
bridge boundaries. The 39-case portable MLE corpus plus header/size/depth boundaries
passed. Runtime/acceptance/recovery generators passed their deterministic
`--check` modes. The configured balanced profile uses gpt-6.1-sol/low planning
and implementation; independent reviewer is disabled and no separate tester is
configured. No independent review result is claimed.

See [runtime deployment scope](mle-deployment-scope.md) for exact commands,
consumer connection exception, committed fixture names and recovery procedure.
The scripts remain acceptance assets, not utPLSQL suite execution.

Fresh disposable target, authenticated browser session and utPLSQL provisioning
remain outstanding inputs. Authenticated browser testing exposed and corrected the welcome HTML/output
setting and stale copy, an invalid game-load SELECT INTO date target, and missing
PL/SQL language declarations on both dynamic hierarchy regions. The corrected
managed import passed. Reimport reset the browser session; full authenticated
workflow/layout testing remains pending. Source checks alone do not prove it. No new
accounts or credentials were created. No application-ID migration was performed.


The latest corrected application 100 was exported again to the canonical asset
on 07-Nov-2026, retaining original IDs/default 10030, display-name prologue and
packaged receipt UNATTESTED. Recovery was regenerated and all three generator
checks passed. The source-check harness now executes PL/SQL only inside an
`IF FALSE` wrapper with null session-state binds, forcing compilation while
preventing the original workflow statements from running. This addresses the
parse-only blind spot exposed by the game-load target error; it remains distinct
from authenticated browser acceptance.

## Content sources — deployment verification 07-Nov-2026

The requested Content Source feature was deployed through the managed DEV
lifecycle in FREEPDB1. Application 100 and receipt 100 remain installed.
Historical observations above retain their recorded dates and counts.

The current source adds one private table, one PK, two check constraints, two
indexes, one nullable restrictive video FK, one read view and one SELECT grant.
It extends the existing public admin package and private TAPI; it introduces no
consumer table DML or private-package grants. Five missing seed identities and
all distinct existing video creator names are inserted without overwriting edits.

Repeatable acceptance assets are
`db/acceptance/verify_content_source_structure.sql` in the approved DEV admin
session, then `db/acceptance/verify_content_source.sql` as `ORAC_APX_PUB`. The first
script reads metadata and checks the natural PK, nonunique video index, validated
restrictive FK, nullable creator, CLOB notes and least privileges. The second uses
only public APIs and read views, rolls all fixtures back, and checks long notes,
versioned CRUD, duplicate/blank/stale rejection, two videos per creator, unknown
and null creator handling, referenced rename/delete rejection, unreferenced
rename, failed-operation rollback, unchanged video versions and denied private
TAPI/table DML. It propagates failures to SQLcl.

Managed Liquibase execution, readiness and the structure companion passed.
The consumer API acceptance passed 18 checks with fixtures rolled back. The
repeat-seed check passed and restored the original author, notes and version by
rollback. All five supplied seed rows were verified exactly; both existing
ChessVibes videos remain linked without rewriting their values. No test source
rows or invalid schema objects remain.

Installed metadata confirms pages 110/111, the Popup LOV, CREATOR as return and
primary display column, and visible/searchable CREATOR and AUTHOR columns.
The installed-source compilation check passed 79 sources; the existing consumer
administration regression passed 60 checks. The first APEX import exposed a
String-versus-Boolean required-item argument; correcting it to `true` allowed
the managed retry to complete.

Fresh isolated installation and authenticated report/form/creator selector
browser workflows remain unverified. Existing baseline
`verify_structure.sql` describes the historical pre-administration installation;
use the new structure companion for this forward migration.

Local validation: all 30 focused Chess schema, administration, MLE runtime and
validator tests passed. The schema payload validator resolves every source SQL
file through the controller, checks unique changeset identities and rollback
presence, and confirms the updated abbreviation register. `git diff --check`
passed. These source checks do not replace Oracle execution or browser evidence.

The optional `db/acceptance/verify_content_source_seed_repeat.sql` uses a dedicated
approved DEV admin session to edit ChessVibes Author/Notes through the public API,
include the actual production seed SQL, and assert the edits and row version
survive. It rolls the transaction back to restore the original values and never
renames the source or writes videos. Run it only after deployment; it has not
been executed as part of local source validation. The historical
`verify_structure.sql` is explicitly labelled baseline-only and is excluded from
current-release installation commands.

### ECO reference

Run `python plugins/orac_chess/tools/generate_eco_reference.py --check` and
`.venv/bin/python -m pytest tests/test_orac_chess_eco.py` from the repository root.
These verify pinned source hashes, all 500 codes, every source name, Unicode,
malformed source rejection, reproducibility, host import checks and controller
reachability. They do not connect to a database.

For an approved isolated installation, run `db/acceptance/verify_eco_reference.sql`
as `ORAC_CHESS` after clean installation, upgrade and repeated deployment. The
script includes consumer access, user-edit preservation and failure-atomicity
rehearsal instructions. Live installation, Liquibase history and Unicode consumer
behaviour remain unverified until those checks are performed.


### Subject video workflow source phase — 08-Nov-2026

The canonical application `10030` export and generated recovery export now share
the Related videos workflow on Opening `11` and Gambit `21`, and the native
Video `41` modal reused by Videos `40`. Source checks execute the exported parent
JavaScript with mocked APEX APIs: exact-version adoption, stale-result rejection,
identity/token mismatch rejection, metadata-only refresh, unsaved-field retention,
and a browser environment without `crypto.randomUUID`. Checks also cover signed
origin items, numeric AJAX identities, safe outbound URLs, excluded existing
links, modal cancellation/closure and baseline/ECO public-contract parity.

`create_video_for_subject` and `set_subject_video_link` are additive public API
operations delegated to the private TAPI. Each composed mutation has a distinct
outer savepoint, uses the existing control lock and save/link routines, and leaves
commit ownership with its caller. Existing link routines increment video and
subject versions exactly once. No tables or grants were added. Deployment remains
host plugin runner → `db/liquibase/pluginController.xml`. The corrected dependency
order is `13_eco_reference.xml` → `10_admin_api.xml` (baseline specs/bodies) →
`14_eco_relationships.xml` (ECO replacement specs/bodies and ECO compile) →
`11_admin_compile.xml` → `12_seed_batches.xml` → `15_eco_seed_batches.xml`.
The ECO seed controller is included once at the root, after bootstrap seeds;
final ECO contracts are restored before the shared compilation pass. These are replaceable
`runOnChange` package changes with their existing rollback declarations.

`db/acceptance/verify_subject_videos.sql` is a **test/support artifact**, also
included by `verify_admin_api.sql`. On an approved DEV connection it exercises
both subjects, atomic creation, duplicate video/link rejection, missing records
and links, invalid subject kind, stale video/subject versions, no orphan videos,
exact version increments, metadata-only subject-version stability, shared-video
retention and caller rollback. A commit inside an API invalidates the caller's
savepoint and fails the harness. At the end of the source phase, this new SQL
harness had not been executed; the subsequent DEV results are recorded below.

Local verification for this source change: the four focused Chess administration,
ECO, schema and seed modules passed **100 tests**. ECO generation and regenerated
MLE recovery reproducibility checks, plus `git diff --check`, passed. At that
source-phase checkpoint, live package compilation, installed APEX source parsing,
fresh installation, upgrade, Liquibase execution/history, rollback SQL execution
and authenticated desktop/narrow browser workflows were unverified. Subsequent
DEV deployment evidence follows; browser and isolated fresh-install evidence
remain outstanding. The link-existing search
currently filters the available video choices in the browser; assess a paginated
server search if the catalogue grows substantially.


### Subject video workflow DEV deployment — 08-Nov-2026

The approved target was verified as `SYSTEM` in `FREEPDB1`. The first managed
`bin/orac-plugin.sh install --bundled orac_chess` attempt failed at controller
`11_admin_compile.xml`: replacing the installed ECO TAPI specification with the
baseline specification temporarily left the unchanged ECO variation body referring
to missing `SAVE_VARIATION_WITH_ECO`. The dependency order was corrected as shown
above, retaining the ECO compile inside controller `14` and moving controller
`15` to one root include after bootstrap. No changeset history or checksum bypass
was used. The managed retry and a repeat installation both succeeded;
`bin/orac-plugin.sh check orac_chess` also passed.

Installed APEX metadata confirmed application `10030`, workspace `ORAC`, alias
`ORAC_CHESS_ADMIN`, parsing schema `ORAC_APX_PUB`, Related videos regions on pages
`11` and `21`, and page `41` as a Modal Dialog. Host registration reported success,
database `already_deployed`, readiness success and enabled `Y`. The installed
receipt and declared application ID both matched `10030`; host readiness verified
the receipt.

`verify_subject_videos.sql` passed twice with its fixtures rolled back.
`verify_apex_sources.sql` passed twice, parsing **91** installed sources on each
run. Chess had zero invalid objects and zero `DBA_ERRORS` rows. Before/after
snapshots matched: **1 opening, 0 gambits, 44 videos, 0 video-opening links and
0 video-gambit links**. Liquibase retained the same **408 history keys**, with no
added or removed keys and no history resets. The only checksum changes were the
expected eight `runOnChange` administration API/TAPI specification/body assets
across baseline and ECO variants.

Private backup, count/history snapshots and deployment logs are retained in
`/tmp/chess-video-import-20261108` with directory mode `700`. These DEV results
verify the managed upgrade/repeat path and installed source/API acceptance.
An isolated clean fresh installation and authenticated browser workflows at
desktop and narrow widths remain unverified, including rendered layout,
accessibility, dialog interactions and preservation of unsaved fields in the
actual browser.

## Video title links, 08-Nov-2026

Imported the canonical export through the host receipt-checked APEX importer
into DEV `FREEPDB1`, workspace `ORAC`, application `10030`. Installed page 40
metadata confirms `TITLE` uses `#VIDEO_URL#`, link text `#TITLE#`, and
`target="_blank" rel="noopener noreferrer"`. The 22 administration tests and
recovery generation check passed. Rendered browser interaction was not checked.

The initial full lifecycle attempt stopped at the pre-ECO compilation assertion:
its earlier administration scripts had replaced ECO API contracts/bodies before
the later ECO controller could restore them. Restored the canonical ECO TAPI and
administration API specifications/bodies and variation API body, then recompiled
the administration bodies. Final owner metadata shows no invalid Chess objects or
compilation errors; the schema-qualified PGN validation smoke returned no error.
The host plugin status remains enabled with installation/readiness `success`.
The repeat-install ordering defect remains unresolved; use the host APEX importer
for this UI-only update rather than repeating full database deployment.

## Related video search source fix, 08-Nov-2026

The Opening and Gambit search handlers now use the Related videos region element
to find available choices. The dynamic content region has no widget, so the
previous handler failed before updating visibility. The recovery export was
regenerated from the canonical export.

The regression executes each exported handler after decoding both SQL string
layers, with a null region widget. It reproduces the previous error and passes
with the correction, covering case-insensitive title, creator and platform
substrings, no matches, clearing the search, replacement rows after a region
refresh, and preservation of linked rows. All **26 administration tests** passed;
ECO and recovery generator `--check` runs and `git diff --check` passed. A
repository-wide search found the corrected handlers only in the canonical and
generated recovery exports, with no remaining old handler.

The installed DEV app was backed up to `/tmp/chess-before-search-fix/f10030.sql`.
The host receipt-checked APEX-only importer then applied the same two handler
corrections to that fresh export, preserving other installed app settings. Import
completed for application `10030` in `FREEPDB1`. SQLcl metadata confirms corrected
handlers on both pages 11 and 21 and no invalid `ORAC_CHESS` objects. No database
controllers or schema changes were run. The import reset the existing browser
session; authenticated browser acceptance is pending sign-in. Other workflow
documentation remains accurate because existing search behaviour is restored.


## Related video submission race protection, 08-Nov-2026

Observed facts: the exported Opening and Gambit Link controls start asynchronous
`SUBJECT_VIDEO` requests. Previously, page submission was allowed before their
responses updated the subject version. The saved DEV export at
`/tmp/chess-before-search-fix/f10030.sql` contains the same callback and version
adoption path. Save only processes subject metadata and ECO associations; typing
in the video search does not itself link a video. The existing API acceptance
harness checks link/unlink versions and caller rollback, rather than browser
request ordering or cross-request persistence.

Derived conclusion: Save could submit the older observed version while a video
mutation was pending. Both pages now cancel page submission during that request
and reject overlapping video actions. Success payloads must contain a dialog URL
or a positive mutation version, with no error, before they are used. Request
completion releases the submission barrier after success or failure. API
transaction ownership and callback commit behaviour are unchanged.

The exported JavaScript regression exercises both pages with a delayed response:
submission is rejected before completion and allowed after adopting the returned
version. It also covers overlapping actions, error payloads, network errors,
unchanged unsaved fields and stale dialog responses. The generated recovery export
contains the same protection.

Unverified hypothesis: request ordering may explain the reported association
missing after Save/reopen. No authenticated reproduction, Link response trace or
persisted before/after state has yet established the cause of that report. The
source protection has not been imported or checked in the live browser. Required
acceptance remains: link an existing video, Save and reopen each subject type;
repeat with immediate Save during a delayed request and verify the association
from a subsequent request, including rendered desktop and narrow layouts.

Authenticated browser acceptance completed on 08-Nov-2026 in a separate Chrome
verification tab. On Gambit 124 (Queen's Gambit) and Opening 83 (Vienna Game),
`iCeLaNdIc` showed exactly three matching available videos. A nonmatching query
hid every available choice while the existing linked video stayed visible.
Clearing restored all 43 available choices on each page. Browser error logs were
empty after the checks. Desktop rendering of the filtered Opening region was
visually inspected. No records or video associations were changed. Narrow-screen
layout and live dialog/association refresh were not exercised; replacement-row
filtering remains covered by the executable regression.

## Starter catalogue repository checks — 10 November 2026

The immutable `2026_11_10_starter_catalogue` batch supplies 50 openings/systems,
40 gambits, 90 root mainlines and 100 additional named branches. The generator
validates complete initial-position PGN with bundled chess.js, reference ECO
codes, topological ownership, genuine divergence and a maximum of two parent
edges. Original released SQL and both previous runtime templates remain byte
identical. Source-level checks verify the bundled TSV hashes and every selected
source record against the per-entry provenance manifest.

The focused seed, starter-catalogue, ECO, administration and validator checks are covered
by `tests/test_orac_chess_seed.py`, `tests/test_orac_chess_starter_catalogue.py`,
`tests/test_orac_chess_eco.py`, `tests/test_orac_chess_administration.py` and
`tests/test_orac_chess_validator.py`.
The initial focused run passed 103 tests; after the terminal-result correction
the same focused suites passed 106 tests.
`tools/generate_seed.py --check` verifies both packaged batches and controller
registration. In a combined run including the schema suite, 110 tests passed
and two existing manifest assertions failed because the working tree already
declares `orac_chess.query`; those assertions still expect no capabilities.
This catalogue change does not modify that manifest or those assertions.

The authorised isolated-target acceptance route is documented in
`bootstrap-seeds.md`, with an executable replay/edit/history check at
`db/acceptance/verify_starter_catalogue.sql`. Fresh installation, direct replay,
edited-parent/conflict handling, rollback and browser/consumer acceptance remain
unverified. The managed DEV deployment evidence below covers the existing
installation only.


The first authorised DEV reinstall attempt exposed a packaging defect: source
move sequences lacked the terminal PGN result required by the database
validator. Before any successful history entry, the undeployed starter batch
was corrected to append `*` to all 190 instructional lines. Source PGN remains
verbatim in provenance; `packaged_pgn` records the complete input. Offline
validation now uses the bundled production PGN policy adapter (backed by
chess.js), with regression coverage rejecting missing terminal results in
opening roots, gambit roots and branches. This correction does not alter the
released bootstrap batch or either historical runtime template.


## Starter catalogue DEV deployment — 10 November 2026

Two consecutive managed `bin/orac-plugin.sh install --bundled orac_chess` runs
succeeded against DEV `FREEPDB1`; plugin version `0.3.0` passed readiness.
Post-install metadata showed 50 openings, 40 gambits, 190 variations and the
original 44 videos. The starter changeset has one `EXECUTED` history row;
there were zero orphan variations and zero invalid `ORAC_CHESS` objects.
APEX application `10030` was present. The second managed run succeeded without
replaying the recorded starter changeset. The successfully installed starter
SQL has not been changed since that deployment.

The import also required a narrow correction to the existing page 120 query
callbacks: `CHESS_QUERY_SUBMIT` and `CHESS_QUERY_READ` now use `ON_DEMAND` in
both canonical and recovery exports. The live APEX 24.2 process-point constraint
accepts `ON_DEMAND` and does not accept `AJAX_CALLBACK`. Callback, administration
and ECO regressions passed 38 tests; query logic and authorisation are unchanged.

A separate installed-source check, `verify_apex_sources`, still fails for page
120 `CHESS_QUERY_SUBMIT` with `PLS-00201: ORAC_CODE.RELATIONAL_QUERY_API must be
declared`. The separate Core query feature is not deployed or lacks the needed
grant in this target. The successful managed install/readiness result does not
establish that this query page works. Core query deployment or grant correction
is outside the starter catalogue change and was not performed here.

These managed reinstalls do not establish isolated fresh-install, direct replay,
user-edit/conflict, rollback or rendered browser acceptance. Those checks remain
unverified, including end-to-end APEX/query consumer behaviour.

### Variations view selector — 10-Nov-2026

Managed installation of Chess 0.3.0 succeeded and passed readiness checks in
DEV FREEPDB1, application 10030. Installed page 30 metadata confirms the native
View selector at sequence 5, Report at 10 and Variations Hierarchy at 20.
Authenticated desktop browser verification confirmed Report is selected after
page load and reload, switching to Variations Hierarchy hides the report, and
switching back restores the interactive report. No Show All tab is offered.
Narrow viewport verification was not performed. The 40 focused selector,
administration, ECO and callback tests passed, as did recovery generation
verification and `git diff --check`.

### Description completeness and Vienna reset — 10-Nov-2026

The managed Chess 0.3.0 installation succeeded and passed readiness checks on
DEV FREEPDB1. The additive description correction restored Vienna Game's
existing subject ID 83 to the packaged OPENING classification, canonical
description, no parent and exactly C25, as explicitly requested to replace its
earlier test metadata. Its three already canonical move lines were untouched.
The one blank ChessVibes video description was filled using its stable identity.
Post-install owner queries confirmed zero missing/whitespace descriptions among
50 openings, 40 gambits and 44 videos, and zero missing annotations among 190
variations. Before/after description checksums and aggregate row versions for
all non-target openings, all gambits, all variations and all non-target videos
matched. Vienna's version advanced from 22 to 23. The 72 focused description,
catalogue and seed tests, both released seed generation checks and whitespace
checks passed. Isolated correction acceptance and browser inspection were not
performed during this deployment.


## Continuation support repository checks — 10 November 2026

Approved additive `CONTINUATION` edges use the complete-parent UCI and position
prefix, a strictly longer legal child PGN and `branch_ply` equal to the parent's
half-move count. Existing `MAIN`/`ALTERNATIVE` behaviour is retained. Immediate
saves and retained-descendant checks route through the same private MLE-backed
validation operation; baseline and ECO TAPI paths, Java diagnostics, recovery
withdrawal and APEX line-kind help/LOV are included in the change.

The portable Node corpus passes 47 cases, including valid continuation and
wrong-prefix, equal, shorter, wrong/fractional/negative-ply and own-FEN rejection.
The original released branch constraint and table creation SQL are unchanged;
new controller `17_continuation.xml` runs after API compilation and before seed
controllers. Separate once-only DDL changesets add the wider validated check
before retiring the narrow check, and retain the additive support on rollback.
These continuation-specific checks are separate from the approved private
catalogue sync ledger and release application described below.

`db/acceptance/verify_continuation.sql` supplies rollback-only owner/child/FEN,
grandchild, alternative, ancestor-edit and atomicity acceptance through the public
writers. This script, Oracle compilation/migration, concurrency and rendered APEX
continuation maintenance have not been executed for this change. The comprehensive
catalogue sync uses its separately approved reconciliation design.


## Comprehensive catalogue runtime acceptance — 11 November 2026

The approved private catalogue ledger/API installed validly in DEV `FREEPDB1`.
Live rollback-only continuation acceptance passed, including new-child owner,
PGN/edge/FEN rejection and retained-descendant rollback on ancestor updates.
The full sync fixture harness passed actual creation/adoption, strict dry-run
transaction/sequence preservation, unchanged and version-only repeats, unchanged
source after local edits, independent field updates, user overrides, untracked
user relationships/parents, tombstones and dependent skips, deprecation, atomic
late failure and coordinated parent/child topology conflict handling. These
fixtures were rolled back; they do not certify a separate structural fresh install.

The complete read-only release plan completed in 11 minutes 54 seconds and
reported 5,018 creations, 55 existing relationship updates, 180 adoptions,
125 unchanged entries, 5,198 ledger entries and 71 protected-field/relationship
conflicts, with no deprecated keys. It performed no catalogue DML. The 5,198
payload entries are 128 openings, 612 gambits and 4,458 variation references;
100 original curated branches remain outside the payload and are preserved,
so the projected installed variation total is 4,558.

An initial full apply was cancelled after performance evidence showed repeated
whole-owner-tree validation for every inserted leaf. Its transaction rolled back:
metadata checks confirmed the original 50 openings, 40 gambits and 190 variations,
zero catalogue-ledger rows and no comprehensive release history row. Both TAPI
paths now capture insert/update intent before ID allocation. New leaves retain
all authoritative local checks and immediate parent foreign keys under the
aggregate lock; only the redundant scan of unchanged siblings is omitted.
Existing-node updates retain whole-tree validation. Both live acceptance harnesses
passed again after this invariant-preserving optimisation.

Final managed release completion, baseline preservation, full repeat results and
APEX browser evidence are recorded after the live application finishes. Until
then the plan counts above are projected, not installed counts. The source
coverage report separately records shorter-prefix omissions and the deferred
Lion's Jaw mapping; mapped source rows are not a claim that every row became a
new branch. The former 2,000-row hierarchy preview limit remains visible and the
interactive Report is the complete search route.


### Query Chess layout deployment — 12-Nov-2026

Two consecutive managed `bin/orac-plugin.sh install --bundled orac_chess`
runs succeeded on DEV FREEPDB1, with readiness passing. The separate
`bin/orac-plugin.sh check orac_chess` also passed. Installed APEX metadata
confirms application 10030, parsing schema ORAC_APX_PUB, page 120 native
P120_QUESTION textarea and ASK_CHESS button with Defined by Dynamic Action.

The installed-source acceptance check still fails on CHESS_QUERY_SUBMIT with
PLS-00201 for ORAC_CODE.RELATIONAL_QUERY_API. Read-only SYSTEM metadata confirms
neither RELATIONAL_QUERY_API nor RELATIONAL_QUERY_WORKER_API exists in
ORAC_CODE; the APEX API grant is absent too. Thus the layout deployment does
not make querying operational. Core query deployment, live dataset review and
enablement were not performed by this UI deployment.

Browser navigation reached the application's login page after import. Rendered
layout and authenticated query acceptance therefore remain unverified pending
fresh authentication. Local callback and administration regression evidence
remains separate from this live installation evidence.

### Query Core deployment and prose implementation — 12-Nov-2026

The user-authorised query-only DEV release applied 34 new Core changesets
through the existing deployment runner filtered by `relational_query`. The
canonical controller paths and changeset identities were retained; unrelated
pending Core migrations were not applied. Both ORAC_CODE query package
specifications/bodies are VALID. The APEX query API is granted to ORAC_APX_PUB;
the worker API is granted to normal ORAC. Installed APEX source validation now
passes 92 sources, resolving the previously recorded missing-API failure.

Two managed Chess installation runs succeeded. All 12 query projections are
VALID. The acceptance PL/SQL executed as ORAC_PLUGIN verifies all 12 READ
grants and the excluded-column boundary. SYSTEM's ALL_TAB_PRIVS returned zero
for grants between other owners; DBA_TAB_PRIVS and the actual consumer checks
confirm the grants exist. That visibility difference was not a grant defect.

The normal registration API registered metadata version 2 with manifest hash
`ec7c532bca41d69a959f4ae998e071216c78236e7ef8361ca9030f9b12c2a9fb`.
The dataset remains unverified and query execution remains disabled. Review
inspected 128 openings, 612 gambits and 4,558 variations; exposed description
and PGN values fit within the 1,000-character bound. Of 740 descriptions, 739
match the pinned comprehensive catalogue; the preserved live Queen's Gambit
record contains D06. Of the PGN values, 4,508 match the comprehensive source
and 50 are preserved earlier lines with chess-token contents. This content
inspection does not establish live model accuracy or semantic correctness.

Live metadata collection as ORAC_PLUGIN sees all 12 view projections but
returns zero keys and zero relationships because base-table constraint
metadata is not visible to that consumer. The release gate remains closed
pending a reviewed architecture decision for exposing only projected
constraint metadata; broad dictionary or base-table grants were not added.

Local implementation adds separated catalogue/general-knowledge prose,
bounded synthesis, compatible result fields and literal APEX/chat presentation.
Those source checks are separate from deployment acceptance. No live model,
chat query, authenticated APEX queue workflow, isolated fresh installation or
rollback acceptance has completed. Browser navigation requires a fresh login
after reimport. Orac was stopped at baseline and remains stopped.

### Query reviewed snapshot and live backend checkpoint — 12-Nov-2026

Subsequent user approval selected a reviewed Core snapshot and authorised the
reviewed pending Core migrations. Those migrations were applied through the
managed runner. The two APEX knowledge query package lifecycle joins were
corrected to use the approved CODE registry projection, which exposes removal
state; their bodies compile. Core query recompile/validity guards now run on
every managed update. No new metadata table, broad dictionary privilege or
base-table grant was added.

The actual installed dictionary review produced 12 view signatures, 23 projected
keys and 33 explicit relationships. The snapshot review ID is
`c40c507e-cea8-4d2e-af5a-73688c3bf946`, with canonical digest
`59b492b1acffba84517d7c897a5f5ed52b56d1afb0e4664c31a025aa0966e279`.
The existing catalogue evidence was populated through the authorised review
operation, verification passed and query execution was enabled. Runtime now
checks bridge-visible signatures against that review and retrieves projected
constraints through the fixed CODE worker API. Enabled runtime manifest loaders
also now apply authoritative registry enablement while preserving the packaged
disabled installation default and manifest hash.

A live backend request using the configured Ollama connector completed in
approximately 60 seconds, returned five real Evans Gambit records and supplied
both catalogue and general-knowledge prose sections with the expected review
provenance. Synthesis took approximately 13 seconds. This is direct backend
acceptance, not authenticated browser or APEX queue acceptance. One generated
general-knowledge sentence incorrectly called the bishop capture forced;
synthesis instructions now explicitly distinguish a gambit offer from optional
acceptance and require “if accepted” where appropriate. A prompt-contract
regression protects that instruction, but does not prove model semantic accuracy.

The managed query worker was verified running. The user-owned private runtime
directory under `var/run/orac` is selected with ORAC_RUN_DIR; use the same value
for start, status and stop so they locate the same runtime state. The standard
/run/orac default remains unchanged. Authenticated APEX queue/browser workflows,
rendered desktop/narrow layouts, isolated fresh-install and rollback acceptance
remain outstanding at this checkpoint.


A subsequent live question, “Which openings are explicitly linked to the Evans
Gambit?”, executed a correct EXISTS/join query and returned Italian Game
(opening ID 196), but synthesis incorrectly denied that any explicit link was
present. The explanation input had omitted SQL/binds and therefore lost the
selection context when only opening columns were projected. The repaired
bounded evidence now includes the validated canonical SQL and scalar binds
inside the same 32 KiB limit. If that context cannot fit, the service returns
the successful table without synthesising context-free prose. Instructions
also preserve nonempty matching associations and avoid unsolicited dates or
biography. This source repair and its deterministic adapter tests require a
fresh live-model check; semantic correctness is not inferred from test success.

### Query release backend and signed-chat acceptance — 12-Nov-2026

The reviewed full Core deployment reported 53 changeset executions including
recurring guards. The APEX knowledge lifecycle join repairs compile, and the
reviewed snapshot remains loaded and verified with query execution enabled.
The managed query worker is active. Production plugin routing now uses its
explicit dedicated semantic Ollama embedding profile instead of constructing
a non-semantic hash test fixture. Cache identity includes routing scope,
provider, endpoint fingerprint, real model, dimensions and profile version.

Signed chat with existing explicit Chess addressing selected the Chess query
capability at score 0.7656 and returned the catalogue-backed Italian Game
relationship, supporting table and SQL. The measured unaddressed relationship
question scored 0.6558 and followed clarification; “What is the Evans Gambit?”
scored 0.5830 and followed ordinary-chat fallback. Existing confidence thresholds,
explicit-address policy and arbitration were preserved; no matching shortcut
or threshold reduction was added.

Direct backend checks rejected the unrelated France question as unsupported
and returned an accurate no-match catalogue result for an absent gambit. A
later explanatory Evans query returned 47 real rows with `complete_clipped`
prose correctly describing b4, the Italian Game and C51 from supplied evidence.
The model returned no separate general-knowledge text. Both renderers now
retain the General chess knowledge heading for successful synthesis and show
“No supplementary general chess knowledge was used.” when that field is empty;
this is a host-authored indication of the empty supplementary field, not a
new model-generated claim. Clarification, unsupported and failed synthesis
responses do not show that successful-answer note.

These are backend and signed-chat checks, not authenticated APEX submission,
queue completion/readback or rendered page acceptance. Browser access still
requires a fresh login. Desktop/narrow visual checks and isolated fresh-install
and rollback acceptance remain unverified. Model samples demonstrated factual
errors earlier in this release, so successful operational checks and revised
prompts do not establish a general semantic-correctness guarantee.

### Final renderer import checkpoint — 12-Nov-2026

The dedicated production routing profile uses local Ollama Nomic embeddings
with 768 dimensions. Measured canonical scores were 0.6558 for the ordinary
relationship question, 0.5830 for the exact unaddressed Evans explanation,
0.4381 for unrelated France and 0.7656 for the explicitly addressed Chess
relationship question. Signed TCP chat selected `orac_chess.query` through
existing explicit-plausible arbitration for the addressed question and returned
the truthful Italian Game association, evidence table and SQL. The handled
reply did not invoke an additional conversational synthesis pass. Its transport
usage counters were zero; that does not mean the underlying query generator
and explanation provider made no model calls.

After the full Core deployment and package repairs, both query APIs are VALID
and installed APEX source validation passes 92 sources. The only remaining
invalid object recorded by the final Core check is the pre-existing KN_SCOPE_BD
baseline object. France was unsupported with empty answer sections. The absent
gambit returned zero rows and a correct catalogue no-match explanation; its
previous supplementary formatting-limit text prompted the instruction repair.
The final Evans backend sample returned 47 rows, `complete_clipped`, correct
b4/Italian Game/C51 prose and an empty supplementary field, now represented by
the fixed successful-answer placeholder in both renderers.

The final managed renderer import correctly refused while Orac held the live
runtime lock. The runtime was stopped through its supported lifecycle before
the managed import succeeded. The manifest fingerprint is unchanged; restart
and post-import gate/worker checks are distinct from the import result. Use
the same private ORAC_RUN_DIR value for start, status and stop. Sign in again
after this final application import to inspect the rendered page.

Local release regression coverage passes 318 tests and 28 subtests; recovery
export consistency and scoped whitespace checks pass. Authenticated APEX queue
submission/completion/readback and desktop/narrow visual acceptance remain
unverified because browser access still requires login. Isolated fresh-install
and rollback acceptance were not run. These remaining gaps prevent a claim of
complete end-to-end acceptance.


Post-import confirmation: Orac restarted successfully from the private runtime
directory. The managed relational-query service reports running, an active lease,
a current tick and no last error. Consumer inspection after import still loads
12 views, 23 keys and 33 relationships for the unchanged reviewed manifest.
The coordinator's final focused subset passed 282 tests and 28 subtests; the
implementer's broader eleven-module suite passed 318 tests and 28 subtests.
The CLI `check` command correctly refuses while the governed runtime holds its
execution lock; the final managed import itself passed readiness before restart.
Browser authentication remains the handoff needed for queue and layout checks.

The balanced workflow reused the approved planner specification
(gpt-6.1-sol, medium) and implementation assignment (gpt-6.1-sol, low).
Independent review was disabled and a separate tester was not configured;
implementation and coordinator verification above are not independent review.

## Strategy release verification — 13-Nov-2026

Development `FREEPDB1` was verified through mapped `orac` inspection and
`orac-db` provisioning connections. The managed bundled Chess installer
completed the strategy deployment and a second install successfully, both
passing readiness. All 740 installed strategy text SHA-256 hashes match the
immutable overlay after the second install. The originally running Orac runner
was restored through its existing `var/run/orac` runtime directory; the TCP bridge
on `127.0.0.1:8765` is ready. No production deployment occurred.

- 128/128 opening/system and 612/612 gambit rows contain strategy. Installed
  word bounds are 88–130 and 84–130 respectively.
- Existing owner identities, names, types, parents and descriptions, and
  variation identities, ownership, parents and move text have identical
  before/after checksums; maximum existing description length was 267 and
  maximum PGN length 204, within the complete checksum input bound.
- All Chess objects are valid with no compilation errors. Application 10030
  remains `ORAC_CHESS_ADMIN`, parsing schema `ORAC_APX_PUB`. APEX metadata
  confirms Description/Strategy sequences 12/13 on P11 (Parent follows at 14),
  and 11/12 on P21. Coordinator browser verification confirmed authenticated
  desktop P11/P21 Description → Strategy → blank spacing → existing data.
  P21 at 390×844 with navigation collapsed wraps readably and scrolls; reload
  retains strategy. Browser checks did not edit/save records; writers were
  exercised through the installed API. Narrow P11 was not separately inspected.
- Opening/gambit query text projections contain all strategy evidence. The
  rollback-only API suite also proves a 4,000-character fixture is projected
  as 2,000 characters with `strategy_truncated=Y`. Dataset metadata is version 3.
- `tests/test_orac_chess*.py`: 158 passed, including deterministic historical
  output, immutable release preservation, exact-position equivalence, all
  740 legal reference replays, pawn-break origins/paths/targets and blocked
  bishop-ray assertions.
- `db/acceptance/verify_strategy.sql` passes adopted first initialisation,
  legacy opening/gambit and ECO writer preservation, explicit null clears,
  source null, absent fields, local edits, upstream updates, reruns, stale
  versions, tombstones and failed-batch atomicity. Fixtures are rolled back.
- The final pre-deployment plan proposed 740 updates, no creations, no
  relationship/parent/owner edge changes and no validation failures. Thirteen
  existing records retained 71 user override details (mostly ECO relationships
  and one description); strategy did not overwrite these changes.

Only the maintained `ORAC_CHESS` schema was available; no isolated fresh-install
target was provisioned or destroyed. Fresh-install execution remains outstanding.
The install order explicitly keeps the legacy opening view through the immutable
historical description seed, then installs the strategy projection and catalogue
API before catalogue releases. The historical description acceptance script is
a check of that legacy lifecycle stage, before the strategy projection.

Strategy prose is original feature-assisted Codex content with targeted editorial
refinements and explicit source/PGN/FEN provenance, not 740 independent human or
engine reviews. Identical reference-position equivalence is recorded in the
overlay rather than inventing differences between equivalent names.


## Query gate renewal and authenticated APEX proof — 13-Nov-2026

The Strategy release changed the installed dataset to metadata version 3 and
manifest fingerprint `3af7a84a79a73a71abffa48479c73c110da3f1af590f6c900244bffe5f3a7fc8`.
The catalogue correctly reset `verified_yn` to N, while retaining the older
version-2 evidence for history. Query submission therefore had no eligible
verified dataset. Source implementation and an earlier successful version-2
backend check did not establish readiness after this release.

The authorised operator reviewed all 740 live strategy values (128 openings
and 612 gambits): every value matches the immutable strategy overlay, and the
maximum length is 869 characters, within the 2,000-character projection bound.
The strategy evidence SHA-256 is
`8b9413b532c0abeb9e7282d36a55e8cf2403156ca004604c5b93dde63fe3e3e3`.
The renewed snapshot was generated from actual installed column/dependency and
enabled, validated PK/UK/FK metadata. It contains 12 views, 23 keys and 33
relationships, review ID `1a90ad21-ec6b-4595-9ceb-c037c1e7457e`, canonical digest
`a8a2bd8f7a88031bb28b0c0bada7dfffa7eb323904b21b104c73973b8c491453`.
The exact version-3 identity was verified through the existing Core API view;
consumer inspection loads the complete reviewed metadata. No gate bypass,
broader grants, source rollback or Strategy release reversal was used.

Authenticated ORAC_ADMIN browser acceptance on application 10030 page 120 now
passes: submitting “What is Evans Gambit?” shows queued status and disables the
button; the managed worker processes request 21; Core records COMPLETED with
`answer_status=complete_clipped` and the new review ID. The same browser session
retrieves and renders 47 rows, a catalogue explanation of the b4 pawn offer,
both labelled prose sections, the explicit no-supplementary-knowledge note and
the evidence-limitation notice. The Ask Chess button becomes available again.
This proves the APEX submission, worker and result-delivery path for the tested
request, rather than only an internal backend call. Desktop screenshot evidence
was captured separately. Narrow layout, cross-session browser denial and
isolated fresh-install/rollback acceptance remain separate outstanding checks.

Every future query projection or manifest version change must renew the live
review for that exact identity before query availability is reported as ready.
A successful managed plugin install alone does not establish that review.


### Overview query and supporting-record presentation source — 13-Nov-2026

The supplied overview result contained 47 joined variation records and 16
columns, repeating entity prose and strategy. Query-generation instructions now
request entity text evidence directly for definitions, reserving related
opening/ECO/move joins for questions that ask for them. Ambiguous entities and
explicit list/variation requests retain their records; no deduplication or
arbitrary first-record workaround was added.

Page 120 keeps the full unchanged returned table inside Supporting records (N)
while displaying the two prose sections first. The native disclosure starts
closed for actual prose and opens for unavailable synthesis or absent actual
answer text. A supplementary placeholder alone is not actual prose. SQL remains
in its own closed disclosure. Readable-width wrapping cells scroll horizontally
inside a labelled keyboard-focusable region. Both exports carry the update;
the recovery export was regenerated.
Metadata version 3, reviewed projections, manifest fingerprint and review state
were not changed by this source update. Local focused query/APEX/admin/strategy
checks passed 136 tests. The final full regression run passed 325 tests and
28 subtests; recovery consistency, compilation and scoped whitespace checks
also passed. Deployment and fresh live/model/rendered evidence must be recorded
separately.

### Compact query live deployment — 13-Nov-2026

The configured live model answered “What is the Evans Gambit?” with one row
and five columns (NAME, DESCRIPTION, DESCRIPTION_TRUNCATED, STRATEGY,
STRATEGY_TRUNCATED), using a name filter on the single text view without joins;
synthesis completed without clipping. The explicit variation-list question
returned all 47 requested rows and two columns (NAME, LINE_KIND) through the
requested gambit-to-variation join, without deduplication. The managed import
initially refused the active governed runner; after stopping Orac through its
private-runtime lifecycle, installation and readiness passed and Orac restarted.
Post-import consumer checks retain metadata version 3, the same 3af-prefixed
manifest hash, verified review and 12 views/23 keys/33 relationships. No schema
or data deletion was performed. Source validation passed 325 tests and 28
subtests, with recovery and scoped whitespace checks passing. Browser reload
requires a fresh login and was left for handoff; the compact rendered layout
has not yet been visually verified.

### Opening Gambit descriptors and details drawer — 13-Nov-2026

The maintained application export and regenerated recovery export now show
Opening Gambit names and description previews instead of identifiers. The
name's declarative APEX link clears page 22 and supplies its protected hidden
`P22_GAMBIT_ID`; page 22 uses the same business authorisation scheme and page
protection as the existing maintenance pages. Its read-only Gambit Details
right drawer reads only `chess_gambit_v`, escapes the name and every chunk of
the full description and strategy, preserves line breaks, and handles an absent
record. Close cancels the dialog without submitting the parent. Page 21 Gambit
maintenance, the opening's link API and row-version handling are unchanged.

Repository dependency searches cover the maintained/recovery exports, tests,
generators and plugin documentation. `GAMBIT_ID` remains an internal join,
primary-key, link-target and association API value. `P11_LINK_GAMBIT_ID` remains
compatible with its existing LOV and processes, while its visible label is
**Gambit** with Link/Unlink help. Other pages' Gambit Id and Link Gambit Id
labels belong to separate maintenance workflows and are outside this change.
No schema, grants, API or application identity change is required.

Validation performed:

- `.venv/bin/python plugins/orac_chess/tools/generate_mle_recovery.py`
- `.venv/bin/python plugins/orac_chess/tools/generate_eco_apex.py --check`
- `.venv/bin/python plugins/orac_chess/tools/generate_mle_recovery.py --check`
- `.venv/bin/python -m pytest tests/test_orac_chess_opening_selector.py tests/test_orac_chess_administration.py tests/test_orac_chess_apex_callbacks.py -q`
  — 36 passed.

These checks validate packaged definitions, escaping and authorisation contracts;
rendered behaviour remains unverified. Before UI acceptance,
verify normal and narrow widths, long/multiline and missing text, absent records,
checksum rejection for tampered IDs, and name links opening the right drawer.
Verify Close preserves an unsaved Opening form and the selected Opening Gambit
view, and that Link/Unlink retain existing locking behaviour. Existing saved
reports should not offer the hidden identifier as a visible column.

The user-authorised DEV import completed through the receipt-aware host importer
into `FREEPDB1`, workspace `ORAC`, application `10030`, parsing schema
`ORAC_APX_PUB`. The live export was backed up under
`/tmp/chess-gambit-import-20261113`; only the Gambit report, its selector and new
page 22 were patched into that backup. Post-import export comparison, normalising
APEX ID offsets, confirmed all 22 unrelated page definitions were preserved.
Unrelated pending repository changes were excluded. The standard display-name
prologue preserved **Orac Chess Administration** under the host alias override.

Installed metadata confirms a numeric `GAMBIT_ID` with hidden display type
`HIDDEN_ESCAPE_SC`, visible escaped Name/Description columns, the name link,
page 22's modal/right-drawer option, protected hidden item and zero drawer
processes. Host SQLcl verified the installation receipt matches the application;
the installed report SQL parses and the drawer renderer compiles without
executing it. Orac was stopped for the maintenance lock and restarted with its
TCP bridge ready. Browser verification reached login after the import reset the
session; authenticated visual/workflow checks above remain outstanding.

The first staging attempt encountered `SP2-0310` because the Oracle container
could not read the copied export; staging permissions were corrected. Import
validation then exposed missing required report-label metadata and an invalid
`HIDDEN` column data type. Failed imports rolled back; the source, recovery and
regression assertions were corrected to retain a label and use numeric type
with `HIDDEN_ESCAPE_SC`, then the final import completed without SQL errors.

### Query Chess status-read recovery — 13-Nov-2026

Page 120 now retries transient status-read failures at most twice per query,
after two then four seconds, using the existing request ID. Successful polls
do not reset that budget, retries count towards the 100-read limit, and the
Ask Chess action stays disabled throughout. Submission is not automatically
retried. Authentication, access, APEX response, parse, cancellation and other
non-transient failures stop immediately with safe reload/sign-in guidance;
raw response bodies and operational errors are not displayed.

Validation passed 32 focused tests with
`.venv/bin/python -m pytest -q tests/test_orac_chess_apex_callbacks.py tests/test_orac_chess_administration.py`.
These include both exports, retry eligibility and exclusions, the total retry
budget, same-ID reads, busy-state restoration, stale timers and the read limit.
The recovery generator `--check` and scoped `git diff --check` also passed.

The receipt-aware managed DEV import applied only page 120 from a live backup.
Post-import export comparison, normalising APEX ID offsets, confirmed that only
page `00120` changed and all other page definitions and the page inventory were
preserved, including the new Gambit Details drawer. Dataset metadata remained
version `3` with verification flag `Y`.

Authenticated browser acceptance remains pending a fresh login. The local
callback tests and installed export comparison do not establish a rendered
browser or live retry-workflow pass.


### Shared-gambit reliability checks — 13-Nov-2026

Transient correction feedback now includes the rejected SQL/binds and a safe
validator explanation, with one correction maximum. Generation explicitly
forbids semicolons and other excluded constructs and requires exact declared
views. The known nested-query false denial was repaired by nearest-local-scope
column resolution; alias shadowing, local ambiguity and non-correlatable
boundaries remain fail-closed. Ordinary column qualification preserves the
existing ORDER BY output-alias and exact reviewed CONNECT BY exceptions.
No grants, schema objects, dataset gate or SQL grammar were broadened.

An initial five-run configured-runtime batch completed five queries and
returned the three correct distinct opening pairs for Queen's Gambit. After
additional qualification/shared-relationship guidance, an intermediate batch
completed one of two runs; the other was denied SQL_SYNTAX after its correction,
without the raw candidate having been captured then. A later instrumented
actual-runtime sample and three generation-only samples did not reproduce that
forbidden-token failure. No speculative normalization was introduced.

After the lexical-scope repair, the final fully captured actual-runtime batch
completed five of five requests on their first generation attempts in
15.84–16.04 seconds. Every request returned three openings: Queen's Gambit,
Queen's Gambit Accepted and Queen's Gambit Declined. SQL used the reviewed
opening-gambit junction with an EXISTS condition requiring the same gambit and
a different opening ID; no singleton relationships were included. Raw diagnostic
candidates were retained only in private /tmp evidence, not production audit.
The final shared-query batch preceded only the hierarchy-specific prompt
compatibility exception; that exception does not affect this question.
Authenticated browser verification still requires a fresh valid APEX session;
no authentication or session checks were weakened to accommodate an expired one.

### Authenticated query verification — 13-Nov-2026

Two consecutive browser submissions of the page's shared-gambit example
completed successfully (requests 47 and 48), displaying prose above initially
collapsed supporting records and SQL. The evidence and SQL disclosures opened
correctly; the first query returned the three distinct Queen's Gambit opening
pairs. A third submission was rejected before queue insertion. Its database
session still had future idle/lifetime limits, while reload required login.
The access log recorded a separate app-1042 login immediately before that
rejection, and the user confirmed using another Orac app during the test.
Apps 10030, 1042 and 1043 share the workspace authentication cookie. This
supports a superseded browser-cookie/session explanation; it is not evidence
of SQL generation failure or ordinary timeout expiry. An isolated fresh-login
browser run was needed to distinguish that interruption. No authentication
controls were changed.

The subsequent isolated authenticated run completed three consecutive instances
of the shared-gambit example (requests 52–54), followed by “What is the Evans
Gambit?” (request 55), without a status or submission failure. The example
answers named the same three Queen's Gambit openings. Evans returned one
supporting row and separate catalogue-grounded and general-knowledge prose,
including the correct b4 offer and an explicitly conditional acceptance.
The disclosures start collapsed and open correctly. Desktop and 390-by-844
layouts were visually inspected; the temporary viewport override was reset,
debugging was disabled, and the authenticated Evans answer was left visible.
The reviewed dataset remained metadata version 3 with verification flag Y.
These passes do not establish elimination of the earlier uncaptured stochastic
SQL_SYNTAX denial or prove the exact cookie value changed during the interrupted
run. They do establish successful live prose and supporting results in a stable
authenticated session.

### Query-page navigation warning — 13-Nov-2026

Page 120 now explicitly sets Warn on Unsaved Changes to No. Its question field
is transient query input, not a maintenance form requiring Save. The canonical
and generated recovery exports carry the native page property; no application-
wide warning handler or maintenance-form behaviour was changed. The 32 focused
APEX checks and recovery consistency check passed. A receipt-aware DEV import
changed only this property in a fresh live application backup. The post-import
export comparison confirmed every other page and all other page-120 definitions
were unchanged. After a fresh login, changing the question to “What is the
Halloween Gambit?” and clicking Openings navigated directly to page 10 with no
JavaScript navigation dialog present. No question submission or catalogue data
edit was needed for this check.

### Prose flow without duplicate record counts — 13-Nov-2026

Successful non-empty query results no longer display a separate row-count
message above the prose. Supporting records (N) retains the count; zero-match
and truncation notices remain. Both exports were updated, with 32 focused checks
and recovery consistency passing. A managed DEV import changed only that status
expression, confirmed against a fresh post-import export. An authenticated Evans
Gambit query displayed the catalogue prose directly, Supporting records (1),
and SQL disclosure without “1 row returned”. Other page definitions, including
the query-page navigation-warning setting, were preserved.

### Query progress encoding and disclosure affordance — 13-Nov-2026

All four query progress messages now use ASCII dots rather than a Unicode
ellipsis, avoiding the three replacement characters found in the installed
export. Supporting records and SQL remain native details/summary disclosures,
styled with the live theme's link colour, underlining, pointer cursor, native
open/closed markers, hover emphasis and a visible keyboard-focus outline.
The canonical/recovery exports and existing retry-message assertion were updated;
32 focused checks and recovery consistency passed. The managed DEV import was
verified against a fresh export: only page 120's CSS and progress punctuation
changed, with all unrelated definitions preserved. Authenticated visual checks
remain pending sign-in.

### Editorial seed deployment — 13-Nov-2026

The user-authorised DEV deployment used the managed bundled Chess installer in
`FREEPDB1`. Target identity was checked through mapped `orac` inspection and
`orac-db` provisioning connections. Administrative SQLcl access was needed for
private Chess data and Liquibase history, which the runtime connection cannot
read. Host SQLcl required execution outside the network-restricted sandbox.

The read-only preflight proposed 740 updates, no creations or relationship/edge
changes, and no validation failures. Existing overrides on 13 records were
preserved. The active Orac runner was stopped to release its maintenance lock;
the managed install succeeded and passed readiness. The runner was restored
using its existing `var/run/orac` directory, with the TCP bridge ready on
`127.0.0.1:8765`.

Post-deployment snapshots verified all 128 opening/system and 612 gambit
strategies exactly match `2026_11_13_editorial_catalogue`, including blank-line
paragraphs. All other owner fields and all 4,558 variations were unchanged.
All 462 prior Liquibase checksums were preserved; the new editorial changeset
was recorded as `EXECUTED`. The existing run-always opening projection and
strategy recompile entries became `RERAN` without checksum changes. No Chess
objects were invalid.

The installed-API `verify_strategy.sql` acceptance suite passed and its fixtures
were rolled back, including multiline source updates, reruns and local override
preservation. A subsequent read-only catalogue plan reported zero creations,
updates, validation failures and ledger changes. Private before/after snapshots
and the installer log are under `/tmp/chess-editorial-deploy-20261113/`.
This verifies the existing DEV upgrade; isolated fresh installation and new
authenticated browser checks were not performed. Query-table whitespace
rendering remains unchanged.

### Browser PGN viewer — 14-Nov-2026

Added local browser replay to existing application `10030` (`ORAC_CHESS_ADMIN`,
workspace `ORAC`, parsing schema `ORAC_APX_PUB`) on Opening11, Gambit21, read-only
Gambit Details22 and Variation31. Opening11 and Gambit21 have a **PGN Viewer** selection in their
region display selectors. Gambit21 also groups Synopsis, ECO Codes and Linked
openings; related ECO context stays within ECO, and related videos stay visible.
Variation31 and Video41 use the same slide-out drawer template as Gambit
Details22, preserving their existing form processing and close-dialog actions. Existing maintenance controls, ECO disclosures and authentication and
authorisation definitions were preserved. No schema change, grant or new role
restriction was introduced.

The APEX-only update used the existing receipt-aware host installation boundary,
under the governed maintenance lock, targeting verified `orac-db/FREEPDB1`. The
configured Orac runner was paused for imports and restored afterward. Mapped
`orac` inspection confirmed its identity but cannot read private catalogue views;
mapped `orac-db` administrative access was therefore used for bounded acceptance
and data comparisons. Host execution outside the network sandbox was required.
Before/after snapshots contain the same 4,558 variations, 226,760 PGN characters
and exact SHA256 hashes of every PGN (maximum installed PGN length204 characters,
so the 4,000-character hash input covers each complete value). Snapshots are
under `/tmp/chess_viewer_pgn_before.txt` and `/tmp/chess_viewer_pgn_after.txt`.

Installed source parsing passed97 sources with
`db/acceptance/verify_apex_sources.sql`. The read-only
`db/acceptance/verify_pgn_viewer.sql` suite executed the installed callback and
verified selected-PGN fidelity, metadata without PGNs, unrelated-subject denial
and invalid numeric-identity denial. It created no catalogue fixtures or schema
objects. Focused regression tests passed49 tests across viewer packaging,
administration, Opening selector/drawer contracts, continuation, strategy and MLE runtime. Browser model tests cover
21 cases; renderer/navigation tests cover bounded/direct navigation, flip/reset,
independent instances, failure clearing, idempotent disposal and serialized
renderer operations. Adapter tests verify stale AJAX replies, abort/disposal and
removed-dialog cleanup. All36 installed application static files matched the
repository bytes across168 SHA256-checked chunks. Viewer/ECO/MLE/recovery generation checks are deterministic.

Authenticated browser checks verified actual installed catalogue examples.
Black Lion's principal is eight half-moves with `4.f4`; its Lion Claw continuation
loads the complete independent14-half-move PGN at its branch position. Direct
selection, navigation and orientation changes displayed correct pieces and move
highlighting. Alien Gambit is the Caro-Kann line
`1.e4 c6 2.d4 d5 3.Nc3 dxe4 4.Nxe4 Nf6 5.Ng5 h6 6.Nxf7`, eleven half-moves.
Gambit21 displayed its final `6.Nxf7`, and reloading left exactly one viewer.
Opening11's existing linked Gambit Details22 drawer displayed that same complete
line and closed correctly. Variation31 previewed the stored line; changing its
unsaved PGN to invalid input cleared the board and disabled navigation. Cancel
and reopen restored the original eleven-half-move PGN, confirming preview did
not persist the edit. Existing Save controls remained present; ECO B07 disclosure
continued to expand.

The standalone fixture also verified focused arrow-key navigation, flip,
invalid/empty clearing, repeated destruction/remounting and two independent
viewers. Its synthetic sequences are development fixtures, not catalogue
assertions. Initial browser checks found escaped static-region HTML and
concurrent renderer queues; explicit HTML output and serialized rendering with
deferred disposal corrected those paths. Content-addressed asset directories
invalidate the complete relative module graph after a source change, preventing
stale browser code from surviving an APEX import. Automated coverage protects
all three paths. Final authenticated browser checks after content-addressed
asset deployment confirmed correct principal-line selector synchronisation,
rapid move navigation and clean rendering without the earlier queue warnings.
The new Variation31/Video41 drawer layouts still require a final authenticated
visual check; earlier preview/cancel behaviour was exercised before their
template conversion, and their processing remains unchanged.

No fresh database installation is required for this additive browser/APEX feature.
A complete fresh plugin installation, persisted Save operations and exhaustive
4MiB input/performance checks were not performed for this change.

## Current seed refresh verification

Run `.venv/bin/python plugins/orac_chess/tools/refresh_seeds.py --from-snapshot
plugins/orac_chess/seed/current.json --check` from the repository root (as one
command). `tests/test_orac_chess_seed_refresh.py` checks deterministic lossless
CLOB packaging, dependency ordering, refusal before writing, read-only transaction
closure, stable ledger keys after rename, and reachability of every current seed.
The content-source repeat acceptance SQL now proves matched updates and a second
unchanged rerun, rolling back its fixture. Run it only against an explicitly
approved disposable or DEV target; ordinary export never executes it.

A real fresh-install and upgrade Liquibase acceptance run still requires a
separately approved disposable target. Python checks do not establish Oracle
compilation or complete installation behaviour.

### Interactive report entity names — repository verification (14-Nov-2026)

The canonical administration export and generated read-only recovery export
bind 14 related entity columns across 10 interactive reports to native escaped
report LOVs. Shared Opening, Gambit and Variation LOVs select name/ID pairs from
`chess_opening_v`, `chess_gambit_v` and `chess_variation_v`. Repository tests
check all bindings and preserve raw numeric keys and existing Edit links.
The report queries and default report column lists remain unchanged.

Import and authenticated browser verification remain pending deployment
approval. After import, check all ten reports for names, null parent values,
existing Edit navigation, saved reports, filters, sorting and downloads;
verify HTML in names is escaped. Source checks do not establish rendered
behaviour or name-based search/export semantics.

The 14-Nov-2026 current snapshot was refreshed from a coherent read-only capture
through the explicitly authorised `orac_apx_pub` saved connection, verified as
`ORAC_APX_PUB` in `FREEPDB1`. It contains 31 publishers, 500 ECO codes, 128
openings, 612 gambits, 4,558 variations and 46 videos, with 2 video/opening links,
3 video/gambit links and no video/variation links. Both new Alien Gambit videos
are included with their direct gambit association: Gotham Chess's “The Alien
Gambit” (`S6dozy6euxc`) and ChessCenturion's “CRUSH The Alien Gambit With This
Simple System” (`lP6BgSkOPlY`). Gotham Chess's live Notes value `IM` is retained.
The private identity ledger was not read; existing keys were reused from the
reviewed snapshot by exact owner/name. No database writes or deployments were
performed during capture.

The new optional `--sqlcl-connection` CLI adapter has fixture coverage for target
verification, full Unicode/CLOB results and refused partial/error output. Its
separate end-to-end live CLI run was not completed; the successful coherent
capture above used the equivalent read-only SQLcl capture script. Snapshot
replay and generated-file checks run locally without a connection.


### Variation drawer selector and Explorer name — 14-Nov-2026

The repository application display name is now **Orac Chess Explorer** in the
manifest, canonical export, recovery export and current user documentation.
Application ID `10030`, alias `ORAC_CHESS_ADMIN`, workspace `ORAC`, parsing schema
`ORAC_APX_PUB` and existing access controls are retained. Historical evidence
above records the names used at the time.

Variation drawer 31 now has the native **View** region display selector with
**Variation details** as the opening selection, followed by **ECO Codes** and
**PGN Viewer**. Show All and remembered selection are disabled. The related ECO
context remains hidden and the inline ECO editor remains outside the selector.
The selector uses a distinct component identity from the recovery export's
runtime-withdrawal status region. Existing save, delete, cancel, preview and
close/refresh behaviour is preserved in the page definitions.

Source verification completed:

- `generate_viewer_apex.py --check`, `generate_eco_apex.py --check` and
  `generate_mle_recovery.py --check` passed.
- `.venv/bin/python -m pytest -q tests/test_orac_chess_pgn_viewer.py tests/test_orac_chess_administration.py tests/test_orac_chess_opening_selector.py`
  passed **41 tests**, including shipped Node model, viewer and adapter suites.
- Before the display-name change, comparison with the pre-change export confirmed
  only page 31 changed; the Gambit selector and other pages were preserved.
- Regression checks cover the three Variation selections, hidden ECO context,
  recovery component identity uniqueness, and display-name/identity consistency.

The user-approved DEV import completed through the receipt-aware host boundary
into FREEPDB1, workspace ORAC, application 10030, parsing schema ORAC_APX_PUB.
A fresh live backup supplied the import: only the display-name replacements
and page 31 selector/membership additions were applied. Original component
identities and all other installed definitions were preserved. A post-import
export confirmed the same page inventory; pages 1 and 9999 changed only for
the new title, page 31 contains exactly one selector and the three intended
members, and all other pages match the backup. Host menu inspection returns
**Orac Chess Explorer** with the existing alias and application ID.

Installed-source parsing passed all 97 sources, and the read-only PGN callback
acceptance suite passed. The active Orac runner was paused for the maintenance
lock and restored with its TCP bridge ready. Oracle remained running. Backup,
scoped import source and installed export are under
`/tmp/chess-explorer-import-20261114/`.

The rendered login screen shows **Orac Chess Explorer**. Authenticated
desktop/narrow drawer rendering remains pending a fresh sign-in. Check all
three selections, board visibility and resizing, unsaved PGN preview, Save and
Cancel, inline ECO editing and drawer close/refresh. No database migration was
performed or required.

### Related video descriptor encoding — 14-Nov-2026

The Opening (`11`) and Gambit (`21`) Related videos regions use plain ASCII
` - ` separators, with a space on either side, in both linked-video descriptors
and available-video choices. Six literal em dashes were replaced in the canonical
export and its generated read-only recovery export. Dynamic titles, creators,
platforms and URLs retain their existing APEX escaping.

A fresh DEV export confirmed six groups of three Unicode replacement characters
in those two live region sources. This matches the encoding symptom recorded for
query progress ellipses on 13-Nov-2026 above. The bounded repair changes punctuation
only; data and video associations are unaffected. The focused administration
suite passed **28 tests** with the ASCII hyphens, and recovery generation
`--check` passed.

Deployment is **pending**. The target was verified as `FREEPDB1`, workspace `ORAC`,
application `10030`, alias `ORAC_CHESS_ADMIN`, parsing schema `ORAC_APX_PUB`.
The fresh backup and scoped host-import source are in
`/tmp/chess-video-encoding-20261114`. Preparation verifies that only six separators
in two regions change and preserves physical component identities. The first
host import attempt stopped at Docker access before importing; the escalated retry
was cancelled while awaiting execution approval. No successful import or
post-import comparison has been observed. Browser rendering remains unverified;
a completed host import, post-export comparison and rendered Opening/Gambit check
are still required.


### Variation preview controls — 14-Nov-2026

Source repair: Variation drawer page 31 now creates only **Update preview**, the
status message and viewer host. It no longer constructs the empty stored-line
selector or explorer pagination/return actions. This avoids the stylesheet's
label display rule exposing an otherwise hidden, unpopulated selector. Opening
11, Gambit 21 and Gambit Details 22 retain their stored principal/child explorer.
The preview still reads unsaved editor PGN/FEN, resolves a parent's root FEN,
ignores stale/disposed replies and leaves persistence to the existing Save action.
Callback SQL, authentication and authorisation were unchanged.

Source checks passed: Node model **21 tests**, viewer **3 tests**, adapter **5
tests**; focused `tests/test_orac_chess_pgn_viewer.py` **10 tests**; viewer, ECO
and MLE recovery generator `--check` commands. Adapter coverage includes no
selector/explorer requests on page 31, edited PGN/FEN refresh without saves,
parent-response races/disposal, and grouped full parent/child validation on all
three explorer pages. Canonical and read-only recovery exports were regenerated.

Import and rendered checks for this repair are **pending**: verify page 31 has
no empty selector, previews an unsaved edit, and remains usable at desktop/narrow
widths; verify 11/21/22 still select a principal and child line. Source checks do
not establish the installed application's rendering. No database writes were
performed during this source repair.


### Subject overview and video platform update — 15-Nov-2026

Opening11 and Gambit21 keep an escaped, persisted subject name and direct ECO
codes above View. New or missing subjects receive an explanatory read-only
summary. View starts with PGN Viewer, then Variations and Synopsis. The paginated
Variations report reads approved views without PGN CLOBs; Opening includes lines
of linked gambits and Gambit includes its own lines only. Page31 is unchanged.
Video41 offers YouTube, TikTok, Instagram, Twitch, Vimeo and Facebook; YouTube
remains the default and the only provider with automatic URL ID extraction.

Source verification covers both generated exports, native selector ordering,
escaped summaries, variation query execution with unrelated subjects excluded,
and manual ID preservation for all five added providers. The scoped DEV import
succeeded for application 10030; metadata confirms both summaries, direct ECO
regions outside the selector, PGN/Variations/Synopsis sequences 10/20/30 and the
six-source video LOV. Authenticated visual verification remains blocked by the
login screen.

The additive Opening update labels the existing regions and worksheets
**Aliases** and **Gambits**. Both belong to View at their retained sequences
51 and 53. Source tests verify all five tabs, the alias query and association
button ownership, plus the existing protected Gambit Details drawer link.
The follow-up receipt-aware scoped DEV import succeeded; its execution log is
`/tmp/chess-tabs-import-20261115/import.log`. A fresh SQLcl export at
`/tmp/chess-tabs-import-20261115/after/f10030.sql` confirms application name
**Orac Chess Explorer**, Aliases selector membership `Y` at sequence 51 and
Gambits membership `Y` at sequence 53. Reversing the two region labels, two
worksheet labels and the added Aliases membership reproduces the prior page11
exactly. Queries, link/unlink controls and the protected Gambit Details drawer
link are therefore preserved. Pages 21, 22, 31 and 41 are byte-identical to the
previous installed export.

Rendered verification remains incomplete: browser access reached the login
screen and no authenticated credentials were available. After signing in,
inspect pages 11 and 21 at desktop and narrow widths, confirm the name/ECO
summary stays above View, and switch through every tab. On Opening, confirm
Aliases and Gambits appear only while selected and exercise the existing
association controls and Gambit Details drawer. Confirm page41 offers all six
platforms, defaults new videos to YouTube and preserves manually entered IDs
for other platforms. These interactions have source and metadata checks but
have not been verified in the authenticated rendered application.

### Preview-control correction import verification — 15-Nov-2026

The preview adapter correction passes 21 model, 3 viewer and 5 adapter Node
tests, 10 focused Python tests, and viewer/ECO/recovery generation checks.
The receipt-aware DEV importer accepted a scoped replacement of 36 viewer
assets and their content-addressed URLs. Orac was paused for maintenance and
restored with its TCP bridge ready. The staged container file matches the
prepared import file by SHA256.

However, the subsequent installed export still contains the previous
`pgn/97f67b616252ebd6` assets rather than the corrected
`pgn/3248147ba8175f41` assets. It also contains the separately documented
Opening/Gambit layout update and reports application name `ORAC_CHESS_ADMIN`.
Installed-source parsing passes 101 sources. Database identity checks confirm
the host importer and saved DEV connection target the same database.
These observations do not establish the timing or cause of the competing
update. The correction is therefore **not verified as installed**; retry is
pending coordination of concurrent APEX work and a fresh backup. No additional
import was attempted after discovering the mismatch. Evidence is retained in
`/tmp/chess-preview-fix-import/`. Authenticated rendering also awaits sign-in.

### Synopsis before Variations — 15-Nov-2026

Opening 11 and Gambit 21 now order View as PGN Viewer (10), subject Synopsis
(20), then Variations (30). The viewer generator and canonical/recovery exports
agree; current administration and viewer guidance reflect the order. Fifteen
focused selector/viewer tests, all three generator checks and whitespace checks
passed.

The receipt-aware APEX-only DEV import succeeded for FREEPDB1 / ORAC / 10030 /
ORAC_APX_PUB. Fresh host SQLcl export verified both sequences; reversing only
the Synopsis/Variations sequence changes reproduced each baseline page exactly.
Staging, backup, import log and installed export are under
`/tmp/chess-order-import-20261115`. This verification checks installed definitions;
authenticated rendered checks remain outstanding because of the previously
observed login requirement.


### Opening variation drawer links — 15-Nov-2026

Opening11 Variations names now use the existing native page31 Variation drawer
link. Names remain escaped and the numeric variation identity stays hidden.
Ownership queries, pagination, region ordering and page31 security declarations
are unchanged. The Gambit21 report retains plain names. Source checks cover both
canonical and recovery exports, link target and text, escaping, hidden numeric
identity and the existing protected modal drawer. Live import and authenticated
rendered link/drawer interaction checks remain pending for this addition.

The Opening variation-name link was imported through the receipt-aware APEX-only
DEV route into FREEPDB1 / ORAC / 10030 / ORAC_APX_PUB. Fresh host SQLcl export
confirmed the native page 31 URL and `#NAME#` link text. Replacing only the updated
Name column reproduced baseline page 11 exactly; pages 21, 30 and 31 were
unchanged. APEX omits the default escaping attribute from its fresh export;
the maintained source retains `ESCAPE_SC`. The DEV runtime was restarted and its
TCP bridge became ready. Backup, scoped source, import log and installed export
are under `/tmp/chess-variation-link-import-20261115`. Authenticated drawer
click-through, closing without submitting, and retention of unsaved Opening
values remain unverified because the available browser session requires login.

### Variation drawer viewer first — 15-Nov-2026

Variation drawer 31 now opens with PGN Viewer, followed by Variation details and
ECO Codes. Recovery export and current documentation were regenerated/updated.
Twelve focused viewer tests and all three generator checks passed. The scoped
receipt-aware DEV import succeeded; a fresh host SQLcl export confirmed selector
order and that only the viewer region sequence changed on page 31. Records are
under `/tmp/chess-variation-viewer-first-20261115`. Authenticated rendered checks
remain subject to the previously observed browser login requirement.

### Home illustration — 15-Nov-2026

The canonical and read-only recovery exports add only the supplied JPEG static
file and a borderless image region beneath Welcome on page 1. The source image
is preserved byte-for-byte in `apex/static/orac-chess-explorer.jpg`. Source,
embedded and freshly exported installed bytes agree (57,726 bytes; SHA256
`606864f3b72885e97428349d73e5485c4f24b43eeb4aa7367adc95be1e856e35`).

Fresh host SQLcl exports before and after import verified DEV `FREEPDB1`,
workspace `ORAC`, application `10030` and parsing schema `ORAC_APX_PUB`. Scoped
import preparation reversed its two additions back to the exact fresh live
export, preserving unrelated installed components and the application name.
The receipt-aware DEV import completed without ORA/PLS/SP2 errors and returned
application `10030`. The post-import export contains the image and page 1 region.
The host reports installation and readiness `success`; Orac was restarted and
its TCP bridge verified. No grants, authentication or authorisation changed.

All 28 administration tests passed, as did recovery reproducibility and
`git diff --check`. The user will perform the rendered visual check.
Evidence: `/tmp/chess-landing-image-20261115/`.


### Concept video relationship — 15-Nov-2026 source verification

The additive `CHESS_VIDEO_CONCEPT` relationship has a composite primary key,
restrictive foreign keys to both endpoints, an index for reverse Concept lookup,
comments, relationship annotations and an explicit two-column administration
view. Only `ORAC_APX_PUB` receives SELECT on that view; no table, private TAPI or
model-facing query grants were added. The abbreviation register reserves
`chs_vcn`. Both baseline and later ECO package definitions expose
`link_video_concept` and accept `CONCEPT` through the existing atomic subject
video operations, preserving shared control locking and caller-owned transactions.

Controller reachability follows the manifest's managed plugin runner to
`db/liquibase/pluginController.xml`, then typed controllers `01`, `02`, `03`,
`06`, `07`, `08_admin_metadata`, `09_admin_views`, `10_admin_api` and final ECO
replacement `14_eco_relationships`; shared compilation follows through `11`.
Rollback drops relationship grants, projections, metadata, constraints, indexes
and the association in reverse dependency order. Structural rollback discards
links and requires its own explicit approval; it is not used for recovery here.
The API and package rollback directives retain their existing object-level
behaviour. No seed changes or inferred associations are included.

Local verification passed **113 tests and 86 subtests** across schema,
administration, database deployment and database-session suites. The repeat
dependency search found both active package variants, APEX administration paths,
reference-query exclusion, controller wiring and schema documentation. Historical
baseline checks remain intentionally historical. The narrow model-facing query
catalogue and portable seed catalogue deliberately exclude Concepts and remain
compatible without expanded grants or seed data.

`db/acceptance/verify_subject_videos.sql` now exercises Opening, Gambit and
Concept create/link/unlink, duplicate and missing associations, both stale
versions, null actions, rollback after create failures, a full two-by-two
Concept/video graph, reciprocal video-side unlink and reference-blocked deletion.
All fixtures roll back. `verify_video_concept_structure.sql` checks the installed
keys, reverse index, mandatory identities, restrictive deletion, grants and
object validity using the approved DEV admin connection.

The existing DEV history does not contain the pending portable seed changesets.
A full bundled reinstall would execute unrelated seeds. The scoped deployment
archive under `/tmp/chess-concept-deploy-20261115/` retains canonical changelog
paths and includes only the new association, affected package variants, read
grant and existing compile/runtime checks. Its managed SQLcl Liquibase preview
contained **27 changesets**, with no seed includes or seed executions. The first
update applied the association and packages, then the final invalid-object check
identified the catalogue API body invalidated by its administration API dependency.
The scoped archive was corrected to include the existing
`post_install/chess_catalogue_compile.sql` compile/assert step from controller
`18_catalogue_sync.xml`; the normal full install chain already includes it. No
package logic change or seed replay was needed. This is a targeted upgrade, not
evidence of a clean full installation.

Fresh full-install execution in a disposable database and two-session concurrency
acceptance remain unverified. Source checks and a deployment preview do not prove
an authenticated rendered APEX workflow; browser verification is recorded
separately when performed.


#### Concept video relationship — DEV database upgrade evidence

The scoped managed Liquibase upgrade completed successfully on 15-Nov-2026 at
12:45:48 against `ORAC_CHESS` in `FREEPDB1`, after the existing catalogue compile
step was included. The successful managed runner log is
`/home/oracle/orac/logs/liquibase/plugins/orac_chess/ORAC_CHESS/20261115_124542/update.log`.
The staged payload checksum is
`4f8c07460b5c3e383854a09e10d88094500d2e418e03b1f24fb8a07b13953789`.
All twelve new relationship structure, metadata, projection and grant changesets
are `EXECUTED`; final baseline and ECO packages expose the new API. No invalid
Chess objects remain.

Host SQLcl through the CSV-mapped DEV provisioning alias `orac-db` verified
`SYSTEM`, current schema `SYSTEM`, database/container `FREEPDB1`, then ran
`verify_video_concept_structure.sql` and `verify_subject_videos.sql`. Both reported
success (`CHESS_VIDEO_CONCEPT_STRUCTURE_PASSED` and
`CHESS_SUBJECT_VIDEO_ACCEPTANCE_PASSED`). The latter exercises the public API;
its fixtures were rolled back. The new association and Concepts table remain
empty, with no inferred or seeded links.

Before and after upgrade/acceptance, Videos remained 48 rows with version sum 58;
Openings 128 with sum 1,669; Gambits 612 with sum 2,454; Variations 4,558 with sum
4,558. Existing video links remained two Opening links, three Gambit links and
zero Variation links. Seed history remained ten changesets with latest execution
13-Nov-2026 21:42:36.643110. These checks demonstrate a populated DEV upgrade
without seed replay or existing endpoint/link mutations. A full fresh-install
execution and two-session concurrency acceptance remain unverified.

#### Concept videos — DEV APEX import evidence

On 15-Nov-2026, the authorised scoped APEX update was imported through the
host's receipt-aware installer into application `10030`, workspace `ORAC`,
parsing schema `ORAC_APX_PUB`, in DEV `FREEPDB1`. Preparation started from a
fresh installed export and preserved its existing components, adding fourteen
Concept video components, the Concept page JavaScript and tab memberships,
and the bounded signed navigation changes needed for reciprocal Concept links.
The preparation helper proved that reversing those scoped changes exactly
restored the fresh pre-import export. No database deployment was performed by
the APEX importer.

A fresh post-import export was compared with the prepared application source.
All **635 component definitions**, including all **14 new feature components**,
matched after normalising SQL string wrapping, parameter order, exporter-added
internal IDs and the explicit hidden-column default. The only managed value
excluded from equality was `ORAC_INSTALL_RECEIPT` and its version, which the
host importer deliberately reattests. The export retains the native Concept
selector with Videos first, no remembered selection and no Show All option,
plus reciprocal Concept association controls in the Video drawer.

Local evidence is retained under `/tmp/chess-concept-apex-20261115/`: fresh
`before/f10030.sql` and `after/f10030.sql`, `prepared-original-ids.sql`,
`import.log`, the scoped importer and `verify_export.py`. No authenticated
browser rendering or interactive Concept video workflow was exercised during
this deployment; visual layout and browser interaction remain unverified.


### Tactical and strategic curriculum — 15-Nov-2026 source verification

The maintained snapshot now contains exactly 25 TACTIC and 25 STRATEGY concepts,
with category-local ranks, suggested difficulty and six instructional sections.
No FEN/PGN examples or invented video associations are supplied. The existing
refresh command exports concepts and subject/video links, supports repeatable
`--only` selection, and regenerates current catalogue and video seeds. Concept
selection processes its video edges automatically.

The focused concept, refresh, schema and seed-controller run passed 49 tests
(`test_orac_chess_concepts.py`, `test_orac_chess_seed_refresh.py`,
`test_orac_chess_schema.py`, `test_orac_chess_description_backfill.py`). Full-suite runs also detected
concurrent APEX edits with a stale recovery export; those files are outside this
change and were preserved. Seed reproducibility, selective concept reproducibility,
documentation relative links and whitespace checks were executed successfully.

`db/acceptance/verify_concept_catalogue.sql` is a rollback-only, explicitly gated
isolated-owner harness. It checks source-created updates, unchanged replay,
legacy save compatibility, manual overrides, adoption, deleted-identity
tombstones, generated video-link replay, many-to-many links, identity collisions
and atomic failure. These database assertions have **not been executed** for
this change. No live schema migration, package compilation, managed upgrade or
fresh installation was performed. Source tests cannot establish Oracle runtime
correctness or installed Liquibase history; those require an authorised target
and the existing managed deployment route. No authenticated APEX browser check
was performed or required by these seed/API changes.


#### Concept curriculum — authorised DEV deployment

On 15-Nov-2026 at 13:31:13, the user-authorised scoped managed Liquibase upgrade
completed against `ORAC_CHESS` in DEV `FREEPDB1`. The payload included concept
learning metadata, the concept ledger extension, administration/catalogue
packages, compile checks and the 50 concept entries rendered by the existing
seed generator. Other catalogue entries, publishers, videos and APEX assets
were excluded from this deployment. Canonical SQL paths and changeset IDs were
retained; no history/checksum reset was used. A later normal full deployment
can apply the full current runOnChange catalogue through its existing path.

Pre-deployment inspection found that final ECO package replacements lacked the
new metadata overload. All four ECO API/TAPI specification/body variants now
preserve that overload and the legacy metadata-retaining wrapper. An install-order
regression test and existing ECO tests passed (25 tests).

The managed preview covered 28 changesets. Update completed successfully with
payload checksum `8ff3be8033369e0234ae9470ec96e37615a137e45683693d9f8daf4c2e214e77`.
The managed log is
`/home/oracle/orac/logs/liquibase/plugins/orac_chess/ORAC_CHESS/20261115_133105/update.log`.
Preparation, preview, update log, concept-only snapshot and verification SQL are
retained under `/tmp/chess-concepts-seed-deploy-20261115/`.

Host SQLcl used CSV-mapped DEV provisioning alias `orac-db`, verifying SYSTEM /
SYSTEM / FREEPDB1 before inspection and bounded verification. Admin visibility
was needed for object validity, private ledger and deployment history; deployment
itself used the host-managed owner runner. Post-deployment checks confirmed:

- All 50 exact concept codes, names, classifications, ranks and difficulty values,
  with populated descriptions; each category has 25 distinct ranks from 1 to 25.
- Fifty source-created ledger mappings and no invalid Chess objects.
- Concept metadata migration, ledger migration and current seed history EXECUTED.
- Rollback-only replay through the actual staged seed reported created 0,
  updated 0, unchanged 50 and ledger_changes 0; entity versions and identity
  counts remained unchanged.
- Existing Openings 128 / version sum 1,669, Gambits 612 / 2,454, Variations
  4,558 / 4,558 and Videos 48 / 58 remain exactly as before deployment.
- Existing video links remain two Opening links, three Gambit links and zero
  Variation or Concept links. No video associations were invented.

The preceding unexecuted-deployment statement records the implementation-stage
status; this subsection supersedes it for the scoped DEV upgrade and no-op
replay only. Full isolated fresh installation, the broader fixture acceptance
harness and authenticated APEX interaction remain unverified.

### Video published date space normalisation — 15-Nov-2026

Repository page 41 now normalises leading/trailing spaces and internal space
runs on change and immediately before submission. A SAVE-only server process
applies the same conversion before APEX item validation; the strict English
DD-Mon-YYYY parser and native calendar picker remain unchanged. The recovery
export was regenerated from the canonical source.

The administration test module passed all 31 tests, including execution of both
exports' actual Dynamic Action JavaScript for single/repeated spaces, canonical
values, blanks and invalid values. Recovery generation `--check` and
`git diff --check` passed. The generated duration/date acceptance assertions
passed through host SQLcl using the mapped DEV inspection alias `orac`, verified
as ORAC / FREEPDB1. Under French session date language, the actual exported
normalisation, strict English parsing and formatting accepted spaced/canonical
values and blanks and rejected invalid dates and malformed formats. The script
made no application data writes and ended with rollback. Host SQLcl was used
after restricted/empty MCP responses and the sandbox network failure.

This date change has not been imported. Native picker event ordering,
authenticated typed/pasted input, immediate Save and saved-date reopening still
require browser verification after a separately approved import. These source
and conversion checks do not establish those live behaviours.

### Maintenance actions and Video views (15-Nov-2026)

The canonical and regenerated recovery exports define separate selector-excluded
Actions regions on Opening, Gambit, Variation, Video and Concept. Focused
maintenance, selector and PGN viewer checks passed (53 tests); ECO and recovery
generator checks also passed. The DEV application was updated through a scoped,
backup-derived, receipt-aware APEX import, preserving existing live definitions
outside the reviewed layout properties. Authenticated rendered verification at
wide and narrow widths remains pending; source checks alone do not establish
visual acceptance. The reported date-picker behaviour is a separate investigation.

Post-import export comparison confirmed the original application name
**Orac Chess Explorer**, six new layout components, 31 existing components
changed only in reviewed layout properties, and no removed page components.
All five Actions regions exist and each Save/Delete/Cancel reference resolves to
its page's Actions region. The Orac runner was restored and its TCP bridge was
verified listening after maintenance. The browser verification session requires
sign-in before authenticated visual checks can finish.

### Reopened Video date picker (15-Nov-2026)

Observed in a fresh authenticated browser: selecting a date in the first Video
Create drawer updated Published On, but after Cancel and reopening Create, the
popup closed without updating the current field. The old native popup remained
in the parent document. A Global Page Load Dynamic Action now installs a scoped
handler for the public dialog close/cancel event and removes only the retained
Video publication-date popup when page 41 closes. This gives the next drawer a
fresh native popup lifecycle. Other date handling and timeout settings are
unchanged.

The focused maintenance, selector and viewer checks passed (54 tests), including
execution of the exported cleanup code for numeric/string Video page IDs,
missing/unrelated event data, repeated initialization and repeated close events.
ECO and recovery generator checks passed. A fresh DEV backup-derived import
added only the two Global Page Dynamic Action components. Post-import export
comparison found no existing page-component property changes or removals, and
preserved the application name Orac Chess Explorer.

Authenticated browser verification then passed in a fresh Videos (page 40)
session. In the first Create drawer, choosing 25 November 2026 set Published On
to `25-Nov-2026`. Cancel removed the parent document's retained
`#P41_PUBLISHED_ON_dialog` popup (count zero). After reopening Create, choosing
26 November 2026 set the current field to `26-Nov-2026`; closing with X again
left zero retained date popups. Screenshot inspection confirmed the date field
and drawer footer. No records were saved, created or deleted during these checks.

Runtime timeout inspection confirmed `initTimeouts(300, ...)`, a 3,600,000 ms
idle limit (60 minutes), and an approximately eight-hour session lifetime.
The requested 60-minute idle setting was retained; this fix changes no timeout
code or configuration.

### Concept Synopsis selector — 15-Nov-2026

The approved correction was imported into DEV FREEPDB1, workspace ORAC,
application 10030, parsing schema ORAC_APX_PUB, through the host receipt-aware
APEX installer. A fresh live export was used to preserve unrelated installed
changes. Only the Concept details region changed: its name is now Concept
Synopsis, its sequence is 30 (after View and before Videos), and it participates
in the native region selector. Both packaged exports and the administration
guide reflect this layout; all 32 administration tests passed.

A fresh post-import SQLcl export matched all 652 prepared component definitions,
excluding the managed receipt value/version as usual. Comparison with the
pre-import export confirmed exactly one component changed and only the three
approved properties changed. The Orac runner was restored and its TCP bridge
was verified listening. Evidence is retained in
`/tmp/chess-concept-synopsis-20261115/`. Rendered verification remains pending:
the existing Concept browser tab belongs to another automation session and
could not be controlled from this chat.


### Matching video action buttons — 20-Nov-2026

Opening 11, Gambit 21 and Concept 51 now show equal-width Link video and Create
video buttons together at the right of Related videos, with Create video on the
right and both icons following their labels. Canonical and recovery exports
match. All 34 administration checks and scoped whitespace checks passed.

The receipt-aware DEV import succeeded for FREEPDB1 / ORAC / 10030 /
ORAC_APX_PUB. A fresh SQLcl export confirms all three installed region sources
match the maintained source. Only three presentation lines per region changed;
reversing those changes reproduced the pre-import export. The governed runner
was restored and its listener restarted. Authenticated visual inspection of
Vienna Game confirmed matching button dimensions, trailing icons and order.
Evidence: `/tmp/chess-video-order-20261120/`.


### Maintenance consistency bug hunt — 20-Nov-2026

Status: source and DEV deployment verified; authenticated post-import browser
acceptance remains incomplete. The import invalidated the previous APEX session
and the browser is waiting at Sign In. No credentials were changed and no
authentication bypass was attempted.

Observed facts: the old Video Opening report searched only existing links, while
the candidate selector was a plain select list. Generic Link and Unlink shared
the same candidate item. Several relationship actions lacked a saved-base
condition. Commentary translated NOT NULL violations to a generic ORA-20015.
Before the UI import, a blank Commentary Save returned the new explicit API
message “Commentary kind is required”; Cancel returned to the collection.

Derived conclusions: report search could not serve as a candidate search, and
unlinking through an independently selected candidate could target an absent
association. Unsaved-base requests were exposed in the old UI. The user's exact
Commentary failure was not reproduced with their original inputs; unsaved-base
linking remains a hypothesis for that particular reported error.

Implemented: saved-only relationship controls and Delete, server-side missing
base/selection checks, native Popup LOV disclosures with explicit Link, per-row
Unlink targets, field-specific Save validations, Synopsis-first selection, saved
principal/child variation creation/navigation, and hidden video identity derived
from recognised YouTube URLs or the complete URL for other platforms. Metadata
edits preserve existing identities. Full URL capacity is 2,048 characters with
SHA-256-backed uniqueness and a full-value duplicate comparison.

Validation evidence under `/tmp/chess-bughunt-20261120/`:

- `pytest-all-chess-final.log`: 228 Chess regression tests passed;
  `pytest-seed-final.log` subsequently passed 54 seed tests, including
  the full-length URL seed regression.
- `maintenance-tests-2.log`: 100 public-API acceptance checks passed, covering
  CRUD, every generic relationship, duplicate/stale/unsaved/empty/repeated
  actions, commentary requirements and video identity cases including Unicode
  at the full URL limit. Fixtures were rolled back.
- `admin-tests.log`: existing administration harness passed 67 checks; the
  existing atomic subject-video acceptance harness also passed.
- `fresh-rollback.log`: fresh baseline video-table structure, forward identity
  migration and reverse rollback passed on a disposable fixture table. This
  does not establish a complete fresh plugin installation.
- `installed-source-comparison.log`: 238 installed SQL, LOV, validation and
  disclosure-condition properties match maintained source across ten pages.
- `installed-source-final.log`: no invalid Chess objects; installed ID capacity
  2,048; explicit identity unique index; expected Popup LOV/hidden items and
  18 field validations; 63 non-fixture videos and no disposable tables left.
- `preservation-counts-final.log`: before/current counts agree for Openings
  (130), Gambits (612), Concepts (51), Variations (4,558), Games (0), Commentary
  (0), Images (0) and Content Sources (33). Video count remains 63, matching
  its recorded baseline; count comparisons do not prove every field unchanged.
- `before/f10030.sql`, `import.log`, `maintenance-import-2.log`: application
  backup and receipt-aware imports to FREEPDB1 / ORAC / 10030 / ORAC_APX_PUB.
  The governed Orac runner was restored.

Browser acceptance matrix, to run after sign-in using temporary
`ZZ_UI_BUGHUNT_20261120_` records only:

| Surface | Installed/API checks | Post-import browser checks |
| --- | --- | --- |
| Openings / Gambits | Save-first, CRUD, aliases/ECO/relationships and versions checked | Create/reopen/edit/delete, principal/child display, picker and row unlink pending |
| Variations | CRUD, ownership and stale versions checked | Principal/child creation, preview, Popup LOV, close/refresh pending |
| Videos / Concepts | CRUD, all association APIs, URL identity and atomic subject-video checked | Full link/unlink round trips, hidden ID, disclosure and drawer refresh pending |
| Games / Commentary | CRUD and required Commentary values checked | Create/edit/delete, inline validation and cancel pending |
| Images / Content Sources | CRUD, associations and stale delete checked | Upload/view, referenced delete, picker and cancel pending |

Desktop/narrow visual layout, keyboard Popup LOV interaction and complete browser
CRUD/relationship round trips are unverified. A full isolated plugin clean
installation also remains unverified. Do not treat API checks or installed
metadata as substitutes for these outstanding acceptance checks.


### Browser follow-up and Builder correction — 20-Nov-2026

The authenticated browser pass created temporary Opening, Gambit, Concept, Video
and Content Source fixtures under `ZZ_UI_BUGHUNT_20261120_`. Opening, Gambit,
Video and Content Source edits saved successfully. New records hid Delete and
relationship controls; saved Openings initially selected Synopsis. Popup LOV
search returned candidates. The Video drawer saved a YouTube URL with its
dynamic hidden identity and subsequently saved a Vimeo/full-URL edit.

Browser findings requiring the final repair batch:

- Save-first static regions escaped their HTML. Explicit HTML output now fixes
  the status text in canonical and recovery definitions.
- Confirmation buttons lived in the template footer outside the native details
  disclosure. Scoped CSS now follows the disclosure's open state.
- Generic Link submissions also matched the Unlink process condition. Single
  action gates now use exact request equality; this prevents a valid Link from
  failing with “Choose a record to unlink”.
- Opening Concept Edit failed in its Openings Interactive Report. Bounded APEX
  debug evidence (3191250) identified an unresolved shared LOV reference. The
  scoped importer had mixed canonical and installed component IDs. Preparation
  now maps shared LOVs by semantic identity to the included live definitions.
- The user corrected `P41_EXTERNAL_VIDEO_ID` in Builder after a session-state
  protection error. Both exports now explicitly set unrestricted item protection
  and hidden `value_protected=N`. The protected primary Video ID is unchanged.
  The server derives the external identity rather than trusting the client.

The receipt-aware final batch import succeeded and restored the runner. It used
a fresh live backup including the user's Builder edit, retained live shared
configuration and did not modify application data. Evidence is under
`/tmp/chess-bughunt-20261120/`, including `before-final-batch/f10030.sql`,
`after-final-batch/f10030.sql`, `shared-component-map.json` and
`final-batch-import.log`. The final focused maintenance checks passed 15 tests;
the wider source batch passed 82 focused APEX tests before import.

`parse-concept-final.log` confirms all three Concept Interactive Report queries
(Openings, Gambits and Variations) opened and executed through APEX_EXEC in a
temporary application session using parsing schema ORAC_APX_PUB. That temporary
session was deleted. The retained browser fixtures are Opening 749, Gambit
2706, Concept 418, Video 545 and creator `ZZ_UI_BUGHUNT_20261120_Source`.

The import ended the browser session. Post-final-import Concept Edit, its
Interactive Reports, Link/Unlink retests, full CRUD cleanup, keyboard/narrow
layout and the remaining browser matrix are still pending authenticated access.
Temporary browser fixtures are retained for those retests; they must not be
confused with the earlier rolled-back API fixtures. Do not delete unrelated
records or assume the earlier entity counts describe the later live database:
the user has continued editing videos.

Final scoped-import verification compared 492 source/routing/condition properties
across ten pages. All 14 named-LOV and 22 authorisation references resolve; the
user's hidden-item setting is retained. A pre-existing ECO dialog template
reference (`2671226943886536762`) has no matching installed template or reference
ID. Its rendered behaviour remains unverified and must be checked with the ECO
editor before declaring the full application acceptance matrix complete.

## Metadata floating labels — DEV verification, 21-Nov-2026

The scoped page 41 import now emits normal APEX item Change notifications after
metadata population. An explicit programmatic-update guard preserves manual-edit
tracking. The 53 relevant tests and recovery checks passed, and installed page
metadata confirmed the notification fix. Orac restarted with a healthy bridge.

After the user signed in again, an unsaved Create Video form retrieved metadata
for `UB3a9_ytM9A`. All four values populated, Retrieve Details switched to Refresh
from YouTube, and visual inspection immediately showed separate floating labels
and values for Duration (`1:00:20`) and Published On (`16-Nov-2026`). Neither field
was focused, saved or reloaded before inspection. Cancel closed the form without
creating a record. This verifies the immediate rendering defect on desktop;
the user's mobile viewport has not been separately retested.

## Retrieve Details action — DEV import, 21-Nov-2026

The receipt-aware scoped import updated page 41 in application 10030, preserving
the fresh live export's unrelated pages and shared configuration. Installed APEX
metadata confirms `RETRIEVE_YOUTUBE`, `REFRESH_YOUTUBE` and the Retrieve Details
handler. The existing credential still returned metadata status `ok` after the
import; no key was read or reset. Orac restarted successfully with its TCP bridge
listening. The 53 relevant source tests and recovery generator checks passed.
The desktop browser session expired during import, so authenticated visual
verification of button switching remains outstanding; sign in again before
checking the updated form.

## YouTube metadata suggestions — source verification, 20-Nov-2026

Page 41 now places URL first and offers official YouTube metadata suggestions for
Title, Creator, Duration and Published On. New videos request on URL/Platform
change; existing videos require confirmed **Refresh from YouTube**. Lookups do
not save. The same strict YouTube identity parser is used by both TAPI body
variants and the new `chess_video_metadata_api`. Creator keeps its Content
Sources picker and now accepts manual channel names without creating a source.

Source verification performed:

- 51 tests passed across `test_orac_chess_administration.py`,
  `test_orac_chess_apex_maintenance.py` and `test_orac_chess_youtube_metadata.py`.
  The Node harness executes the actual exported client JavaScript and controls
  completion order, edits, URL/platform/record changes, confirmations, failures,
  missing live runtime, duplicate requests and spinner cleanup.
- 30 schema, APEX callback and PGN viewer tests passed. Generated MLE recovery
  assets were refreshed from canonical source and their checks passed.
- Read-only SQLcl inspection through the `dev` inspection connection `orac`
  confirmed `ORAC` / `FREEPDB1` and APEX 24.2 import parameter names
  `CREATE_PAGE_BUTTON.P_BUTTON_STATIC_ID` and
  `CREATE_PAGE_PROCESS.P_SECURITY_SCHEME` in `APEX_240200`.
- The exact source parser and decoder were extracted as local anonymous PL/SQL
  declarations and executed with the deterministic assertions from
  `db/acceptance/verify_youtube_metadata.sql` through that inspection connection.
  URL rejection cases, normal/hour/day/zero runtime, UTC date boundaries,
  malformed/missing fields, oversized titles, wrong returned identity and HTTP
  failures passed. The fetch function was also compiled as a local declaration
  against the installed APEX API without invoking it. These checks created no
  schema objects, changed no application data and made no HTTP requests.
- Controller traversal confirms the new specification, body and object-specific
  grant are included once through `pluginController.xml` → `10_admin_api.xml`,
  after validation and before the final compile/assert pass. Execute is granted
  only to `ORAC_APX_PUB`; private validation remains ungranted.

This is source verification. The updated package has **not** been installed,
Liquibase clean-install/upgrade/rollback has not been executed, and application
10030 has **not** been imported or visually checked for this feature. No Google
credential or real provider request has been tested. Completion of deployment
requires the approved plugin install/import route, the workspace Web Credential
and outbound HTTPS prerequisites in [administration.md](administration.md#configure-youtube-metadata-lookup),
then the deterministic acceptance script as owner/admin and an authenticated
page 41 browser check. Check a public video, unavailable video, new/manual
entry, confirmed refresh and rapid URL/field changes, including narrow layout.
The acceptance script makes no HTTP calls and propagates failures to SQLcl.


## Creator identity corrections — 21-Nov-2026

The managed scoped deployments applied the immutable Chess Vibes correction and
then the separate GothamChess correction without reapplying current seed data.
Final before/after snapshots verified exactly 41 `ChessVibes` → `Chess Vibes`
video creator changes and two `Gotham Chess` → `GothamChess` changes, with one
row-version increment per affected video. Every other video scalar value,
description chunk hash, video ID and association tuple was unchanged. The
`CHS_VID_CREATOR_FK` remained enabled and immediate.

Chess Vibes retains Nelson Lopez / NM; GothamChess retains Levy Rozman / IM.
Both sources preserve their original creation timestamps and have row version 2.
The shared `db/acceptance/verify_chess_vibes_correction.sql` executed successfully
as SYSTEM in FREEPDB1: both actual migration blocks passed neither/old-only,
repeat, compatible-target and conflicting-target fixtures, preserving video
fields, IDs and links. All fixture changes were rolled back and no fixture was
left behind. Neither applied changeset was edited for the later source-order fix.

Source order now puts both corrections after `17_continuation.xml`, before the
current publisher seed and current catalogue/video seeds. Existing-video publisher
backfill remains before the immediate FK. Publisher seeds insert missing rows
only, preserving curated author, notes, timestamps and versions. Historical CSV
and immutable batch SQL remain unchanged and their includes are inactive.
The relevant source tests passed (88 tests), selected portable seed generation
checks passed, and whitespace checks passed. A complete fresh installation and
full upgrade through this revised controller chain have not been executed;
those remain separate verification from the successful scoped live corrections.


## ORAC-CHESS-3 — Game PGN preview, source verification, 21-Nov-2026

Page 61 now opens on PGN with a local preview and Fill empty fields from PGN;
Game details and ECO Codes have separate selector choices. Save, conditional
Delete and Cancel remain outside the selector. The existing save/delete APIs,
row version, protected identity, authorisation and request conditions remain.
The preview reads unsaved PGN on mount and Update preview, validates normal and
FEN setup games through the existing strict parser, and makes no AJAX or save
request. Empty or invalid text clears the board. Recovery generation strips
write controls and keeps the PGN display read-only.

Local verification passed: Node model/viewer/APEX adapter suites; 63 Python tests
across PGN viewer, APEX maintenance, MLE runtime and administration; viewer, ECO
and recovery generator freshness checks; and whitespace checks. Tests cover
unsaved preview updates, FEN setup, invalid/empty input, failed preview status,
zero server requests, disposal, selector order and membership, action placement,
page-local component uniqueness and the absent page-61 PGN_VIEWER callback.
The repository-wide P61 dependency sweep found compatible metadata/date tests;
no database, package, grant, manifest or application identity changes are needed.

DEV import and authenticated browser checks are pending explicit approval for
the privileged import. The target remains FREEPDB1 / ORAC / application 10030 /
ORAC_APX_PUB. Use the existing host receipt-aware APEX-only installer with a fresh
live backup and compare scope before import, preserving unrelated Builder edits.
After import, check create/edit, selector choices, visible actions, unsaved header
fill and preview, Save/Delete/Cancel, and responsive layout. No installed or
browser behaviour is claimed by this source verification.

### ORAC-CHESS-3 — DEV import, 21-Nov-2026

After explicit user approval, the receipt-aware APEX-only import succeeded in
FREEPDB1, workspace ORAC, application 10030 (ORAC_CHESS_ADMIN), parsing schema
ORAC_APX_PUB. A fresh live backup supplied the scoped import; all unrelated pages
and existing viewer assets were retained. Post-import export comparison confirms
that page 61 is the only changed page, and all 36 new content-addressed viewer
assets match the repository bytes exactly.

Installed APEX metadata confirms View, PGN, Game details and ECO Codes, with
SAVE, DELETE and CANCEL in the independent Actions region and HEADERS in PGN.
The Orac runner was paused under the maintenance procedure and restored; its
TCP listener is healthy. Backup, scoped source, import log and installed export
are under `/tmp/chess-game-pgn-20261121/`. Authenticated visual interaction with
the installed form remains unverified.

### Game action bar correction — DEV import, 21-Nov-2026

The Game page now uses the same title-free button-region template and fixed
footer styling as Opening and Gambit. Cancel and Delete use the left-hand slots;
Save uses the right-hand slot. The region remains outside the region selector.
The recovery export was regenerated and its consistency check passes.

The receipt-aware DEV10030 import succeeded. Fresh installed-export checks
confirm the footer template and button positions, and that page 61 is the only
changed page. Backup, import log and post-import export are under
`/tmp/chess-game-actions-20261121/`. The runner was restored after maintenance.
Browser verification reached the login page because the session expired during
import; the rendered correction remains unverified pending sign-in.

Focused source checks pass. The broader APEX maintenance suite reports 9 passed
and 6 failed: existing checks on Save first HTML attribute formatting, closed
link disclosure CSS, and video identity protection declarations. These failures
concern other pages and were not changed by this footer correction. The earlier
63-test result above predates the refreshed APEX export formatting.


## ORAC-CHESS-2 — ECO Codes selector placement (21-Nov-2026)

Opening (11) and Gambit (21) now include their existing ECO Codes region in
View at sequence 60, after all other selectable regions. Synopsis remains the
initial selection; Show All and remembered selection remain disabled. The
canonical source, ECO component configuration and generated recovery export
agree. Six focused selector checks passed, recovery generation `--check` and
`git diff --check` passed. Existing broader Chess checks still encounter
refreshed-export formatting assumptions, including missing ECO generator markers;
the ECO generator was not run in write mode.

The receipt-aware APEX-only DEV import succeeded for FREEPDB1 / ORAC / 10030 /
ORAC_APX_PUB, preserving the name Orac Chess Explorer and alias ORAC_CHESS_ADMIN.
A fresh live backup was patched only at regions 99100000000000011 and
99100000000000021; reversing the prepared changes reproduced that backup exactly.
The post-import export confirmed exactly the two sequence and two selector
properties. After reversing those properties, remaining differences were the
export timestamp, version SCNs and the host-owned installation receipt. No
Liquibase or plugin database deployment ran. The original governed runner was
restored and its listener started on 127.0.0.1:8765. Evidence is retained under
`/tmp/chess-eco-selector-20261121/`.

Rendered verification was attempted through the existing Openings browser tab.
Selecting Edit redirected to the application login because the session had
expired. Desktop and narrow-width visual checks of initial Synopsis, ECO
selection/hiding and Save/Cancel accessibility therefore remain unverified.


## ORAC-CHESS-5 entity navigation — source verification, 21-Nov-2026

Prepared source links the six collection descriptors and saved relationships to
existing entity pages in VIEW mode, while explicit Edit/Create actions carry EDIT.
Game descriptors use players with a `Game <id>` fallback. Normal-page Close uses a
bounded tab/session return stack; native dialogs close without submitting. The
navigation integration test covers a modal-to-normal handoff and reopening the
origin modal without duplicating its return frame. Unsaved modal changes prompt
before the handoff; actual APEX history, region-selection and PGN-state retention
still need browser acceptance.

Server controls use six uncached authorization schemes, protected request-only
mode/nonce/context items and a session-salted hash bound to app, session, page,
entity PK and mode. A separate early submit process raises a safe error for
read-only mutation requests. Video mutation AJAX explicitly posts the render
context and subject PK. These source contracts have tests; they are not proof of
installed mutation denial.

Read-only inspection verified FREEPDB1 and installed APEX 24.2.0. Installed API
metadata confirmed `APEX_UTIL.GET_HASH` accepts `P_VALUES` and `P_SALTED`, and
`CREATE_PAGE_ITEM` supports `P_IS_PERSISTENT`. The generated items use
`p_is_persistent=>'N'`; the installed import API has no
`p_session_state_storage` parameter. Oracle documents
[session-salted GET_HASH](https://docs.oracle.com/en/database/oracle/apex/24.2/aeapi/GET_HASH-Function.html)
and [Hidden item per-request memory state](https://docs.oracle.com/en/database/oracle/apex/24.2/htmdb/about-item-types.html).
The runtime mapping, missing/altered context denial and cross-tab isolation remain
unverified in an authenticated application session.

Source checks completed:

- **43 passed** across `test_orac_chess_entity_navigation.py`,
  `test_orac_chess_pgn_viewer.py`, `test_orac_chess_eco.py`,
  `test_orac_chess_concepts.py` and `test_orac_chess_variation_selector.py`.
- All **four Node test files** passed: browser model, APEX integration, viewer and
  entity navigation. Navigation covers nested/bounded frames, URL origin/app/page
  rejection, friendly routes, direct-load fallback, session isolation and the
  native modal handoff.
- ECO, viewer and recovery generators each pass `--check`; `git diff --check`
  passed. Generator reconciliation handles fresh Builder exports without ECO
  markers and removes duplicated generated page/static component definitions.
- Adding the Opening selector suite produced **49 passed / 6 failed** overall.
  Its remaining failures concern split SQL literal matching, omitted explicit
  default `N` metadata and compact versus spaced selector attributes. The two
  superseded descriptor-route assertions were updated for VIEW navigation.
- Maintenance/callback suites produced **11 passed / 10 failed**. The same ten
  failures were reproduced against unchanged HEAD exports/tests in an isolated
  baseline. They concern export formatting, existing page-51 disclosure CSS,
  hidden video metadata assertions and older Query Chess page-120 behavior.
  Those baseline failures were not represented as successful verification.

No APEX import, schema change, grant change or privileged database write was
performed. The recovery export was regenerated and retains its stronger
withdrawn-runtime Game/Variation restriction. See the
[concrete deployment scope](entity-navigation-deployment.md) for affected pages,
shared authorization/static assets, fresh-backup requirements and receipt-aware
import procedure. A fresh backup and assembled scoped export must be prepared
after privileged approval; this record does not claim they already exist.

Before completion, deploy through that route and verify authenticated forged
SAVE/DELETE/LINK/UNLINK and video callbacks with missing/altered/stale contexts;
check both cross-tab open orders and unchanged database rows/versions on denial.
Then verify all six descriptor/PK routes, meaningful LOV link text, explicit
Edit/Create success and stale-version rejection, filtered/paged return paths,
nested/modal navigation, PGN playback, video Watch and ECO expansion at desktop,
tablet and mobile widths. No installed security or rendered UI acceptance is
claimed here.


### ORAC-CHESS-5 — DEV import, 21-Nov-2026

After the user's explicit “Please import” approval, the receipt-aware host
APEX-only import completed in FREEPDB1 / ORAC / application 10030, alias
ORAC_CHESS_ADMIN, parsing schema ORAC_APX_PUB. A fresh privileged export supplied
the staging source; comparison against the existing repository baseline found
only export property ordering/default omission on the affected live pages.
Unrelated live pages and existing asset graphs were preserved.

The first import rejected the invalid page-item protection code `C`. The source
was corrected to the installed item's session-checksum code `S`, both packaged
exports were regenerated, and the scoped retry succeeded. The Orac runner was
restored in the finally path after each attempt. Final import log contains no
ORA/PLS/SP2 errors and confirms commit; the restored runner (PID 1751555 at
verification time) opened its TCP listener on `127.0.0.1:8765`.

Fresh installed-export comparison verified:

- The intended 14 pages were imported: 10, 11, 20, 21, 30, 31, 41, 50, 51, 60,
  61, 70, 71 and 81, with six new uncached edit authorization schemes.
- All ten unselected pages remain byte-for-byte equal to the fresh pre-import
  export: 0, 1, 22, 40, 80, 90, 110, 111, 120 and 9999.
- All 37 new content-addressed static files equal the repository bytes exactly.
  Old graphs were retained for unchanged consumers, including page22.
- All 18 mode/nonce/context items are installed with `p_is_persistent=>'N'`;
  VIEW_MODE uses session-checksum protection `S`, and the exported native Hidden
  attributes confirm `value_protected='Y'`.
- Host receipt status is `installed`, with application/workspace identity 10030 /
  6124117855177754. A read-only boolean comparison returned `MATCH` between the
  host receipt marker and installed `ORAC_INSTALL_RECEIPT`; marker values were
  not exposed.

After the protection-code correction, the three new entity-navigation contract
tests passed and all three generator `--check` commands passed again. Earlier
focused/Node results and baseline test limitations remain as recorded above.
Evidence is under `/tmp/orac-chess-5-deploy/`: `before/f10030.sql`, `scoped.sql`,
`import.log`, `after/f10030.sql`, `verification.json`,
`receipt-verification.log` and `runner-restart.log`.

The desktop browser reload reached Chess Sign In because the import expired its
session. Authenticated desktop/tablet/mobile navigation, mutation denial,
cross-tab isolation, edit/create save paths and PGN/video/ECO interactions remain
unverified pending user sign-in. The import and metadata checks do not establish
those runtime behaviors, so ticket acceptance is still incomplete.

### ORAC-CHESS-5 — Close correction, 21-Nov-2026

The user reported that read-only detail pages did not show Close and requested
Cancel-like return to the previous Interactive Report. A fresh installed export
confirmed that all six Close definitions existed, used the Cancel region, had no
edit authorization, and required the strict condition `VIEW_MODE = VIEW`.
Installed Buttons Container and Standard templates both contain the Close slot.
Readonly field conditions instead use a null-safe default: missing mode means
VIEW. This established a visibility-contract mismatch; missing request-only mode
on the reported path remained an unverified hypothesis because no authenticated
pre-fix session was available for inspection.

Close now uses the same null-safe readonly expression as the fields:
`nvl(:P<page>_VIEW_MODE,'VIEW') <> 'EDIT'`. It explicitly skips validation, retains
the existing non-submitting return helper, and copies each page's Cancel region,
position and template. Commentary therefore uses its working CHANGE slot.
Existing Edit-mode Cancel and all mutation guards remain unchanged.

The five entity-navigation contract tests passed, including both exports and
checks that Close uses the working Cancel placement, has no edit authorization,
is validation-free and uses the missing-mode readonly default. All three
generator checks and `git diff --check` passed.

The existing approved deployment authority covered a receipt-aware corrective
DEV import. Its fresh live-derived staging export changed only the six Close
button definitions on 11, 21, 31, 51, 61 and 71. The import succeeded; post-export
comparison verified every other component on those pages unchanged and all 18
other pages byte-for-byte unchanged. APEX normalized the PL/SQL condition to its
EXPRESSION/language-PLSQL metadata. The host receipt returned MATCH. The finally
path restored runner PID 2097040, which opened its listener on
`127.0.0.1:8765`.

Backup, exact scoped source, final export, import log, receipt check and comparison
summary are in `/tmp/orac-chess-5-close-fix/`. Installed metadata verification does
not establish rendered visibility or return behavior; authenticated browser
acceptance is recorded separately when available.

### ORAC-CHESS-5 — navigation bootstrap correction, 21-Nov-2026

Authenticated browser evidence after the Close-visibility correction showed Close
on the Opening detail page but clicking it did not return. The console reported
that the APEX-expanded `r/orac/10030/files/static/.../navigation.mjs` URL could not
be resolved as an ES module specifier, followed by
`window.oracEntityClose is not a function`. This established the immediate return
failure: the inline static import treated APEX's relative file URL as a bare
module name, so the navigation helper was never installed on either the report
or detail. The same browser run reported that Related records required a template
with an ID attribute and that its region element could not be found.

Both inline bootstrap producers now use
`import(new URL(asset, document.baseURI).href)` before invoking
`installNavigation`. The generated navigation and Related records regions use
the standard ID-bearing region template. A new test executes the actual emitted
bootstrap for all 14 affected pages with an APEX-style relative file URL, checks
its resolved absolute URL and verifies one installer call. All six
entity-navigation contract tests passed; all three generator checks and the
whitespace check passed.

A fresh live-derived, receipt-aware corrective import changed only the 14
navigation regions and four existing Related records regions (11, 31, 61, 71).
The installed export confirms the absolute module loader and ID-bearing templates;
comparison verified all other page components preserved. The receipt returned
MATCH. Runner PID 2106422 was restored in the finally path and its listener opened
on `127.0.0.1:8765`. Evidence is under
`/tmp/orac-chess-5-navigation-fix/`, including before/scoped/after exports,
`import.log`, `receipt-verification.log` and `verification.json`.

These installed-source checks do not replace an authenticated return-path check
following this correction; that browser outcome is recorded separately below
when available.

### ORAC-CHESS-5 — numeric friendly return routes, 21-Nov-2026

The authenticated follow-up found that the module now loaded and Close was
visible, but Close still did not return. The rendered Opening bootstrap contained
a numeric friendly fallback `/ords/r/orac/orac_chess_admin/10?session=...`; its
actual detail URL likewise used `/11`. The helper allowed named friendly aliases
but rejected these numeric endpoints. Its rejected fallback reached the APEX
redirect function as null, producing the observed `startsWith` TypeError. This
rendered-source and console evidence established a second return-path defect.

The URL validator now accepts numeric friendly endpoints only when their page
number is in the existing allowlist. Close also refuses a null/invalid fallback
before calling APEX redirect. An executable browser-module integration test uses
the actual numeric report/detail URL shape: it checks storing the report origin,
history return from detail, direct-detail collection fallback and safe rejection
of invalid numeric pages/fallback origins. That Node test file and all six Python
entity-navigation tests passed. All three generator checks passed.

The narrow receipt-aware DEV import changed 14 navigation-region module URLs and
added one standalone content-addressed `navigation.mjs`; other viewer graphs and
references were retained. The installed module bytes equal the source, all 115
existing static files were preserved, and all other page components compare
unchanged against the fresh live backup. The host receipt returned MATCH. Runner
PID 2115074 was restored and opened its listener on `127.0.0.1:8765`.
Evidence is in `/tmp/orac-chess-5-numeric-fix/`, including fresh before/scoped/after
exports, import/receipt logs and `verification.json`. Rendered acceptance after
this final correction is recorded separately when available.

### ORAC-CHESS-5 — authenticated Close acceptance, 21-Nov-2026

After the numeric-friendly-route correction, authenticated desktop browser
interaction confirmed:

- Openings saved **Sparse** report → **Yusupov-Rubinstein System** → visible
  **Close** → Openings, with **Sparse** still selected.
- Gambits → **King's Gambit** → visible **Close** → Gambits.
- Variations → **Sicilian Defense Main Line** native modal → its action-region
  **Close** (not the window X) → the underlying Variations report.
- Concepts saved **Default** report → **Converting an Advantage** → visible
  **Close** → Concepts, with **Default** retained.
- Games → **Avalon211 vs Vinh-BOT** → visible **Close** → Games.

The Commentary collection was empty, so no saved Commentary row was available to
exercise read-only page71. No fixture or catalogue data was created for that
check. Its installed condition, placement and return bootstrap are covered by
source/installed metadata checks, but its rendered Close behavior remains
unverified. Tablet/mobile, broader nested navigation and original mutation-denial
acceptance remain outside these desktop Close checks.

A separate original-ticket defect was observed while checking Variations: the
Opening LOV column on report30 generated a route containing
`/11?p11_opening_id=Sicilian%20Defense`, passing display text where an Opening PK
is required. This was not changed by the narrow Close correction and prevents
claiming complete ORAC-CHESS-5 relationship-route acceptance. It requires a
separate source fix and authenticated verification of PK-based LOV link routing.


## ORAC-CHESS-6 — video title links and DEV import, 21-Nov-2026

Opening 11, Gambit 21 and Concept 51 now render related-video titles as escaped
external links in both VIEW and EDIT, guarded by the existing case-insensitive
`^https?://` rule. URLs use `apex_escape.html_attribute`; titles use
`apex_escape.html`. Unsupported or missing URLs retain plain escaped titles.
Links use `target="_blank"` and `rel="noopener noreferrer"`. Bold titles,
creator/duration and Watch/Edit/Unlink controls are preserved. The page40 Videos
report already uses `#VIDEO_URL#` and was preserved. Remaining `r.title`
references are the escaped link label and the deliberate plain-text fallback;
Watch remains a separate existing action.

The receipt-aware DEV import completed against FREEPDB1 / ORAC / application
10030 / ORAC_CHESS_ADMIN / ORAC_APX_PUB. A fresh live export was the staging base;
only the three related-video region sources were replaced. Post-import source
comparison joined APEX export continuation chunks and confirmed exact prepared
PL/SQL in all three regions. Every other exported component was retained;
expected changes were the host receipt marker/version, application import SCN
and export timestamp. Receipt verification returned `MATCH`, import logs contained
no ORA/PLS/SP2 errors, and the restored runner PID 2148494 started its listener on
127.0.0.1:8765. Backup, scoped import, installed export and evidence are under
`/tmp/orac-chess-6-deploy/`, including `verification.json` and identity/import logs.

Validation: viewer generator `--check`, recovery regeneration and `--check`, and
`git diff --check` passed. The three focused related-video title, separator and
leading-action tests passed. The requested four-module suite returned 42 passed
and 15 failed. A baseline rerun with only the new title expressions removed and
the new test deselected returned 41 passed and the same 15 failures; the title
expressions were then fully restored. These existing failures are export/assertion
drift outside this ticket:

- `test_video_creator_popup_searches_source_and_author_but_returns_creator`
- `test_eco_editors_stage_changes_and_keep_context_read_only`
- `test_related_video_returns_preserve_observed_subject_state`
- `test_related_video_native_lov_searches_only_unlinked_candidates`
- `test_video_modal_uses_protected_origin_and_safe_subject_links`
- `test_report_entity_lovs_preserve_numeric_keys_and_edit_links`
- `test_link_video_disclosures_look_like_buttons`
- `test_concept_video_tabs_and_reciprocal_controls`
- `test_generated_date_acceptance_uses_early_server_normalisation`
- `test_save_first_status_renders_html` (main and recovery)
- `test_closed_native_link_disclosures_hide_confirmation` (main and recovery)
- `test_derived_video_identity_is_client_mutable_and_record_id_stays_protected`
  (main and recovery)

Authenticated desktop/narrow VIEW/EDIT browser checks were not performed in this
pass. Separate-tab behaviour, keyboard focus and live action usability remain
manual acceptance checks; source and import evidence do not establish them.


## ORAC-CHESS-7 — relationship drawers, 21-Nov-2026

The source now generates 12 association report managers and a scalar alias
drawer. The shared form wrappers compose creation and association under a caller
savepoint; approved database APIs and relationship types remain unchanged.
Variation/Game/Commentary ownership remains subject to existing required-owner
rules, with no invalid detach action.

Source evidence is under `/tmp/orac-chess-7/`: the plan, preserved baseline,
pytest logs, fresh live backup and scoped import assembly. The final focused
Python suite passed 69 tests, including three new relationship-generation tests;
15 Concept tests also passed with the repository root on PYTHONPATH.
The browser-module tests exercise exact origin/version/token matching, forged and
stale returns, cancellation without writes, row-target unlink, serialised
mutations, late-result rejection and preservation of unsaved parent values.
Rollback-only live database acceptance passed
`CHESS_RELATIONSHIP_DRAWER_ACCEPTANCE_PASSED` and
`CHESS_SUBJECT_VIDEO_ACCEPTANCE_PASSED`, including duplicate/stale rejection,
composed create/link rollback with no orphan, association-only unlink and caller
transaction ownership. All disposable fixtures rolled back. The log is
`/tmp/orac-chess-7/association-acceptance.log`.
Read-only Oracle DBMS_SQL parsing passed the generated reports, callbacks, Link
drawer and shared form Save/context adapters in verified FREEPDB1. The receipt-aware scoped DEV import completed on 21-Nov-2026 at 22:54:44. The
first attempt stopped at an empty PL/SQL block left by staging removal of an old
authorization definition; staging was corrected to retain `null;` statements and
the complete scoped import then succeeded. The maintenance runner was restored
in its finally path as PID2338155. No schema installation was performed.

Critical host verification confirmed application10030, aliasORAC_CHESS_ADMIN,
workspaceORAC and parsing schemaORAC_APX_PUB. The host installation receipt is
`installed` and its marker matches `ORAC_INSTALL_RECEIPT`; marker values are not
recorded here. The post-import export confirms all six new native right drawers,
208 page PL/SQL/content sources equal to staging, 12 authorization sources equal,
39 exact new static assets, all116 old static assets retained byte-for-byte,
16 unaffected pages unchanged and unique same-type component IDs. Evidence:
`/tmp/orac-chess-7/installed-metadata.log`, `after/f10030.sql`, `import.log` and
`postdeployment-verification.json`. All viewer/ECO/recovery generator checks and
`git diff --check` passed again after import.

Authenticated browser acceptance remains separate; source, installed-export and
mocked-browser checks alone do not establish live UI acceptance.

### ORAC-CHESS-9 — large relationship report rendering (22-Nov-2026)

The recorded APEX debug error for Opening 192 was `ORA-06502` at the
relationship report's Unlink button assembly. Its accumulated `CLOB` was
concatenated directly with the numeric related-record ID. A DEV SQL reproduction
confirmed that the numeric operand fails once the accumulated report exceeds
32 KB; converting the ID explicitly to text preserves the `CLOB` and succeeds
at 40,018 characters. Filtering the collection report was the route into the
record, rather than the cause of the rendering failure.

The shared relationship generator now uses `to_char(r.id)` for the Unlink
button's `data-target`. Both canonical and recovery exports contain the same
correction in twelve relationship reports and twelve maintenance-drawer copies.
No link targets, checksums, signed contexts, authorisation or mutation handling
changed. The source regression checks all 24 emitted reports in both exports;
57 focused relationship, navigation, Opening selector and administration tests
passed. Viewer and recovery generator checks and `git diff --check` passed.

The authorised DEV import used a fresh live export and the receipt-aware host
installer. Assembly changed only those 24 expressions, preserving all other live
components. Evidence is retained under `/tmp/orac-chess-9/`, including the fresh
backup, scoped export, changed component IDs, import and maintenance logs.
The runner was restored as PID 2992076 and its listener on `127.0.0.1:8765` was
verified healthy. Post-import verification confirmed application 10030 / ORAC_CHESS_ADMIN / ORAC /
ORAC_APX_PUB and an installed receipt whose host marker matches. The fresh
post-import export contains exactly the 24 corrected report sources and the
expected host receipt refresh; 1,249 other component definitions are unchanged.
A temporary APEX-session harness executed the complete generated Gambits renderer
for Opening 192 with its EDIT branch enabled and returned 83,625 characters
without error. The harness forces the EDIT flag only in its test source; it does
not establish authenticated role or browser behaviour. Its temporary session was
deleted and no domain data was changed. Authenticated browser acceptance
of filtered Edit, unfiltered Edit, VIEW and Cancel remains outstanding.

### ORAC-CHESS-10 — Video relationship rendering (22-Nov-2026)

Observed facts: DEV debug record `3197092`, matching the supplied Video error,
records `ORA-00904: "T"."DESCRIPTION": invalid identifier` in the
`video_variation` report on page41. The public `CHESS_VARIATION_V` exposes
`ANNOTATION`, with no `DESCRIPTION` column. Other relationship target views
expose `DESCRIPTION` as expected.

Derived conclusion: the shared report generator applied the wrong descriptive
column to Variation targets. It now selects `ANNOTATION` for Variations while
retaining `DESCRIPTION` for other entities. The generated Video and Concept
reports, including maintenance copies on pages241 and251, contain the correction
in both canonical and recovery exports. Signed contexts, authorisation, load
conditions, mutation APIs and optimistic locking are preserved. No remaining
hypothesis is needed to explain the recorded invalid-identifier failure.

Validation: 12 relationship/navigation tests passed, including coverage of all
four Variation reports in both exports. Viewer and recovery generation checks
and `git diff --check` passed. Live admin metadata verified SYSTEM / FREEPDB1;
bounded queries using `ANNOTATION` against both relationship views completed
without error. These checks do not establish authenticated browser acceptance.
The receipt-aware DEV import completed on 22-Nov-2026 at 11:14 using a fresh
live rollback export. Identity verification confirmed application10030 /
ORAC_CHESS_ADMIN / ORAC / ORAC_APX_PUB in FREEPDB1, with an installed host
receipt matching the application marker. Post-import comparison confirmed exactly
four corrected report sources and the receipt refresh, with component inventory
unchanged and 1,269 other components preserved. All four complete installed
report sources parsed successfully under the APEX parsing schema. The maintenance
runner was restored as PID33826. Backup, scoped import, logs and comparison
evidence are under `/tmp/orac-chess-10/`. A temporary-session harness executed
the complete corrected Video and Concept Variation renderers in both VIEW and
EDIT branches without error: page41 returned 33 and 2,368 characters, and page51
returned 33 and 2,380 characters respectively. These existing records had no
linked Variation rows; the report SQL still compiled and executed. The harness
forces the EDIT flag only in its test source, deletes its temporary sessions and
makes no domain writes. It does not establish authenticated role or browser
behaviour. Authenticated browser acceptance remains outstanding.

## ORAC-CHESS-11: direct video counts and read-only modal (22-Nov-2026)

Packaged source now covers eleven Interactive Reports: pages10/20/30/50;
Variations on11/21 and relationship drawers211/221; and the three supported
subject reports on81. Page122 is a read-only native modal with protected,
nonpersistent subject context and a non-submitting Close action. Existing
mapping views remain the authoritative source of direct relationships.

Focused source tests in `tests/test_orac_chess_video_reports.py` verify exact
scope, numeric counts and zero handling, conditional escaped native links,
preserved report binds/predicates, static four-subject listing, safe video-title
links, authenticated/checksummed context, no mutation processes and stable
unique component IDs. They also verify full-generator idempotence and both
packaged exports. HTML-expression RAW syntax follows Oracle's documented
[output escape filters](https://docs.oracle.com/en/database/oracle/apex/24.2/htmdb/controlling-output-escaping-in-substitution-strings.html).

The existing `test_orac_chess_apex_maintenance.py` currently has eight failures
which were reproduced unchanged against the HEAD exports under
`/tmp/orac-chess-11/baseline`: former disclosure/unlink markup expectations,
whitespace-sensitive HTML attributes and the previous hidden-item protection
serialization. Those baseline failures were not changed by this ticket.

The approved initial receipt-aware DEV import completed on 22-Nov-2026 at 11:49.
A second approved correction completed at 21:06:59, replacing separate Watch
controls with safe linked video titles and placing Videos immediately before
ECO Codes in the default Opening, Gambit and Variation report layouts. Other
defaults append Videos. Private saved report layouts are preserved. Both imports
used fresh live backups and `DockerPluginApexAppInstaller`; the governed runner
was paused and restored, finally as PID 1545803.

Host verification confirmed FREEPDB1 / ORAC / app10030 ORAC_CHESS_ADMIN /
ORAC_APX_PUB and an installed receipt whose marker matches the application.
The correction's fresh before/after exports contain exactly three changed
default report selections, one changed page 122 source and the host receipt
refresh; component inventory is unchanged and 1,296 other definitions, including
security and static assets, are byte-for-byte preserved. Original initial-import
backups and evidence remain alongside unique `before-title-order` and
`after-title-order` correction backups under `/tmp/orac-chess-11/`.

Final source verification passed 67 tests across the video reports, entity
navigation, relationship drawers, PGN viewer and administration suites, including
seven focused video-report cases. Viewer, ECO and recovery generator checks and
`git diff --check` passed. The recovery export retains withdrawn-runtime
Variation/Game maintenance restrictions.

The configured inspection connection exposes no Chess mapping views. With the
user's explicit privileged DEV verification approval, the mapped provisioning
connection used documented `APEX_SESSION` and `APEX_EXEC` APIs to execute the
actual installed sources. The harness explicitly verified local-query
CURRENT_USER=ORAC_APX_PUB, deleted its temporary sessions and made no domain
writes. All eleven report queries executed successfully: 753 sampled rows
matched direct mapping counts, comprising 729 plain zero values and 24 positive
native links. The three Image reports executed with zero existing linked rows.

The exact installed page 122 source executed for Opening 83 (two linked titles),
Gambit 124 (three), Variation 61 (empty) and Concept 179 (three). The harness
checked direct video membership, escaped title/channel text, safe linked title
URLs and 14 malformed, unsupported, null or nonexistent contexts returning the
empty message. No existing positive Variation association was available. Logs
are `final-sql-acceptance.log` and `title-modal-acceptance.log`;
`correction-postdeployment.json` records exact component preservation. These
checks use public APEX APIs rather than an unmapped database connection or an
internal parse-as-user API.

Authenticated Chrome browser checks after the final correction confirmed the
Opening, Gambit and Variation Primary report headers place Videos immediately
before ECO Codes. Vienna's count 2 opened the correct two-title modal with
channel/runtime details. With a Row text contains Vienna Game filter active,
Close returned to the same one-row filtered report and restored focus to the
count. Selecting Vienna Game Basics opened the correct YouTube video
`8r6HdNDlBak` in a new tab; playback and runtime 23:33 were observed, then the
temporary tab was closed. The modal remained readable and fitted the screen at
768×1024 tablet size, with working title links and Close; desktop checks used
1440px width and the normal viewport was restored.

The Concepts Primary report's Pawn Storms count 3 opened the correct three
linked titles with creators/runtimes; Close returned to its 51-row report.
Earlier browser checks confirmed plain zero values, numeric ascending sorting
starting at 0 and descending sorting starting 3, 3, 2. Private Sparse/Default saved
report layouts remained available. These observations establish bounded desktop
and tablet coverage, not positive navigation from all eleven report regions.
No positive Variation mapping existed; Image and nested 211/221 positive browser
routes, unsupported-URL rendering and live add/remove-link behaviour were not
exercised. No fixture writes or performance benchmark were performed.

ORAC-CHESS-11 was confirmed in Review on the Vikunja board (task 11, project 3,
view 16, bucket 19). The remaining coverage limits above remain explicit review
notes.


## ORAC-CHESS-12 source correction — 22-Nov-2026

The Video collection's explicit Edit column now supplies `P41_VIEW_MODE=EDIT`;
title navigation still supplies VIEW. Relationship form wrappers 211, 221,
231, 241 and 251 now use their own named and numeric render authorisation.
Process sources are decoded before page-item remapping, so SQL literals split
across export lines cannot leave `P41_ORIGIN_EXPECTED` in wrapper 241's Save
video process. Existing API ownership, savepoints, optimistic-lock checks and
recovery restrictions remain in place. No database object, grant, schema or
migration changed.

Relationship dialog URLs identify their originating `chess-related-*` region.
The browser captures the exact drawer token during capture-phase click handling,
before framework dialog handlers can consume the event. Matching successful
returns update only the parent's row-version item, then refresh that report once;
unsaved entity fields remain intact. Unrelated, forged-token and stale-version
returns remain rejected. Framework interception is a source-supported explanation
of the missing refresh, not an observed authenticated browser diagnosis.

Validation: 56 focused Python cases passed across entity navigation, relationship
drawers, administration and video reports. Thirteen PGN viewer cases also passed.
The Node relationship suite passed, including intercepted Link/Create returns
for Opening, Gambit and Concept, exact token/version rejection and unsaved-field
preservation. Viewer and recovery generator checks passed after regeneration;
`git diff --check` passed. The broader legacy APEX maintenance suite has eight
failures (seven cases pass); running the same suite against HEAD exports in
`/tmp/orac-chess-12-baseline` reproduced all eight. These cover superseded inline
relationship controls and export formatting/property expectations, and were not
changed as part of this correction.

The initial source-only handoff left deployment pending approval; the approved
import evidence below supersedes that status. The receipt-aware host route is
`DockerPluginApexAppInstaller`, targeting DEV FREEPDB1, workspace ORAC,
application 10030, alias ORAC_CHESS_ADMIN, parsing schema ORAC_APX_PUB. Begin
with a fresh live export and receipts, merge only this correction into that
export, retain the backup and scoped import log, and require the application
marker/host receipt to report MATCH after import. Preserve the governed runner's
command/environment and confirm runner health afterwards. Do not use a raw SQL
import or whole-plugin installation. Source staging/check commands are:

```sh
python3 plugins/orac_chess/tools/generate_viewer_apex.py --check
python3 plugins/orac_chess/tools/generate_mle_recovery.py --check
```

The scoped merge must cover the Video Edit worksheet column on page 40;
relationship report sources on pages 11, 21, 41 and 51 (including Opening
Aliases); wrapper definitions on pages 211, 221, 231, 241 and 251; and the new
content-addressed browser asset graph plus its generated references. Existing
ORAC-CHESS-11 report changes are separate pending workspace work and must be
preserved, as must live saved reports and unrelated Builder edits. The generated
repository exports include both tasks and are not themselves a fresh scoped
live import artifact.

Pending authenticated acceptance after import: create Video from edited Opening,
Gambit and Concept; edit an existing Video through the Videos collection; link
existing Videos and confirm immediate owning-report refresh; keep an unsaved
parent field through each return and save successfully using the returned
version; and verify a genuinely concurrent parent edit still raises the
optimistic-lock error. At that source-only checkpoint, no live import, domain writes or rendered
acceptance had been performed for this correction.

The extended ORAC-CHESS-12 correction separates eleven foreign-key descriptor
links from LOV display substitutions on collection pages 10, 30, 60, 70 and
Image page 81. Each report projects an unformatted numeric `CHESS_NAV_<ID>`
column, hidden from display with no LOV, and uses that key only in its VIEW URL.
The visible columns retain their existing descriptor LOVs and link labels.
Projections live inside the video-count base-query markers so repeated count
regeneration preserves them. The expanded focused suite passes 70 Python cases;
both generators remain deterministic. This addresses the source cause of
navigation such as `P21_GAMBIT_ID=Elephant Gambit` reaching a numeric item.

Approved deployment preparation is staged under `/tmp/orac-chess-12/` with a
fresh live `before/f10030.sql`, `prepare_scoped.py`, `scoped.sql` and `scope.json`.
The staged merge retains all historical assets and adds 39 immutable graph
resources under unused IDs. It also adds eleven numeric navigation columns and
patches live definitions rather than replacing whole pages. Before the pending
Close investigation, scope evidence records 96 changed existing component
definitions, 50 additions and 1,174 preserved definitions. Import was held
pending that diagnosis; the following evidence records its later release and
deployment.


The Close-button report was checked in authenticated Chrome before deployment.
The existing VIEW Close was visible, hit-testable and returned successfully for
Gambit King's Gambit 181, Opening Vienna Game 83 and Concept Back-Rank Mate 150
at 1280×800; the Concept route also passed at 768×800. The missing Close symptom
was not reproduced, so no button or layout change was made.

With the user's explicit import approval, the fresh-live-derived scoped export
was imported on 22-Nov-2026 at 22:52:47 using `DockerPluginApexAppInstaller`.
The preflight and post-import metadata both confirmed FREEPDB1 / ORAC /
10030 / ORAC_CHESS_ADMIN / ORAC_APX_PUB and receipt marker MATCH. The import
committed cleanly in 5.33 seconds. No raw SQL import or full plugin installation
was used. The governed runner was restored with its original command, working
directory and environment as PID 1821982. Host status confirmed it running and
the TCP bridge listening on 127.0.0.1:8765; its initialisation and probe passes
were observed in the restart log.

Fresh post-import export comparison passed: 1,320 component definitions are
installed, with exactly the staged component inventory. Of the existing
components, 1,173 definitions are byte-for-byte preserved. The 96 intended
existing-definition changes and 50 additions match the scoped artifact after
normalising APEX's SQL literal wrapping; the only additional change is the
host receipt setting. All 194 static-file byte hashes match the scoped artifact,
including preserved historical graphs. Every wrapper process is free of its
original page's item references. All eleven numeric navigation keys are present.
These comparisons preserve ORAC-CHESS-11 report work, existing saved reports and
unselected Builder definitions.

Bounded installed-query acceptance used documented APEX_SESSION and APEX_EXEC
APIs and verified CURRENT_USER=ORAC_APX_PUB. All seven affected report queries
executed, and all eleven navigation aliases matched their original numeric
foreign keys across 201 sampled rows. The temporary APEX session was deleted;
no Chess domain data was changed. Evidence is retained in
`/tmp/orac-chess-12/`: `before/f10030.sql`, `scoped.sql`, `scope.json`,
`deployment-run.log`, `import.log`, `installed-metadata.log`,
`after/f10030.sql`, `postdeployment.json`, `navigation-sql-acceptance.log` and
`runner-restart.log`. Authenticated post-import browser acceptance remains a
separate check; source/SQL verification does not establish live drawer-save or
concurrent-edit behaviour.

The initial scoped deployment introduced an Opening rendering error, reported
with debug identifier 3200139. The repository generator was correct; the
one-off staging transform inserted the Alias region's triggering-element
argument into its first `p_values` call, which was `apex_util.get_hash`, instead
of its `apex_page.get_url` call. This unsupported hash argument caused the
runtime rendering failure. The initial component comparison proved parity with
the staged artifact, but did not prove parity with the reviewed canonical source
or execute the affected dynamic region. The staging transform now targets the
URL call specifically. A regression assertion checks that Alias hashing has no
triggering-element argument and that its dialog URL does.

A fresh live backup was taken under `before-alias-repair/`. The corrective
receipt-aware import completed at 22:58:37, changing only Aliases region
27430604072874929 to the canonical repository source and refreshing the host
receipt. Post-repair export confirms all 1,320 definitions remain installed;
1,318 are byte-for-byte preserved, with only that region and the receipt setting
changed. All 194 static-file byte hashes and eleven numeric navigation keys are
preserved. Decoded Aliases source is identical across repository, corrective
staging and installed export. The target and receipt marker MATCH were verified
again. The runner restarted as PID 1838502; host status and the TCP listener were
confirmed.

Runtime region checks now execute the installed source, rather than relying on
export matching. A disposable APEX session and public APEX_EXEC.EXECUTE_PLSQL
compiled and executed all thirteen changed relationship dynamic regions under
CURRENT_USER=ORAC_APX_PUB in both VIEW and explicitly authorised EDIT contexts:
26 successful executions, including Opening Aliases, Gambits and Related videos.
The temporary session was deleted and no Chess domain data was written. The
corrected focused drawer suite passes eight cases. Corrective evidence is
`alias-repair.sql`, `alias-repair-scope.json`, `alias-repair-import.log`,
`alias-repair-installed-metadata.log`, `after-alias-repair/f10030.sql`,
`alias-repair-postdeployment.json` and `dynamic-region-acceptance.log` under
`/tmp/orac-chess-12/`. Post-repair authenticated browser checks remain separate
from these source and SQL checks.

Authenticated Chrome checks after the repair confirmed Vienna Game 83 VIEW
renders without the reported error, exposes Close and returns to Openings.
Opening the same record in EDIT and selecting Create New under Videos opened
wrapper 241 with an enabled Title field, Save and Cancel, and no read-only error.
Cancelling the drawer and then the parent returned to Openings without writes.
The post-import checks also confirmed Videos collection Edit opens EDIT while
title navigation retains VIEW; Variation descriptor navigation reaches Elephant
Gambit using numeric ID 196; and Gambit 181 and Concept 150 Create Video drawers
are editable and cancel successfully. Close returned from the checked views.

These browser checks and the 26 installed dynamic-region executions establish
bounded rendering/navigation/editor-access coverage. A committed Link/Create
return, immediate report refresh, parent row-version adoption, subsequent parent
save and a genuine concurrent-edit conflict were not exercised against live
Chess data. Their client contracts are covered by Node regression tests; no
live domain-write acceptance is claimed. The final focused Python suite passes
71 tests; viewer/recovery generator checks and `git diff --check` pass.


## Canonical export filename — 22-Nov-2026

The canonical source for application 10030 is now
`apex/orac_chess_explorer.sql`. The manifest, generators, tests and current
installation documentation use that path. Historical entries above retain the
former `orac_chess_admin.sql` filename as recorded at the time. This rename
changes no export bytes, application identity, URL alias or database objects.

The host package loader resolves both manifest export references to the renamed
file. Viewer/recovery generator checks and whitespace checks pass. The wider
filename-consumer suites produced 94 passes and ten content-assertion failures;
all ten reproduce in an isolated copy with the former filename, confirming they
are independent of this rename. No application import is needed for this
repository filename change.

## Top Close source preparation — 22-Nov-2026

The packaged source now adds a normal-flow Close action above each VIEW detail
record on pages 11, 21, 31, 41, 51, 61 and 71. Its dedicated Buttons Container
region has sequence 1, a stable `chess-view-navigation` identifier and no region
display-selector membership or parent tab. The button uses the native NEXT
slot, the existing `oracEntityClose()` browsing-context return helper, no
validation or submission, and no Edit authorisation. Both region and button use
the same null-safe VIEW condition. The existing footer Close and EDIT Cancel
remain. Relationship wrappers remove both new components before clone identity
allocation, preserving their existing component IDs and avoiding dangling
button references. No browser asset changed.

This is a source-only addition. The user's later instruction was to commit the
changes, so deployment preparation stopped before any top-action import or
runner maintenance. A fresh backup is retained as
`/tmp/orac-chess-12/before-top-close/f10030.sql`. `top-close.sql` and
`top-close-scope.json` contain exactly seven new regions and seven new buttons;
all 1,320 existing component definitions are byte-for-byte preserved and asset
changes are zero. `prepare_top_close.py` and `run_top_close_maintenance.py` are
prepared maintenance artifacts, not evidence of execution.

The focused Python suite passes 73 cases, including all seven top-action
contracts in the main and recovery exports, absence from wrappers and page
component ID uniqueness. Viewer/recovery checks pass on a second generation,
and `git diff --check` passes. The top action has not been rendered or checked
on the reported device; no device-specific root cause or live fix is claimed.
The currently installed DEV application remains at the successful Alias repair
and numeric-navigation deployment recorded above.

## ORAC-CHESS-16 — Game PGN field fill and DEV import, 23-Nov-2026

On page 61, **Fill empty fields from PGN** previously submitted the form. The
request-local edit context was lost when APEX rendered the page again, so it
displayed the read-only **Close** action. The button now calls a protected
on-demand process that validates the complete PGN through the existing game API.
The response fills only blank metadata fields in the open form. **Save** and
**Cancel** stay available, and a response for earlier PGN text is discarded.
The read-only recovery export omits the Fill button, action and callback.

The receipt-aware import completed at 02:36 on 23-Nov-2026 in DEV FREEPDB1,
workspace ORAC, app 10030, alias `ORAC_CHESS_ADMIN`, parsing schema
`ORAC_APX_PUB`. SQLcl verified the installation receipt before and after the
import. The fresh post-import export contained 1,322 components. The comparison
verified the four scoped page 61 component changes, the host receipt update
and 1,317 unchanged component definitions. SHA-256 hashes matched for all 194
static assets. The Orac runner was restored as PID 2420571 and its TCP bridge
was listening on `127.0.0.1:8765`. The backup, staged export, import log,
installed export and comparison are in `/tmp/orac-chess-16-deploy/`.

The focused suite passed all 60 tests. The wider run passed 62 tests and had
four Query Chess page 120 failures, all reproduced against the unchanged
baseline. The viewer and recovery generator checks and `git diff --check`
passed. Authenticated browser verification remains pending because the browser
session expired.

### ORAC-CHESS-16 — PGN Fill button placement follow-up (23-Nov-2026)

The requester confirmed the functional fix and requested the Fill button on its
own row, right-aligned immediately below the PGN textarea. The existing button
now uses the PGN region body at sequence 19 (textarea sequence 18), a new row,
a full-width grid column and the Universal Theme `u-textRight` utility class.
Its AJAX binding and edit authorisation are unchanged.

The authorised receipt-aware DEV import completed at 12:31 on 23-Nov-2026,
using a fresh live backup under `/tmp/orac-chess-16-layout/`. Preflight and
post-import SQLcl confirmed FREEPDB1 / ORAC / application 10030 /
ORAC_CHESS_ADMIN / ORAC_APX_PUB and receipt marker MATCH. The installed export
matches the staged button layout; APEX serialises default BODY position by
omitting that property, and metadata reports “Among region items”, sequence 19.
Exactly the button and host receipt changed; 1,320 other component definitions
and all 194 static asset hashes were preserved. The restored runner PID 271347
and TCP bridge at 127.0.0.1:8765 were verified healthy. Both generator checks
passed. This mechanical placement change did not add tests.

Rendered visual acceptance remains pending: the connected Chrome Chess tab
was at the login page. Metadata verification does not establish visual alignment.

### ORAC-CHESS-17 — Variation editing and video association checks

Pages 11, 21, 211 and 221 use a native interactive report row link to the
existing Variation editor on page 31. The link requires **Administration
Rights** and passes the selected variation ID in EDIT mode. The close action
refreshes the source Variations report when page 31 returns a variation ID
through its native close process. The generated recovery export retains the
same content as before this change.

The packaged and 27 November archived exports use distinct association views
for the three Video page regions. Repository tests verify that each region
routes through its corresponding mapping. The seed contains seven shared-video
overlaps across subject types.

Viewer, ECO and recovery generation checks passed. The seven-file Python
selection passed 82 tests. Four Query Chess callback tests and three Variation
popup LOV tests also failed against the pre-change working-tree exports. All
46 browser module tests passed.

Development verification remains pending. The available SQLcl connection could
read the APEX 24.2 export API signatures but lacked access to the private report
metadata and association views. The browser reached the sign-in page.

- Run `db/acceptance/verify_subject_videos.sql` using the approved development
  principal. Its rollback-only fixture links and unlinks one shared video for
  an opening, gambit and variation and compares the exact associations after
  each operation and after duplicate and stale requests.
- In the authorised development application, compare the Video page regions,
  numeric counts and **Linked videos** with the subject/video pair identities
  after each link or unlink. Record any installed-export drift and compare
  requests and region refreshes with those identities.
- After an approved development import, exercise **Edit** on all four
  parent reports, including a gambit-owned variation shown under an opening.
  Check the selected row, native modal URL, validation, save, reopen and cancel.
  Verify that the parent page or nested drawer stays open with only its
  Variations report refreshed and check that the reader and recovery surfaces
  omit the action.

The authorised scoped import on 28 November used a fresh rollback export and the
receipt-aware installer. The installer initially set the application name to its
alias. A corrective import restored **Orac Chess Explorer**. A fresh export
verified application 10030 in workspace ORAC with parsing schema ORAC_APX_PUB.
Only pages 11, 21, 211 and 221 differed from the rollback export. All four
contained the new authorised native row link and report refresh action.

The rollback-only fixture connected as SYSTEM in FREEPDB1, then waited on an
Oracle transaction row lock held by another session. The SQLcl process was
cancelled before the fixture reported a result. Authenticated browser acceptance
remains pending.

The 28 November retry of the DEV rollback-only fixture completed with
`CHESS_SUBJECT_VIDEO_ACCEPTANCE_PASSED`. It checked exact Opening, Gambit and
Variation associations after each mutation. In the authenticated browser,
**Edit** on the French Defense Opening and Alapin Gambit Variations reports
opened the selected Alapin Gambit main line in the full Variation editor.
Cancel closed the Gambit editor and returned to the originating report.
Nested drawer paths, Save and browser-level video mutation remain to be checked.

Authenticated follow-up confirmed that saving an edit to a disposable
Variation refreshes the originating Opening Variations report, and that
Cancel discards a subsequent unsaved name change. The main Variations form
could create the fixture when the owner was selected explicitly. Both Create
variation paths tried from the Opening report returned ORA-20022 (choose
exactly one owner opening or gambit).

A disposable Video linked successfully to the disposable Opening and the
Gambits tab initially showed zero links. The Variation picker did not commit
its selection, and the Opening unlink was still visible afterward. The
three-type browser sequence could not be completed. Independently the
rollback-only API sequence passed. The temporary Opening, Variation and
Video are labelled ORAC-CHESS-17 temporary acceptance in DEV.

After linking the temporary Opening, the browser still showed the previous
video row version in the Variation tab's signed Link Existing URL. All Video
association controls are signed against the same origin version, so updating
the row-version item and refreshing a single region left sibling controls
signed against the old version. The shared browser module now refreshes the
association regions whenever the origin version advances. Same-version
returns only refresh the originating region. Focused tests confirm that
refresh requests use the new version and mutations target a single association.

### ORAC-CHESS-33 gambit offering side review

The baseline contained 613 gambits, with 105 White, 60 Black and 448 Unknown.
The first review assigned 225 White and 169 Black, leaving 330 White, 229
Black and 54 Unknown in the first candidate. The baseline DEV capture contained no
additional live-only gambits and no editor side assignments within the
448-entry review set.

The offline check verified the pinned Lichess file hashes, replayed all 448
principal lines and 129 associated branches, and checked the stored branch
attachment positions. The selected principal for each gambit matched the
captured DEV principal by name and PGN. For Lisitsyn, the current root uses
the immediate 2.e4 offer and the former root holds the deferred 3.e4 offer.
Both are White offers against the f5 pawn. A second pass checked immediate
capture and recovery claims against legal moves. The Diepstraten
Countergambit remains unresolved because the line stops at 3.c4, and
3...fxe4 allows White to regain a pawn with 4.Nxe5. The named line has
no corroborated distinct offer.

The register and snapshot have the same 613 distinct gambit keys. A comparison
against the baseline verified the 165 earlier register decisions, all catalogue
identities and relationships, and all fields other than the reviewed side
and its associated hashes. The hex-decoded managed SQL payload equals the
catalogue in the portable snapshot. Regeneration was byte-reproducible.
The plugin controller still reaches the current catalogue through
`15_eco_seed_batches.xml`, after `18_catalogue_sync.xml`.

The focused seed and viewer Python suites reported 57 passes and five failures
on both the candidate and its unchanged baseline. The failing assertions
cover a video creator reference, the recovery export's viewer asset bytes,
two existing APEX region selector serialisations, and a missing recovery export
generation marker. The three browser module suites and rendered viewer smoke
test passed, including the fixture's gambit orientation check.

The secondary pass researched all 54 remaining gambits, including alternate
names and historical matches. Five entries had enough evidence for an
assignment. Relative to the first candidate, the current portable snapshot
adds four White and one Black, for totals of 334 White, 230 Black and 49
Unknown. The register includes the accepted lines for the five assignments
and the open evidence question for every remaining Unknown.

- White's `7.Qe2` in the Bronstein Gambit offers the d4 pawn to
  `7...Qxd4`. [Bronstein's annotations to Bronstein–Mikėnas, 200 Open Games](https://share.chessbase.com/SharedGames/share/?p=vBM4Ue2KavFiQr44CAXIeWMpV5hsY5VshL3dIhYrrHET0e3zO6s1sYQuRvpCYJcr)
- White's `3.Nxe5` in the Damiano Gambit offers the knight to `3...fxe5`.
  The stored line declines with `3...Qe7`. [Rank & File, 2021, p. 8](https://www.scchess.com/rank_and_file_issues/R%26F-2021-spring-summer.pdf#page=8)
- White's `11.Ng5` in the Karpov Gambit offers the knight to `11...Qxg5`.
  [Tal's annotations to the tenth 1978 match game, p. 1](https://dgriffinchess.wordpress.com/wp-content/uploads/2018/12/karpov-korchnoi-10th-match-game-world-championship-baguio-city-1978.pdf#page=1)
- White's `5.Nd5` in the Meitner–Mieses Gambit offers the f2 pawn to
  `5...Qxf2+`. [ChessBase's Mieses–Chigorin score](https://de.chessbase.com/post/155-jahre-jaques-mieses) [Chess Notes' reproduction of the 1907 Mieses game](https://www.chesshistory.com/winter/winter116.html)
- Black's `7...f3` in the Silberschmidt Gambit offers the advanced pawn to
  `8.gxf3`. [Le Lionnais's Kittson–Tatnall annotations, ICCF AMICI, pp. 6–7](https://amici.iccf.com/pdf/ICCF%20AMICI%20%20-%20%20Issue%2008.pdf#page=6) [Staunton's Variation I](https://www.chessage.com/books/chess-players-text-book/kings-gambit)

Isolated Oracle fresh installation, populated upgrade, rollback rehearsal and
authenticated DEV application checks remain pending for this candidate. The
revised ticket accepts the 49 Unknown sides. The database check permits W, B
and null. Fresh and upgrade checks and authenticated APEX report, export and
viewer checks remain acceptance gates for this candidate.

## Chess.com status polling incident

On 3 December 2026 the tablet stopped updating during the first Chess.com
synchronisation. The last visible state was Running, archive December 2025,
with three archives processed and 127 games imported. The browser displayed
“Status could not be loaded. Reload to check the latest result.”

Oracle Scheduler and the persisted run record agree that the job started at
20:35:30 UTC and succeeded at 20:36:24 UTC. It processed 15 archives and imported
all 163 retrieved games, with zero duplicates, exclusions or failures. The
Games table contained 163 account-owned provider rows with 163 distinct provider
keys. The tablet still displayed the earlier snapshot at 20:40. A fresh check confirmed
there were no active runs.

The APEX workspace activity log shows page 131 status callbacks from 20:35:31
through 20:36:15 UTC. Logged calls took approximately 13–38 ms, with no recorded
application error. No incident error appeared in the inspected ORDS container
output, and neither an ORDS access log nor a browser request trace was available
for the failing request. The evidence therefore does not distinguish an
unlogged server/ORDS response problem from a transport, session or client
JSON-parsing failure. The recorded callback timings give no evidence of a
sustained database lock. Browser inspection in a later session yielded no
retained incident console entries.

Page 131 had a reproducible recovery defect. Its AJAX failure callback showed
the error and scheduled no further status check. An isolated failed request
could therefore leave a stale Running display indefinitely even after the
independent Scheduler job completed. The normal polling path scheduled its next
request only after a successful active response. The browser status callback
reads the run through the authenticated, owner-scoped API. Submission and job
dispatch are separate operations.

### Corrective change verification

On DEV the managed migration added the nullable archive total and position
columns. The API, worker, dispatch and transport package bodies were valid
after deployment. Application 10030 imported successfully. The incident run
still showed 15 processed archives and 163 imports. Its new progress fields
remain null because the older worker did not record them.

The focused sync and schema suites passed 21 tests. The browser harness runs the
exported page script with timed and rejected callbacks to check serial polling,
bounded backoff, recovery, retained KPIs, in-page reconnect, terminal shutdown,
button gating, cached navigation and archive progress. The managed migration
does not change the validated active-owner and submission-key constraints.
The deterministic Oracle fixture also contains assertions for distinct archive
totals and cached months that do not increment the processed counter. The
extended fixture and browser fault injection against deployed APEX have yet to
be run.

Signed-in DEV browser acceptance confirmed the deployed status endpoint renders
the persisted Succeeded outcome with 15 archives processed and 163 games
retrieved and imported. The reconnect scenarios passed in the exported-script
harness. Browser automation did not provide request fault injection for the
signed-in session.
