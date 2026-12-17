# Orac Chess Explorer

The plugin owns the data and all maintenance APIs in `ORAC_CHESS`. Its APEX
application uses workspace `ORAC`, parsing schema `ORAC_APX_PUB`, Universal Theme,
and the stable alias `ORAC_CHESS_ADMIN`. The manifest explicitly assigns app ID
`10030`; the host records its installation receipt. Former app `100` was removed
on 08-Nov-2026. Never import into an unrelated application ID.

After changing publishers, ECO codes, openings, gambits, variations or videos in
APEX, follow [Refresh installation seeds](bootstrap-seeds.md) to save the current
data and its relationships into the packaged seed files. The guide documents
`refresh_seeds.py`, saved-connection usage, per-file progress output and `--check`
verification without writing. This includes newly added videos and their gambit
links, such as videos added to Alien Gambit.

The Home page bundles the supplied illustration as `#APP_FILES#orac-chess-explorer.jpg`.
It appears beneath Welcome, centred at up to 1280 pixels wide and scales to
narrower screens while preserving its proportions. The original image is
maintained in `apex/static/orac-chess-explorer.jpg`; the application and read-only
recovery exports embed the same bytes.

## Export and restore Games

From the repository root, use an approved saved SQLcl connection with read
access to the Chess Games and opening views. For the verified DEV connection:

```bash
python plugins/orac_chess/tools/export_games.py \
  --sqlcl-connection orac_apx_pub --expected-user ORAC_APX_PUB \
  --expected-container FREEPDB1 --expected-database FREEPDB1 \
  --output ~/Downloads/ins_games.sql
```

The exporter reads one consistent snapshot. It creates a private file with
permissions `0600` and requires a new output path. Keep this file outside the
repository because it contains the complete Games records.

After installing the Chess plugin and catalogue in the intended destination,
keep Chess writes offline and run `@ins_games.sql` from a fresh SQLcl session
connected as `ORAC_CHESS`. The script resolves openings by exact name. It retains
identical Games, inserts missing IDs, and rolls back the Games transaction if a
row conflicts or a required opening cannot be resolved. It commits the Games
transaction before advancing the identity generator in a separate DDL statement.
If that statement fails, resolve the cause and rerun the file before reopening
Chess to writes.

## Pages

| Pages | Collection | Details |
| --- | --- | --- |
| 1 | Home | Welcome guidance and responsive Chess Explorer illustration |
| 10 / 11 | Openings and systems | Classification, parent, aliases, ECO and gambit links |
| 20 / 21 | Gambits | Name, description and multiple linked openings |
| 30 / 31 | Variations | Owner, parent, complete linear PGN and root FEN |
| 40 / 41 | Videos | Metadata, HTTP(S) URL and subject links |
| 50 / 51 | Concepts | Code, category and subject links |
| 60 / 61 | Games | Complete PGN and separate searchable metadata |
| 70 / 71 | Commentary | Exactly one opening, gambit or variation |
| 80 / 81 | Images | Metadata, explicit upload replacement and subject links |
| 90 | Image delivery | Authenticated, authorized content only |
| 110 / 111 | Content Sources | Creator / publisher, author and notes |
| 130 | Preferences | Personal Chess.com username and game types |
| 131 | Chess.com | Validate the account, start a sync and review progress |
| 9999 | Login | Existing Oracle APEX Accounts |

### Import games from Chess.com

Open **Preferences**, enter your Chess.com username and save. Rapid, blitz,
bullet and daily are enabled initially. Open **Chess.com**, choose **Validate
username**, then select **Sync now** once the account is validated and at least
one game type is selected. The first sync reads the available history. Later
requests retry incomplete archives, cover newly selected types and check recent
months for changes.

You can leave the page while the request runs. Reopen **Chess.com** to see
progress, the last fully successful sync and any archive months you can retry.
Open **Games** to see the games already committed. Imported games are visible to
your Orac account. Changing or clearing the Chess.com username retains those
imports and clears validation. Use **Games** to enter a bot game from its PGN.


Each Chess.com archive covers one month. **Archives processed** counts monthly
archives handled in this run and excludes months skipped using cached
coverage. The current archive position shows how far the worker has moved
through the full archive list after Chess.com returns it.

If the dashboard temporarily loses contact, it shows **Reconnecting...** and
keeps the last confirmed statistics visible. Choose **Reconnect** if automatic
attempts stop. Reconnecting checks progress for the existing run.

### Configure and recover Chess.com sync

Use the managed Chess plugin install and receipt-aware import for application
10030 in workspace ORAC. In Shared Components, set `CHESS_SYNC_OPERATOR_CONTACT`
to the operator email that Chess.com can use to reach you. Leave
`CHESS_SYNC_WALLET` blank to use the database host certificate store, or enter the
approved auto-login wallet directory as `file:/path/to/wallet`. Review both values
after replacing the APEX application. Requests go to `api.chess.com` on TCP 443.
The managed installer provisions host access and `CREATE JOB` for the receipted
`ORAC_CHESS` schema. `ORAC_APX_PUB` calls the `CHESS_SYNC_API` facade under
**Administration Rights**.

If the page reports that Scheduler confirmation is pending, an authorised
`ORAC_CHESS` operator can inspect the run, its dispatch ledger and its exact
job name in the owner’s Scheduler views. Once the operator identifies the
run, call `CHESS_SYNC_DISPATCH_API.RECONCILE_RUN` with its RAW run ID and
`p_operator_fence => true`, then commit. Reconciliation fences a matching job
and uses Scheduler evidence and durable progress to decide whether a new
request can be accepted. A job still running may need another reconciliation
after it finishes.

The [deterministic DEV fixture](../db/acceptance/chesscom/verify_sync.sql)
exercises the real Scheduler and substitutes the private transport during an
approved maintenance window. Restore the production transport with
`restore_transport.sql` if the fixture is interrupted. Run authenticated APEX
checks with two users and a bounded Chess.com request after fixture acceptance.

### Browse details and explicitly edit

Opening, Gambit, Variation and Concept names, Game descriptors and Commentary
titles open the existing detail page in read-only mode. Related-record links use
the saved record identifier. Game descriptors use the existing player metadata;
no separate title field is required. Plain text without a related record stays
plain text.

