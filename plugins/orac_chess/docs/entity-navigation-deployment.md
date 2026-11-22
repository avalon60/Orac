# ORAC-CHESS-5 concrete deployment scope

The user explicitly approved the DEV import, and the receipt-aware scoped import
completed on 21-Nov-2026. The fresh backup, assembled scoped export, final installed
export and logs are under `/tmp/orac-chess-5-deploy/`. See the
[verification record](verification.md#orac-chess-5--dev-import-21-nov-2026) for actual
checks and the authenticated acceptance still outstanding. The procedure below
records the approved scope and must be repeated against a fresh backup for any
future deployment.

Target: FREEPDB1 / workspace ORAC / application 10030 / alias ORAC_CHESS_ADMIN /
parsing schema ORAC_APX_PUB. Source: plugins/orac_chess/apex/orac_chess_explorer.sql.

Use the existing receipt-aware `DockerPluginApexAppInstaller` route defined in
[`plugin_apex_installation.py`](../../../src/model/plugin_apex_installation.py),
with the host maintenance and confirmation procedure in
[Plugin Management](../../../docs/plugins.md). Preserve the installation contract
described in [Administration](administration.md); do not substitute a raw SQL
import or a whole-plugin schema installation.

After privileged deployment approval:

1. Follow the documented maintenance pause/restore procedure. Save a fresh live
   export to /tmp/orac-chess-5-deploy/before/f10030.sql. Validate application,
   workspace and default ID-offset metadata against repository source. Refuse
   an unexplained mismatch; map existing component identities deliberately.
2. Build scoped.sql from that live export, replacing only complete page blocks
   10,11,20,21,30,31,41,50,51,60,61,70,71,81 with prepared source page blocks.
   Page22 remains compatible; no new descriptor navigation targets it. Retain its
   existing viewer graph and references unless its viewer is explicitly updated.
   This import retained page22 byte-for-byte and preserved all old assets.
3. Add six authorization schemes named Edit entity 11/21/31/51/61/71, IDs
   98450000000000011/21/31/51/61/71, retaining Administration Rights unchanged.
4. Add every file from generate_viewer_apex.assets() with its exact bytes and
   content-addressed filename. Allocate unused component IDs in the live staging
   export if source IDs collide with retained legacy asset definitions. Preserve
   existing live assets required by unchanged pages. All new page references
   must resolve to the prepared graph; all existing retained references must
   still resolve. Check same-type component identity uniqueness and page-item
   references on the assembled export. The live staging export allocated fresh
   IDs to the new graph, preserving old assets and all unchanged consumers.
5. Compare the assembled scope against the fresh backup, including unchanged
   pages, security, credentials and application settings. Use the host installer
   with a staging manifest whose export points to scoped.sql, default app ID
   10030 and parsing schema ORAC_APX_PUB. This preserves the installation receipt;
   do not execute the SQL directly or rerun plugin schema/Liquibase installation.
6. Save import log, fresh post-import export, receipt evidence and runner health.
   Check ORA/PLS/SP2 errors, source/static file equality and metadata contracts.
   Restore the runner in a finally path. Keep before/scoped/after artifacts.

Required authenticated acceptance before claiming completion:

- Six collection descriptors and all related descriptors select the correct PK
  in VIEW. Game uses players or Game <id> fallback. LOV-backed FK links must show
  their descriptor text, not numeric IDs; source contracts cannot prove this.
- VIEW shows Close, hides all mutators, and retains ECO expansion, PGN playback,
  line selection and video Watch. Test desktop1440/tablet768/mobile390.
- Filter/page report, open nested views, Close backwards. Test modal31 and41 to
  normal views, then Close reopening exact modal. Verify scroll/region/PGN state
  under the actual browser's history behavior. Unsaved modal input prompts before
  discarding; unsaved normal-page input uses APEX navigation protection.
- Open the same record in VIEW and EDIT in different tabs, in both orders. Forge
  SAVE/DELETE/LINK_*/UNLINK_* and SUBJECT_VIDEO LINK/UNLINK/DIALOG with missing,
  altered and stale context. Check safe denial and unchanged rows, versions and
  relationships. AJAX explicitly posts signed mode/nonce/context and subject PK.
- Explicit Edit/Create succeeds, stale row versions fail, PGN header fill works
  only in EDIT, and recovery export still denies withdrawn Game/Variation writes.

The import completed, but no authenticated browser or live mutation-denial evidence
is claimed yet. The import expired the browser session; sign-in is required to
continue those checks.

The subsequent approved Close correction used a narrower six-button-only patch
against a new live export. Its evidence is in `/tmp/orac-chess-5-close-fix/` and
its results are recorded in the [verification record](verification.md). Future
corrections should preserve that narrow scope where the defect permits it.