Use **Close** to return through the browsing context. The packaged detail-page
source also supplies a VIEW-only Close action above the record, outside the
region tabs, while retaining the existing footer action. This top action is
prepared in the repository and has not been imported into DEV. Variation details retain
their native dialog. Read-only details keep PGN playback, video watching and
expandable ECO information available, while modification actions are unavailable.
Use the collection's explicitly labelled **Edit** or **Create** action for
maintenance. Existing application authorisation and version checks still apply.
Server-side checks also protect form submissions and mutating AJAX callbacks;
hiding buttons alone does not enforce this distinction.

The ORAC-CHESS-5 source changes require import and authenticated desktop/mobile
verification before this behaviour can be confirmed in the installed application.
See [verification](verification.md).

Opening and Gambit details keep the selected saved name above **View**. The selector opens on the subject **Synopsis**, followed by
**PGN Viewer** and **Variations**. Opening also offers **Aliases** and **Gambits**; Gambit offers
**Linked openings**. **ECO Codes** is the final view on both pages and appears
only when selected. The selector does not remember the previous selection.
Aliases and Gambits appear only when their View tab is selected.
The read-only Variations report lists names, line kinds, parents and branch ply
with native pagination. Opening includes direct variations and variations of
its linked gambits; Gambit includes only its own variations. Save a new subject
first; then use **Create variation** to add its principal or child lines. A new
subject does not acquire unrelated variations automatically.

On the Variations collection page, use the native region display selector to
choose **Report** or **Variations Hierarchy**. Report is ordered first and the
selector does not remember the previous selection, so the interactive report is
the intended default when opening the page. Hierarchy links open the existing
Variation detail dialog.

Collection pages use interactive reports. In the Videos report, clicking a video
title opens its video URL in a new tab. Associations are edited inside detail
pages, rather than exposed as top-level collections. Cancel navigates away without
submitting. Save and delete carry observed `row_version` values; stale versions are rejected.
Opening, Gambit and Concept version items permit exact versions returned by video actions
to be applied in the browser; protected subject identities and API version checks
remain authoritative. Deletes are restrictive, except controlled image deletion which
removes image associations in its own savepoint. Unlinking never deletes shared
material.

Video Platform offers YouTube, TikTok, Instagram, Twitch, Vimeo and Facebook,
with YouTube selected by default. External Video ID is hidden and derived from
the URL: recognised YouTube references use their video ID; other platforms use
the complete URL, up to 2,048 characters. URL or platform changes recompute the
identity; unrelated edits preserve the stored identity. The hidden derived item
permits client changes (`Value Protected = No`) because the URL dynamic action
updates it. The record identity remains protected, and the API derives and
validates the external identity independently of the submitted hidden value. Existing platform values remain visible when editing older records.
The Videos report opens Video URL links in a new browser tab.

Opening and Gambit detail pages have a **Related videos** region. Concept details
use the same workflow in the **Videos** tab. The native View selector starts
with **Concept Synopsis**, followed by **Videos**, **Openings**, **Gambits** and
**Variations**. Save, Delete and Cancel remain available outside the selector; selection is not remembered and
there is no Show All option. Save a new concept before associating videos. Each linked
video shows its title, creator and formatted duration, with **Watch** opening its
HTTP(S) URL in a safe new tab. **Edit video** opens the shared Video modal.
**Unlink** asks for confirmation and removes only that subject's association;
the shared video and its other associations remain. Choose **Link Existing** in the
report header, search the native drawer for an available video, then confirm **Link**. Already linked videos are excluded; searching or
selecting alone does not add an association. Save a new subject before adding
videos. Wait for a video action to finish before saving the subject. The page
blocks submission while the action is pending so Save uses its returned version.

**Start at** appears in the link drawer and in linked video creation when the
provider and URL support a start time. Enter `MM:SS` or `HH:MM:SS`. If the
video has a duration, the entered start must be earlier than it.

For an existing link, choose **Edit video** from its subject to open **Video
details** for that association. If you open the video from the Videos
catalogue, use **Association** to choose a linked Opening, Gambit, Variation
or Concept. The **Start at** field is directly below **Video URL** when the
selected association supports it. Enter `0:00:00` to save an explicit start
at the beginning, or leave the displayed default untouched to preserve the
original playback URL. Enter a blank value and choose **Save** to clear a
saved start. **Cancel** discards unsaved changes.

The title in **Related videos** opens the video at the subject's saved start.
On the Video form, **Watch** opens playback for the selected relationship.
The Videos catalogue opens the stored URL. If a proposed URL or platform cannot support a saved start, use **Clear start
time** to clear the selected association’s start before saving. The server also requires
you to clear starts on any other linked associations before saving the
ineligible URL or platform.

The Openings, Gambits, Variations, Games, Concepts, Commentary, Images and Content Sources reports
provide matching Create buttons beside the report search bar and below the
report. Both buttons open the same maintenance page.

On the Videos report, **Create video** is available at the top right above the
report and below the report. Both buttons open the same cleared Video drawer.

**Create New** in a related report opens the shared Video form in a cleared drawer. Saving from a subject creates the
video and its association atomically; a stale or invalid subject leaves no new
video behind. Creating from the main Videos page creates an unassociated video.
Cancel closes the modal without submitting or validating. Invalid input keeps
the modal and its origin context available for correction. Saving closes it and
refreshes the originating video region while preserving unsaved subject fields.
Metadata-only video edits do not advance the subject's observed version. Link
mutations return exact versions and the parent adopts them only for the same
subject, observed version and client correlation token; another tab or stale
response cannot silently replace that token. Refreshing the video list never
fetches a newer subject version. A stale action requires reloading the subject.

The Video association reports display subject names. A reciprocal link closes
the Video modal before the parent navigates to the selected Opening, Gambit or Concept,
or opens the selected Variation. Existing Video association controls remain
available. Mutations affecting the originating Opening/Gambit/Concept also check its
observed version.

Use **Content Sources** to maintain the creator or publisher name, author and
optional notes. Videos share these sources. The Video **Creator** popup shows
creator / publisher and author in separate columns and searches both; selecting a
row stores its exact creator name. Creator also accepts manual entry, including a
YouTube channel name that has no Content Source record. Entering a creator does
not create a Content Source. A source used by a video cannot be renamed or
deleted; its author and notes remain editable. An unused source can be renamed.
Cancel leaves the saved source unchanged.

Video URL is the first visible field. The hidden External Video ID is derived
from recognised YouTube URLs; other platforms use their complete URL as the
identity. Supported YouTube shapes are `youtube.com/watch?v=ID`, `/shorts/ID`,
`/embed/ID`, `/live/ID` (also `www` and `m`), and `youtu.be/ID` (also `www`).
HTTP and HTTPS work, including timestamps and other query parameters. IDs have
exactly 11 letters, digits, underscores or hyphens; duplicate or encoded video-ID
parameters, deceptive hosts, user information and malformed paths are rejected.
The shared server-side parser is authoritative for saving and metadata lookup.

For a **new video**, changing URL or Platform to a YouTube URL requests its
Title, Creator (the channel name), Duration and Published On from the official
YouTube Data API. Opening a record makes no request. For an existing YouTube
video with any blank Title, Creator, Duration or Published On, **Retrieve Details**
is shown once Video URL is entered; whitespace-only fields and URLs count as
blank. For YouTube videos with a URL and all four fields filled, **Refresh from YouTube** is shown instead. Both actions ask for
confirmation and may replace all four values, including those already filled.
They also allow retrying a new video's lookup. All four fields
remain editable; the lookup never saves. Description and associations are not
filled. Review the details and choose Save as usual. Metadata fills emit the
normal APEX item Change event so floating labels and date controls can update
immediately; those programmatic events are excluded from manual-edit tracking.

Changes made while a lookup is running are kept, even if a field is edited and
then returned to its starting value. Changing URL, Platform or record immediately
invalidates the old response. Non-YouTube videos continue to use manual entry.
Failures preserve all current values and show a plain-English status. Private,
deleted or unavailable videos may return no details. Live or upcoming videos
may have no positive runtime; their current Duration is retained and the status
explains this. Publication uses YouTube's UTC calendar date. Channel names and
titles are bounded by the existing columns; an oversized response fails safely
instead of silently truncating a title.

### Configure YouTube metadata lookup

This is an optional server-side integration with Google. It sends only the
validated video ID and the project API key to the fixed endpoint
`https://www.googleapis.com/youtube/v3/videos`, using `part=snippet,contentDetails`.
Only the four fields above are offered to the form. No video bytes, transcript,
user form values or browser credentials are sent to Google. Manual entry works
when it is not configured.

#### Obtain a Google API key

1. Sign in to the [Google Cloud Console](https://console.cloud.google.com/) and
   create or select the project that will own the key and its API quota.
2. Open **APIs & Services → Library**, search for **YouTube Data API v3**, open
   it and select **Enable**.
3. Open **APIs & Services → Credentials → Create credentials → API key**.
   Keep the generated key private. You do not need YouTube Premium.
4. Edit the key. Under **API restrictions**, select **Restrict key**, select
   **YouTube Data API v3**, and save.
5. For **Application restrictions**, use **IP addresses** when the database has
   stable public outbound addresses. Enter the public database/NAT egress IP
   addresses that Google sees, rather than a LAN address or the browser's IP.
   Website/referrer restrictions are unsuitable for this server-side request.
   For an initial test or dynamic egress, **None** can be used temporarily while
   retaining the YouTube API restriction; tighten the application restriction
   once stable egress is available.

Each `videos.list` call costs one quota unit; retries and explicit refreshes
consume more. Manage quota in the Google Cloud project.

#### Enter the key in the existing APEX credential

Sign in to **APEX Builder**, workspace **ORAC**, rather than the instance
administration workspace **INTERNAL**. Open **App Builder → Workspace Utilities
→ Web Credentials**. Alternatively, open Chess application's **Shared Components**
and use **Workspace Objects → Credentials** on the right.

Select the credential by Static ID **YOUTUBE_API_KEY**. Its display name may be
**YouTube API Key** or the supplied template name **YouTube Data API**. Check:

| Setting | Value |
| --- | --- |
| Static ID | `YOUTUBE_API_KEY` |
| Authentication Type | URL Query String |
| Parameter name | `key` |
| Secret / parameter value | Your Google API key, entered privately |
| Valid for URLs | `https://www.googleapis.com/youtube/v3/videos` |

Save the existing credential. There is no need to recreate it or put the key in
SQL, source control, application exports or browser code. Workspace credentials
are shared within their workspace, so restrict workspace administration.

The application source supplies a secret-free credential definition when it is
missing. Its explicit existence guard checks workspace **ORAC** and that static
ID; when present, no credential API is called and all existing properties are
left untouched. An administrator must correct an existing credential's type,
parameter name or allowed URL if incorrect. Do not delete it during an upgrade.
The guard is in source; its deployment and repeat-import limitations are recorded
under **DEV verification** below. Until a working key is entered, manual video
entry remains available.

#### Permit outbound HTTPS — manual DBA step

The database/APEX environment needs DNS and HTTPS access to
`www.googleapis.com:443` and the appropriate TLS trust/wallet configuration.
The plugin installer does not configure this network access. The following
rerunnable command is the narrowly scoped command used for this DEV environment.
It uses the saved administrative connection **orac-db**, verifies **SYSTEM** in
**FREEPDB1**, checks for the installed **APEX_240200** engine user, and adds the
exact host/port grant only when absent.

An authorised DBA should first inspect the installed APEX registry version and
owner, for example `select comp_id, version, schema from dba_registry where
comp_id='APEX';`, and confirm that the expected engine owner is `APEX_240200`.
For another deployment, establish the saved connection, container and actual
APEX owner before adapting the command; do not assume this DEV mapping applies.

```bash
sql -name orac-db <<'SQL'
whenever sqlerror exit failure rollback
set serveroutput on
declare
  l_count number;
begin
  if user <> 'SYSTEM' or sys_context('USERENV','CON_NAME') <> 'FREEPDB1'
  then
    raise_application_error(-20000,'Wrong deployment target');
  end if;
  select count(*) into l_count from dba_users where username='APEX_240200';
  if l_count <> 1
  then
    raise_application_error(-20000,'Unexpected APEX engine');
  end if;
  select count(*) into l_count from dba_host_aces
  where host='www.googleapis.com' and lower_port=443 and upper_port=443
    and principal='APEX_240200' and privilege='CONNECT' and grant_type='GRANT';
  if l_count=0
  then
    dbms_network_acl_admin.append_host_ace(
      host=>'www.googleapis.com',lower_port=>443,upper_port=>443,
      ace=>xs$ace_type(privilege_list=>xs$name_list('connect'),
        principal_name=>'APEX_240200',principal_type=>xs_acl.ptype_db));
  end if;
  commit;
  dbms_output.put_line('APEX HTTPS access to www.googleapis.com:443 configured.');
end;
/
exit
SQL
```

This privileged grant permits the APEX engine, and therefore applications using
that engine in this instance, to connect to that host on port 443. A network ACL
cannot restrict a URL path; the Web Credential's **Valid for URLs** restriction
further limits where its key can be sent. The command grants no wildcard host or
other ports. DNS and certificate trust configuration remain environment-specific;
do not disable TLS certificate validation to work around a trust error. The
metadata request uses a 15-second transfer timeout.

#### Verify, troubleshoot and rotate

After approved database deployment and APEX import, sign in to application
**10030**, page **41**, as **ORAC_ADMIN**. For a new video, choose YouTube, paste a
public video URL and leave the URL field to trigger its Change event. Check
Title, Creator, Duration and Published On, and confirm that all four remain
editable. The lookup does not save: use Save only when you want to keep the
record. For an existing video, use **Refresh from YouTube**, confirm replacement,
and review the results before saving. Test a failed lookup too; existing values
must remain available for manual entry.

| Symptom / server evidence | What to check |
| --- | --- |
| `ORA-24247` | Outbound network ACL for the actual APEX engine owner, host and port. |
| `ORA-29024` | Server certificate trust and the environment's wallet configuration. |
| Google HTTP 403 | YouTube API enabled in the key's project, key/API restrictions, public egress IP restrictions and quota. |
| Timeout or connection failure | Database-side DNS, routing/firewall access to HTTPS and provider availability. |
| Generic lookup failure in the form | The credential's static ID, type, parameter name, saved secret and allowed URL; then safe server-side diagnostics. |

The form deliberately shows a generic safe message, preserving manual entry.
APEX masks Web Credential secrets in its logs, but query-string secrets can
appear in intermediate proxy logs. Do not log or share the complete outbound
request URL, the key or raw provider response; restrict access to diagnostics.

To rotate a key, create a replacement Google API key with equivalent
restrictions, update the secret in the **existing** Web Credential, test a lookup,
then revoke the old Google key. Retain the workspace credential and its static
ID. No new manifest fields or browser key storage are required.

References: [APEX 24.2 Web Credentials](https://docs.oracle.com/en/database/oracle/apex/24.2/htmdb/understanding-web-credentials.html),
[APEX 24.2 network ACL owner](https://docs.oracle.com/en/database/oracle/apex/24.2/htmrn/changed-behavior.html),
[YouTube videos.list](https://developers.google.com/youtube/data/reference/rest/v3/videos/list),
[video resource fields](https://developers.google.com/youtube/data/reference/rest/v3/videos),
and [API key security](https://docs.cloud.google.com/docs/authentication/api-keys-best-practices).


### DEV verification — 21-Nov-2026

The scoped metadata packages and page 41/template import completed in application
10030 through the host deployment route. The existing dependent catalogue
recompile script was included; verification found zero invalid Chess objects.
The metadata API execute grant is limited to `ORAC_APX_PUB`, and the installed
deterministic acceptance script passed. The first real lookup exposed
`ORA-24247`; after a narrow outbound network ACL for `APEX_240200` to
`www.googleapis.com:443`, the server request returned HTTP 200 and the installed
metadata API returned status `ok`.

The user reported that the configured key had disappeared after the native
credential template import and re-entered it. The source now adds the explicit
existence guard above; this follow-up guard has not yet been imported or tested
by repeating an import with a configured key or by importing into a workspace
without the credential. No fresh-install test was performed. The browser session
ended, so an authenticated rendered-page check was not completed; the user's
screenshot confirmed that URL appeared first.


### Creator corrections — 21-Nov-2026

The channel's current Content Source and seed video creator use **Chess Vibes**
(author **Nelson Lopez**, notes **NM**). The one-time
`db/schema/seed_data/chess_creator_chess_vibes_2026_11_21.sql` migration moves only
exact `ChessVibes` video creator references to that source, preserving video IDs,
metadata and associations while advancing the affected audit/version values.
The immediate foreign key remains enabled. A compatible existing target is
reused; conflicting author/notes stop the correction before any data changes.
Already-corrected or absent sources are a no-op.

The corrections run after the APIs/continuation installation and before the
current publisher and catalogue/video seeds. Current publisher seeds insert
missing sources only, preserving existing author, notes and audit/version values.
Frozen historical CSV and SQL remain paired on disk for reproducibility; their
seed includes are inactive. Descriptions, URLs and handles are unchanged.


The Chess Vibes migration was subsequently deployed through the managed route.
All 41 affected video creators changed and their row versions advanced once;
scalar values, description chunks, video IDs, association tuples and FK state
were verified unchanged. The target source retained Nelson Lopez / NM and its
creation history, with row version 2.

The separately requested **Gotham Chess → GothamChess** correction uses
`db/schema/seed_data/chess_creator_gothamchess_2026_11_21.sql`, leaving the applied
Chess Vibes changeset unchanged. Current portable seeds use GothamChess. Its
live migration copies the existing author, notes and creation history rather
than replacing them from seed defaults, and changes only exact old video creator
references. Both migrations are now deployed. GothamChess retained Levy Rozman /
IM and its original creation history, with source row version 2. Its two videos
changed creator and advanced one version each. Across both corrections, all 43
video IDs, other scalar values, description chunks and association tuples were
verified unchanged, and the immediate creator FK stayed enabled. The shared
rollback-isolated acceptance script passed on DEV and restored all fixture edits.
The revised full-controller ordering and insert-only seed policy have source
checks; a full fresh-install/upgrade run of that revised chain is still unverified.


The same exact-name correction is deployed for **ChessCenturion → Chess
Centurion**, using the separate immutable migration
`db/schema/seed_data/chess_creator_chess_centurion_2026_11_21.sql`. Current seeds
use Chess Centurion with Alex / ~2000; the live migration preserves the existing
source's author, notes and creation history. It reassigns only the exact old
creator, retains video IDs and associations, and stops on conflicting target
metadata. The previously applied corrections remain unchanged. The managed DEV
deployment on 21-Nov-2026 corrected the one linked video (ID 382), retaining its
metadata and all association pairs with the creator foreign key enabled and
validated. The expanded three-name database fixtures passed and rolled back all
test changes; 88 relevant source tests passed. Close and
reopen an existing video before retrieving details and saving, because the
correction advances its row version.

## API and grants

Public definer-rights packages are `chess_admin_api` (reference entities and
explicit associations), `chess_variation_api`, `chess_game_api` and
`chess_image_api`. Specifications under `db/schema/package_spec` are the exact
scalar contracts. `p_id` is null for insert; updates/deletes require the observed
version; saves return the new version. Every composite operation rolls its own
work back on failure. The caller commits or rolls back maintenance. The Chess.com facade persists
the accepted request and the worker commits archive progress.

`chess_admin_tapi` and `chess_validation_api` are private. Only SELECT on explicit
`chess_*_v` read views and EXECUTE on the explicit public packages and Chess.com facade are granted to
`ORAC_APX_PUB`. No base DML, private API, PUBLIC grants or public synonyms are
introduced. Image listing views contain byte length and metadata without BLOBs.

The singleton `chess_admin_control` serializes maintenance operations before
hierarchy checks, preventing concurrent write-skew cycles. Row locks and stale
version checks occur after that lock. Association edits increment the subject
and shared material aggregate versions. This intentionally favors correct,
low-volume administration over concurrent write throughput.

## PGN validation

The active deployment chain loads unchanged, pinned MIT-licensed chess.js 1.4.0,
the policy already exercised by the isolated Oracle proof, and a separate typed
production CLOB bridge. `chess_mle_lib`, `chess_mle_policy`, `chess_mle_bridge`,
`chess_mle_env`, and the three `chess_mle_*` call specifications are private.
The environment is PURE; no SQL, network, filesystem or external service is
used by the validator. The host provisions CREATE MLE only for the exact
`orac_chess` / `ORAC_CHESS` pair, in addition to its existing owner grants.
No consumer MLE or private API grant is introduced.

`tools/generate_mle_runtime.py --check` verifies source reproducibility and the
upstream pin. Generated module loading uses UTF-8 hex CLOB chunks so SQLcl
cannot rewrite JavaScript escapes. Each module, environment and call specification
has its own replaceable changeset before the public API controller. The final
compile pass rejects invalid objects and executes a legal-PGN semantic smoke.
The 161 baseline changesets and historical diagnostic history are preserved.

Validation consumes every token, checks canonical SAN against legal library
moves, replays every game RAV, and verifies FEN/SetUp and result consistency.
Variations accept one complete mainline with comments/NAG and reject RAV.
PGN is bounded at 4 Mi characters (also checked against JavaScript UTF-16 length),
and RAV depth at 64. Original PGN text and annotations remain unchanged.
Runtime exceptions fail closed with `-20020`; invalid PGN uses `-20021` and
invalid branch relationships use `-20025`. Public save operations use the existing
private TAPI savepoint, locks and optimistic version checks.

A root uses `MAIN`. An `ALTERNATIVE` child stores the complete line, with the
same root initial position and normalised prefix through `branch_ply` shared
half-moves. Both lines need a next half-move and those moves must differ;
identical lines and pure extensions remain invalid alternatives.

A `CONTINUATION` child instead extends its complete parent by at least one legal
move. Its `branch_ply` equals the parent's half-move count, and every parent UCI
move and intermediate position must match the child's prefix. Equal, shorter or
different-prefix lines are rejected. This additive line kind does not change
`MAIN` or `ALTERNATIVE` semantics or public writer signatures.

Both child kinds inherit the same owner and root initial position. Child FEN is
null; a nonstandard root FEN must appear in every PGN with matching SetUp `1`.
Existing-node updates use whole-tree validation to resolve the true root, reject
cycles/rootless ancestry and validate every descendant according to its own line
kind. New inserts still validate the complete PGN, immediate parent edge, owner,
cycle prevention and inherited root FEN under the aggregate lock. The newly
allocated primary key cannot already have descendants under the immediate
composite parent foreign keys, so inserting that leaf does not rescan unchanged
siblings. Updates retain full descendant validation. Parent changes
that invalidate any retained descendant roll back atomically. Ordinary variation
maintenance cannot change ownership. Runtime withdrawal fails both edge kinds
closed. The structural migration widens the check before retiring the old narrow
check; rollback retains additive support so valid continuation data is not
stranded. No production tree-depth limit is introduced. The original curated CSV
batch's two-edge packaging rule remains unchanged.

Variation owner and parent choices use native searchable popup LOVs with the
first server-fetched rowset, rather than rendering every catalogue record as a
select option. Parent choices are scoped to the selected opening or gambit,
exclude the edited variation, and show line kind. Owner changes refresh the
parent choices; existing variation ownership remains read-only. Backend cycle,
owner and complete-move validation remains authoritative. Recovery displays the
three fields as read-only values.

Pages 30/31 and 60/61 provide create, edit, save, cancel and conditional,
confirmation-protected delete. Variation edits use the existing modal, close it
after success and refresh the collection. Game edits remain a full page. Subject
type selects the visible owner selector; existing variation ownership is read-only
and enforced again by the server. The Game form opens on **PGN**, with the current text and a local **Update preview** board.
Its **View** selector groups **PGN**, **Game details** and **ECO Codes**; **Save**,
conditional **Delete** and **Cancel** remain visible for every selection. The preview
uses unsaved text and never saves a game. The game's **Fill empty fields from PGN** action
validates the complete PGN and fills only empty White, Black, Event, Site, Result
and ECO fields. The form stays open with **Save** and **Cancel** available. Review
the filled values, then choose **Save** to store the game or **Cancel** to leave
the form. All Chess application dates use DD-Mon-YYYY with English month names (for example
07-Nov-2026), including published dates, game dates and reports. On the Video form,
Published On also accepts spaces between the day, month and year: ` 07  Nov 2026 `
becomes `07-Nov-2026` when entry finishes or Save is submitted. Blank dates remain
optional; invalid dates still fail strict English DD-Mon-YYYY validation. The server
normalises the value before item validation as well as the browser actions. Video duration
accepts MM:SS or HH:MM:SS, such as 09:30 or 1:02:30, and is stored as whole
seconds. Blank duration remains optional; zero, malformed values and values above
9999999999 seconds are rejected on Save. Report durations use the same readable
format while sorting and filtering use numeric seconds. The internal page item
P41_DURATION_SECONDS retains its name but now carries the formatted text; the
Save process converts and validates it before calling the unchanged numeric API. Runtime browser verification remains outstanding.

The Java source candidate, source-DDL parser failure (ORA-29536), and cleanup
record remain under diagnostics and [verification](verification.md). They are not
included in production deployment.

### Recovery

`tools/generate_mle_recovery.py --check` verifies a data-preserving withdrawal
bundle. First use the host receipt/import path to import
`apex/recovery/orac_chess_admin_readonly.sql`, preserving installed application 10030.
Then an explicitly approved owner/admin may execute
`db/recovery/mle/withdraw.sql`: restore fail-closed writer and validation bodies,
fence Chess.com submissions and reconcile their jobs, verify compilation, then
remove the private MLE objects in dependency order.
It preserves tables, data, Liquibase history and existing privileges. Do not run
normal forward deployment until deliberately reapplying the integration; its canonical runtime objects and affected facade/writer bodies use runAlways
as well as runOnChange. This deliberately recreates withdrawn objects and restores
writers through the ordinary managed route without clearing history/checksums.
The approved DEV withdrawal and ordinary managed reapplication passed on
07-Nov-2026; see the [verification record](verification.md).

## Images and URLs

Image alt text is required. Uploads accept PNG/JPEG only, with server-side signature, chunk/segment structure
and size validation. PNG chunks require CRCs, legal IHDR, ordering and IEND;
JPEG requires supported frame, valid quantization/Huffman tables, matching scan
components, bounded segments/scans and a final EOI. Both are
limited to 16 megapixels. This is bounded structure validation, not pixel-level
PNG deflate/JPEG entropy decoding; that remains an explicit validation limit. Metadata-only saves pass a null replacement BLOB and retain
bytes and MIME. Replacements supply a new BLOB and MIME together. The default
persisted upload limit is 10 MiB. An authorized DBA can change it separately:

```sql
update orac_chess.chess_admin_control
set max_image_bytes = 10485760 where control_id = 1;
commit;
```

The positive integer check prevents disabling the limit. This operation is
administrative configuration and is not an APEX parsing-schema privilege.
Image delivery sends an allowlisted MIME, sanitized inline filename,
`X-Content-Type-Options: nosniff`, and private/no-store cache policy. Page 90
uses the same authentication and authorization as every maintenance page.
Video/source URLs accept HTTP(S) and reject controls and markup. The URL itself
is never fetched. The optional YouTube metadata lookup uses only the validated
video ID against the fixed official API endpoint described above. Video ingestion,
transcripts, MCP, AI and engines remain outside this application.

## Authentication and deployment

Every protected page applies both
`plugin_apex_app_auth_api.plugin_is_available('orac_chess', :APP_ID)` and
`has_required_role('ORAC_ADMIN')`, with NOCACHE authorization evaluation. The
application uses existing workspace accounts. Deployment supplies only the
secret-free YouTube Web Credential definition; it creates no authentication users
and does not supply an API key.
Host cross-app navigation is retained. Disabling the plugin denies the app and
image delivery.

Deploy only through the existing host lifecycle:

```text
bin/orac-plugin.sh install --bundled orac_chess
bin/orac-plugin.sh check orac_chess
```

The production controller has additive administration migrations after the
unchanged 161-changeset baseline. It installs structural additions, technical
comments/annotations, views, package specs/bodies, consumer grants and a final
dependency-order body compilation pass. Reference data `13` precedes baseline
APIs `10`, then final ECO contracts and their compile check `14` precede shared
compilation `11`, bootstrap seeds `12` and ECO seeds `15`. This order prevents an
unchanged ECO body being compiled against the temporary baseline specification.
Controller `15` is included once at the root. The compilation pass prevents
unchanged bodies remaining invalid after a specification upgrade. The failed Java chain is excluded. Do not reset
checksums, rewrite baseline scripts, or remove/recreate the schema for upgrades.
The manifest preserves the existing disabled default. The host owns live
registration enablement and receipt reconciliation.

The canonical application asset is `apex/orac_chess_explorer.sql`. After an
intentional Builder change, export the verified installed app through SQLcl,
replace this asset, and preserve the alias, parsing schema, required receipt
setting, plugin/role checks and host return navigation. Reset the exported
`ORAC_INSTALL_RECEIPT` value to `UNATTESTED`; the host reattests it during import.
Keep the standard display-name prologue because the host initially sets the name
to the alias. Reinstall twice to verify receipt
identity and repeatability. Keep optional Chess dependencies out of core install.

## Verification

Run the local authoritative validator corpus:

```text
.venv/bin/python -m pytest tests/test_orac_chess_validator.py
python3 plugins/orac_chess/tools/generate_java_sources.py --check
```

Database verification must also exercise the public APIs, invalid input,
optimistic versions, association rollback, hierarchy cycles, parent subtree
revalidation, image content and parsing-schema denials. Roll back disposable
fixtures. Run two-session concurrency checks and install/upgrade repeatability.
Authenticated browser smoke requires an existing authorized workspace account;
metadata checks alone do not prove runtime usability.

utPLSQL is a separate development prerequisite, never bundled by this plugin.
No LOGGER instrumentation is introduced, as requested. See the
[verification record](verification.md) for actual results and remaining limitations.

To generate data-preserving Oracle acceptance checks for these conversions, run
`python3 plugins/orac_chess/tools/generate_duration_date_acceptance.py --output /tmp/chess_duration_date_acceptance.sql`.
Run the generated script in a disposable SQLcl session against the approved DEV
database. It extracts the actual APEX conversion code, checks valid and rejected
durations, numeric round trips and English dates under a French session language.
It performs no application data writes and restores English session language.
This check complements the authenticated form and report browser checks.

## ECO assignments

Openings, gambits and variations each have their own direct ECO assignments.
Use **Edit ECO Codes** to search by code or any part of the complete description.
The dialog's Save stages a complete selection, including an empty selection; the
form's Save applies it. Dialog Cancel leaves the staged selection unchanged, and
form Cancel discards the staged changes. A normal form save preserves ECO codes
when the editor was not saved. The collection reports filter the direct codes
shown for each row. A game has its own optional ECO code, independent of its
linked opening; no classifier runs automatically.

The **Related ECO Codes (context only)** regions on the variation and gambit
forms are hidden with the APEX **Never** display condition. Their definitions
are retained for possible future use. A variation's related region contains codes assigned to ancestor variations
and its owning opening or gambit. A gambit's related codes come from explicitly
linked openings. Related entries identify their source and are context only; they
do not assign those codes to the current record. Expand a directly assigned code to read its full
reference description. The same description is used across all three collections.

The ECO extension is installed after the existing administration and seed
controllers. Opening and game assignments must already refer to the complete
catalogue, or its preflight halts for investigation. The new gambit and variation
mappings start empty. A populated mapping is not automatically dropped on
rollback; retain the data and repair the installation forward. Do not edit
historical changesets, reset checksums, or change the APEX identity or receipt as
part of recovery.

For future CSV seed batches, `gambits.csv` may add `eco_codes`, and either
`openings.csv` or `gambits.csv` may add `mainline_eco_codes` for the created
mainline variation. Values are pipe-separated, for example `C25|C29`.
Mainline codes require a mainline PGN. These optional assignments are applied
only when the corresponding gambit or variation is created; existing records and
their codes are preserved. ECO-aware batches are generated with the later runtime
and registered after the extension APIs. Existing released batches and their
generated SQL remain unchanged.

The additive DEV upgrade, repeat install and APEX source import were checked as
described in [the verification record](verification.md). Browser interaction,
accessibility and fresh or isolated populated installation remain unverified.

### Isolated acceptance procedure

In an isolated disposable database, install the plugin from an empty schema and
run `db/acceptance/verify_eco_reference.sql` and
`db/acceptance/verify_eco_assignments.sql`. Repeat from a populated pre-extension
installation with saved opening and game assignments and an edited catalogue
description. Capture the Liquibase history and checksums, catalogue descriptions,
assignments, app ID and import receipt before upgrading; compare them after the
upgrade and after repeating it. Confirm no existing values were rewritten, all
objects are valid, and APEX retains only the intended reads and public API grants.
A preflight mismatch must halt without advancing the ECO extension.

In an authenticated browser, test all three forms with an existing record and a
new record. Save a multi-code selection, reopen and filter it, and confirm choices
survive searching and pagination. Open and cancel the editor, clear its selection
and cancel the main form, then clear it again and save the main form. Check that
ordinary saves, missing or stale editor values and switching records do not clear
assignments. Exercise stale versions and invalid selections, and compare direct
filters with labelled related context. Check keyboard operation, narrow screens,
long Unicode descriptions and searches beyond the preview. For example, Vienna
has a C25–C29 family, while a specific line may use C29; individual gambits can
have C25, so do not infer a code from a name. These checks require an approved
isolated environment and have not been run as part of the source change.

`python3 plugins/orac_chess/tools/generate_eco_apex.py --check` verifies that the
marked editor and disclosure components match their shared templates. After a
source change, regenerate those fragments and then regenerate the read-only
recovery export with `tools/generate_mle_recovery.py`.

## Strategy

Opening page 11 and Gambit page 21 have a separate **Strategy** textarea after
Description. Save writes the full strategy; clearing the field explicitly clears
it. Description retains its existing concise reference purpose. Legacy API
callers retain their signatures and preserve strategy on update. New overloads
accept `p_strategy` immediately after `p_description`; explicit null clears.
All operations retain optimistic locking and the caller-owned transaction.

### Gambits linked to an opening

On an Opening, select **Gambits** to see each linked gambit's name and a
short description (up to 240 characters). Internal identifiers are hidden. The
leading **View** icon opens the complete Gambit detail page in read-only mode.
**Close** returns through the browsing context without saving or submitting.

In edit mode, **Link Existing** opens a searchable native drawer. Choose an
unlinked gambit and confirm **Link**. **Create New** opens the shared Gambit form
in a drawer and creates the gambit and association in one transaction. A failed
association leaves no orphan gambit. The broken-link icon is first in each row;
its accessible name and tooltip identify the gambit. Confirming it removes only
that association, preserving the shared gambit and its other links. The adjacent
pencil opens the shared form for editing.

### PGN move viewer and variation exploration

Opening, Gambit and the Gambit Details drawer include read-only board replay and
a principal/child variation selector. The Variation dialog previews the current
unsaved PGN using **Update preview**. See [PGN move viewer](pgn-viewer.md) for
controls, strict input support, child-line semantics and local asset maintenance.

Gambit maintenance groups **Gambit Synopsis**, **PGN Viewer**, **Variations**
and **Linked openings** using View, with **ECO Codes** last and visible only
when selected. Its saved name stays visible above View; related videos remain
visible. Opening, Gambit and Concept video reports share **Link Existing** and
**Create New** header actions. Rows begin with accessible broken-link, View and
Edit actions, followed by Watch where a safe external URL is available. The title,
creator, platform, duration and short description wrap beside the actions. In both
VIEW and EDIT, a video title opens its HTTP or HTTPS URL in a safe separate tab;
missing or unsupported URLs remain plain text. All dynamic labels and URLs are
escaped.
The Variation drawer opens on **Variation details**. Use its **View** selector
to switch to **Variation details** or **ECO Codes**. The selection
resets to details when the drawer opens.
Variation and Video forms use the same slide-out drawer style as Gambit Details.
Their Save, Cancel and close/refresh actions retain the existing workflows.

Related entity columns in the Openings, Variations, Concept associations, Games,
Commentary and Image associations interactive reports use native APEX report
LOVs to display Opening, Gambit and Variation names (including parent names).
The three shared LOVs read the approved Chess entity views and return numeric
entity IDs. Report SQL, column identities, saved report columns and the existing
Edit links retain their original keys. The hidden External Video ID stores a
YouTube video ID or the complete URL for other platforms. Filtering, sorting and download behaviour must be checked
in the installed application before relying on name-based semantics.

On Opening and Gambit, select a name in **Variations** to view the selected
line. Users with **Administration Rights** can select **Edit** on the same
row, including while viewing the parent and in the Opening and Gambit
relationship drawers. An Opening can also list variations owned by its linked
gambits. **Edit** opens the selected variation in the existing editor
with its saved owner. **Save** applies the usual PGN validation and refreshes
the originating Variations report, preserving the parent page or drawer.
**Cancel** discards changes. The read-only recovery application omits **Edit**.

Maintenance actions remain visible while selecting or scrolling content. Opening,
Gambit and Concept use a fixed bottom action bar with space reserved beneath the
page content; Variation and Video use the drawer footer. Save, Delete and Cancel
apply to the record, while Link, Unlink and editor actions remain beside their
related content. Cancel skips validation; Delete retains its existing confirmation
and record conditions.

Video opens on Details and offers Openings, Gambits, Variations and Concepts as
separate selector views. The selector has no Show All option and does not remember
the previous selection. URL appears first; URL, Title and Description use the available width;
Platform/Creator and Duration/Published On share rows when space permits. External
Video ID is hidden. Creator keeps the content-source picker and allows manual
entry. Duration parsing and publication-date format retain their existing behaviour.

The Video drawer releases its retained native publication-date popup whenever
it closes or is cancelled. Reopening the drawer creates a popup attached to the
current form, so choosing a date updates the visible Published On field. This
cleanup is limited to the Video date popup; other dialogs and session timeout
settings retain their existing behaviour.

## Relationship selection and save-first rules

Save a base record before changing its relationships. Unsaved records show a
save-first message and do not offer relationship actions; the server also
rejects premature requests. Delete is available only for saved records.

Applicable association reports share **Link Existing** and **Create New** actions
in the header. Both open native right drawers. Link Existing excludes current
associations; searching or choosing alone performs no write. Confirm **Link** to
add the association. Create New reuses the existing entity form and saves the new
record and association atomically. Validation errors remain in the drawer;
Cancel closes it without writing. Successful actions close the drawer and
refresh the originating report. When the parent's row version changes, the
other association reports also refresh to renew their signed controls. Unsaved
parent fields are retained. The parent accepts only a return matching the
signed origin and observed version.

| Origin | Association reports with Link Existing / Create New |
| --- | --- |
| Opening | Gambits, Related videos |
| Gambit | Linked openings, Related videos |
| Video | Openings, Gambits, Variations, Concepts |
| Concept | Openings, Gambits, Variations, Videos |

Aliases are scalar names: use their dedicated **Create Alias** drawer and
association-only broken-link removal. They have no invented View or Edit entity
actions. Variation ownership, a Game's opening and Commentary's exactly-one
subject are edited through their existing forms. They cannot be unlinked into an
invalid ownerless state. Indirect variations inherited through an opening's linked
gambits retain their actual owner and offer no misleading Unlink action. ECO
editing keeps its specialised staged workflow.

All mutations require the explicit EDIT render and Administration Rights.
VIEW hides association mutators; signed server checks also reject forged or
missing drawer contexts. Legacy link items/processes remain hidden compatibility
definitions so existing item references resolve; the permanent inline forms are
not rendered. The maintained generator is `tools/relationship_drawers.py`, called
by `tools/generate_viewer_apex.py` before report enhancements. Native wrappers 211/221/231/241/251 reuse
forms 11/21/31/41/51; page121 is the shared Link/Alias drawer. No database schema or
knowledge-model change is involved.

Commentary requires Kind, Title, Content and exactly one subject. Save validates
required fields with specific messages. Cancel skips validation and does not
write a record.

### Direct video access from reports (ORAC-CHESS-11)

The packaged application adds a **Videos** column to the Opening, Gambit,
Variation and Concept reports; the Variations reports within Opening and Gambit
(including their relationship drawers); and the Opening, Gambit and Variation
reports on Image. Counts use only the existing direct video mappings. Videos
linked solely to a parent or related entity do not contribute. Unsupported
entities, including Game, Commentary, ECO and Image itself, gain no count.

Zero appears as ordinary text. A positive count opens the **Linked videos**
read-only modal (page122), showing title, channel (`creator`) and runtime where
available. Each video title uses the existing HTTP(S) external-link behaviour,
opening another tab. **Close** cancels the modal and returns to its origin without
submitting a maintenance page. No link, unlink, create, edit, save or delete
controls are provided. See the ORAC-CHESS-11 entry in `verification.md` for
installed checks and remaining browser coverage.

The report column remains numeric for sorting, filtering and downloads. Existing
report filters, predicates, binds, pagination and default columns are preserved;
Videos appears immediately before ECO Codes in the default column selection
wherever ECO Codes is present; other defaults append Videos. Private saved
layouts remain unchanged. Existing private saved reports may require selecting
Videos through Actions → Columns. Counts refresh
when the report is queried again after a link changes.

`tools/video_reports.py` owns the four-subject allowlist and runs after
relationship-drawer cloning in `tools/generate_viewer_apex.py`. It groups each
existing `chess_video_{opening,gambit,variation,concept}_v` mapping once per
report query and left joins by the entity key, returning numeric zero with
`NVL`. A hidden presentation helper emits only a static anchor, escaped native
APEX URL and numeric count; the visible numeric column uses an explicit RAW
HTML-expression substitution for that already escaped helper. Page122 uses
four static query branches against approved mapping/video views, protected
nonpersistent context items, authenticated page access and checksum-protected
links. Invalid or missing context returns an empty listing.

Regenerate with `python3 plugins/orac_chess/tools/generate_viewer_apex.py`, then
`python3 plugins/orac_chess/tools/generate_mle_recovery.py`. The recovery export
retains the same read-only video access while preserving withdrawn-runtime
Variation/Game maintenance restrictions. This change creates no database
objects and requires no schema migration.


### Gambit side

In the **Side** field, choose the colour making the offer. **Unknown** is
available for new gambits and unresolved records. To change a classified side,
choose **White** or **Black**. It applies to both the
main Gambit form and the linked-record drawer. Existing records show their
saved side when opened.

The Gambits report uses **Side** for searching, filtering, sorting, grouping
and downloads. The pawn is decorative. A classified gambit opens with its offering side at
the bottom. An unknown side keeps the viewer’s manual orientation.
