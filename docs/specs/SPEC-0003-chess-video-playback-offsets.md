# SPEC-0003 Chess video playback offsets

Status: draft

Vikunja ORAC-CHESS-21, task 34. Orac Chess Explorer application 10030.

An administrator can link a shared video to several catalogue entries and give each link its own optional start time. Readers open the video at the time set for the entry they are viewing. A link without a start time opens the stored video URL. Existing catalogue links, shared video identities and permissions must survive the upgrade.

## Existing behaviour and scope

| Subject | Association table and its corresponding `_v` view | Existing application paths |
| --- | --- | --- |
| Opening | `CHESS_VIDEO_OPENING` | Related videos and creation from pages 11 and 211, Opening relationships on pages 41 and 241, linked videos on page 122 |
| Gambit | `CHESS_VIDEO_GAMBIT` | Related videos and creation from pages 21 and 221, Gambit relationships on pages 41 and 241, linked videos on page 122 |
| Variation | `CHESS_VIDEO_VARIATION` | Variation relationships on pages 41 and 241, linked videos on page 122 via Variation report counts including pages 11 and 21 and their drawers, 30 and 81 |
| Concept | `CHESS_VIDEO_CONCEPT` | Related videos and creation from pages 51 and 251, Concept relationships on pages 41 and 241, linked videos on page 122 |

Each association already uses the video and subject IDs as its key. The shared `CHESS_VIDEO` record carries `platform` and `video_url`. The schema design already reserves association-level seconds as a future extension. Games, commentary, images and publishers have no direct video associations in the plugin schema, application queries or relationship definitions. Reports may show videos for a linked subject, such as a variation within an opening. Those reports resolve the actual subject/video pair. The Video library, shared video details and provider metadata requests continue to operate on the shared record. The Variation detail page has no existing reciprocal video editor. Its association is edited on the Video side and read via page 122. [Chess schema design](../../plugins/orac_chess/docs/schema-design.md)

APEX reads granted views and writes through `CHESS_ADMIN_API`. Its private `CHESS_ADMIN_TAPI` takes the existing control lock and uses endpoint versions and caller-owned transactions. The final active package definitions are the `_eco.sql` replacements under Liquibase controller `14_eco_relationships.xml`. Page 121 is a signed, allowlisted Link Existing drawer. Page 41 creates videos from Opening, Gambit and Concept contexts. Page 241 is its generated detail drawer. The existing `SET_SUBJECT_VIDEO_LINK` and `CREATE_VIDEO_FOR_SUBJECT` public operations support Opening, Gambit and Concept. Variation already has a direct `LINK_VIDEO_VARIATION` API and Video-side editor.

## Provider capability and URL decisions

`P41_PLATFORM` currently has a static six-option list. There is no provider table. Extend that configuration as one SQL-owned provider list with each existing label, value, order and playback strategy. Expose its LOV data through a narrow read projection and derive `supports_start(platform, url)` from the same metadata and URL strategy used for server validation and formatting. Retain the YouTube default and support existing free-text platform values through the database contract. A provider outside the list has no offset capability. A provider that supports timestamps also requires a recognised URL type. The saved provider and URL are authoritative for an existing video.

| Configured provider | Start offset decision and evidence |
| --- | --- |
| YouTube | Enable verified watch and `youtu.be` share links, with a single `t=<seconds>s` query parameter. The provider’s Share menu supports **Start at**. For existing accepted embed URLs, use documented `start=<seconds>` in the query. Reuse the existing ID validator. Its `/shorts/` and `/live/` forms remain valid for storage. Enable timestamps on those forms only if acceptance confirms that the supplied URL surface honours them. [YouTube Help](https://support.google.com/youtube/answer/57741?co=GENIE.Platform%3DDesktop&hl=en), [YouTube player parameters](https://developers.google.com/youtube/player_parameters) |
| Vimeo | Enable recognised Vimeo video and player URLs. Add the `t=` fragment entry using the documented timecode format, for example `#t=1m2s`. Preserve the path, including an unlisted link’s identifier, and existing query parameters, such as `h=` on a player link. [Vimeo timecoded playback](https://help.vimeo.com/hc/en-us/articles/12425821012497-Start-playback-at-a-specific-timecode), [Vimeo segment links](https://help.vimeo.com/hc/en-us/articles/22926991831057-How-to-share-a-segment-of-a-video) |
| Twitch | Enable only recognised VOD links on `twitch.tv/videos/<numeric-id>` or `www.twitch.tv/videos/<numeric-id>`, using `t=<hours>h<minutes>m<seconds>s` in the query. Twitch officially supports sharing past broadcasts at a chosen second. An observed Twitch-generated VOD URL uses `t=`. Confirm against the current Share output on a playable VOD. Clips, live channels and unverified URL shapes remain ineligible. The documented embed parameter `time=` belongs to a different URL surface. [Twitch Share help](https://help.twitch.tv/s/article/how-to-share-a-stream?language=en_US), [Observed Twitch-generated VOD link](https://discuss.dev.twitch.com/t/clips-occasionally-have-wrong-vod-timestamp/9741), [Twitch embed documentation](https://dev.twitch.tv/docs/embed/video-and-clips/) |
| TikTok | Disable for outgoing links. The documented `seekTo` is a message to an embedded player. The `timestamp` player parameter controls timing display. [TikTok Embed Player](https://developers.tiktok.com/docs/en/embed-player) |
| Instagram | Disable for outgoing links. The published media and oEmbed interfaces document permalinks and embeds without start-at-link playback. [Instagram Media](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/), [Instagram oEmbed](https://developers.facebook.com/docs/graph-api/reference/instagram-oembed/) |
| Facebook | Disable for outgoing links. The documented `seek` is a method on an embedded player. [Facebook Embedded Video Player API](https://developers.facebook.com/docs/plugins/embedded-video-player/api) |

Generate playback URLs at read time through a shared SQL-callable formatter. A null start returns the original URL byte for byte. An explicit zero starts at the beginning. Replace provider-specific timing keys when supplying the association start. Resolve `?` versus `&` before the existing fragment and, for Vimeo, update the fragment separately. Preserve other parameter values and recognised fragment entries, avoid decoding and re-encoding unrelated parameters, and never rewrite the persisted URL. Test repeat formatting, pre-existing and duplicate timing keys, and legacy share links. Validate exact supported hosts and paths, reject lookalikes and malformed URLs for offsets, use locale-independent numeric formatting, and retain current HTTP(S) checks, attribute escaping and `noopener noreferrer` in APEX. Keep the link-rendering function tolerant of legacy data so ordinary report rows continue to render.

An end time could help share a bounded instructional excerpt. Vimeo documents a start-and-end outgoing clip link. YouTube documents `end` on embedded players, and its current Share at Timestamp feature supplies only a start. Twitch’s documented outgoing VOD sharing also supplies a start. This project’s existing action opens the provider link. Recommend shipping start only. A future end-time feature should define its availability and behaviour for each playback surface. [Vimeo segment links](https://help.vimeo.com/hc/en-us/articles/22926991831057-How-to-share-a-segment-of-a-video), [TeamYouTube sharing announcement](https://support.google.com/youtube/thread/425735532?hl=en&msgid=426546574), [YouTube player parameters](https://developers.google.com/youtube/player_parameters), [Twitch Share help](https://help.twitch.tv/s/article/how-to-share-a-stream?language=en_US)

## Proposed database contract

- Add nullable `START_OFFSET_SECONDS NUMBER` to each existing association. Use a checked integer range from zero through 2,147,483,647 seconds and store true integers without Oracle scale rounding. Document each column using the registered association abbreviations. Keep existing primary keys, foreign keys and rows. Extend each read view by appending the column. Keep `CHESS_VIDEO` and its read view free of offset data.
- Parse trimmed `MM:SS` and `HH:MM:SS` server-side. The first field can be wider than two digits. Subsequent fields have two digits, with seconds and the middle field in `00`–`59`. Blank clears a start time. Reject signs, fractions, non-ASCII digits, bad width, and overflow with a field-level message. Reopen using a canonical clock display. Do not use optional stored duration as a hard bound because duration is separately editable metadata and can be absent or stale.
- Add a trailing defaulted seconds argument to the active `LINK_VIDEO_*`, `SET_SUBJECT_VIDEO_LINK` and `CREATE_VIDEO_FOR_SUBJECT` operations so old positional and named callers retain their behaviour. Use a separate typed `SET_VIDEO_LINK_OFFSET` operation for changing or explicitly clearing a saved pair. Accept an allowlisted subject type, both IDs and expected endpoint versions where the existing caller holds them. Resolve the pair and versions under the control lock and return new versions using the existing conventions. Reuse the pair dispatch and version checks. Keep duplicate-link and stale-link errors. Update only the selected pair, increment both endpoint versions once for a real write, and keep the caller in control of commits. Preserve linked-create atomicity when offset validation fails.
- Validate capability from the saved platform and URL inside the existing control lock before any association write. Use the same validation when `SAVE_VIDEO` would change the platform or URL of a video with any saved offset. Permit changes between qualifying URLs while preserving the seconds. Reject moving to a provider or URL without start capability and tell the editor to explicitly clear the affected association offsets first. Count across all four tables. Keep TAPI execution private, use the approved API for APEX and seed writes, and limit grants for any new read projection or package to the existing parsing schema. Verify all owner-side association writers in the repo. Existing historical insert-only changesets can continue leaving the new column null.

## Proposed application and seed changes

- Extend `tools/relationship_drawers.py` and its existing signed page 121 flow to capture the optional start while creating any video relationship, and to offer **Edit start time** for an existing eligible pair. Bind the operation and existing target to the verified context. Authorise reads used to obtain edit state and recheck writes server-side. The same drawer covers all four Video-side relationship regions and the three existing reciprocal subject editors. Keep non-video drawer actions on their current path. Refresh only the originating relationship region, with the existing version and signed return discipline, on success. Cancel leaves the stored offset and both endpoints intact.
- Extend the page 41 linked-create flow and page 241 generation owner. On create from a subject, show **Start at** only when the current platform and proposed URL can represent a start. Shared-only video creation and metadata editing have no association timestamp control. For Link Existing, assess the selected video on the subject side and the parent video on the Video side. Use server-owned capability on initial render and when selection, URL or platform changes. Hide the whole field from view, keyboard order and assistive technology when unavailable. Discard stale async replies. If a change hides an entered value, retain it in the form draft and require explicit clearing or reconfirmation before submission. A stale hidden value sent directly to a server operation cannot be persisted. Reset drafts on successful save, cancellation or change to a different pair after confirmation.
- Use the derived playback URL for titles and Watch actions in `relationship_drawers.py`, any surviving `entity_navigation.py` legacy rendering branch, and all four `video_reports.py` page 122 queries. On Video-side rows, provide a per-pair playback action that uses that pair’s URL, including for Variation. Keep the existing internal subject navigation, direct association counts and shared Video library links. Carry playback read behaviour to the existing recovery export while preserving its documented PGN withdrawal and current relationship permissions.
- `tools/refresh_seeds.py` and `seed/current.json` are a portable path for maintained instructional data. Keep the existing format 1 key lists and add an optional per-subject-kind map from listed stable subject keys to non-null offset seconds. Capture all four offset columns, validate keys and integer bounds, and seed a captured offset only when inserting a missing association. Preserve values on existing pairs, even when the reviewed snapshot has a different or omitted offset. The historical `seed_runtime*.sql` paths and existing snapshots keep their current null-offset contract. Extend seed tests and docs and regenerate the affected video seed without refreshing unrelated catalogue data. Check self-contained offline replay and fresh-install round-trip for non-null offsets.

## Delivery order and compatibility

1. Record the approved source baseline. Add an immutable additive Liquibase migration before `09_admin_views.xml`, so fresh and upgraded schemas expose the new column before any view or package uses it. Preserve prior changeset identities and `plugin,prod` / `plugin` routing. Reuse the four existing view definitions and grants. Install provider metadata and formatting before dependent API and seed code. Compile the final active versions and confirm they expose the new API as the ordinary APEX schema. Retain managed plugin controller ordering.
2. Deploy database assets before the corresponding APEX export in an authorised environment. The prior APEX and seed callers can continue using the additive database shape. Test rollback by restoring the previous APEX export first and preserving the populated offset columns during application rollback. Treat any later schema downgrade that would discard offsets as a separate, explicitly approved migration with an export and tested restoration path.
3. The source impact inventory is the four tables and views, validation and active admin packages, provider read configuration, named APEX generators and exports, relationship browser adapter, portable video seed generator and tests. Update plugin administration, schema design, bootstrap seed and verification docs. Legacy seed runtime, existing public calls, direct counts, pure membership reports, historical acceptance fixtures and raw shared metadata are compatible unless the post-change search finds an explicit assumption on columns or signatures. The reference-query allowlist has no video-query capability. A repeated repository-wide search must cover all four old names, `VIDEO_URL`, existing mutation names and `START_OFFSET_SECONDS`. Review all residual paths that still render an association via a raw URL or overwrite an existing pair.
4. Keep the proposed review candidate in the current workspace against the recorded working-tree baseline, subject to engineer approval of that handoff location and this specific draft revision. `develop` at planning time is `c8cace9d`. Both APEX exports, the recovery generator, browser and Python tests, portable snapshot and some plugin docs already have local edits. Capture pre-change file hashes and a local diff manifest, make targeted changes on top of those edits and inspect generator output in a disposable copy before applying it. Provide a scoped diff against that baseline, including generated artefacts and test evidence. A checkout based solely on HEAD would miss those changes and is not the proposed integration baseline. No Git operations or deployments are implicit in this specification.

## Acceptance evidence

| Ticket criterion | Planned evidence |
| --- | --- |
| Independent starts on one shared video | In a rollback-only database fixture, link one video to all four subject kinds with different offsets and link it to a second subject of one kind. Edit and clear one pair, test unlink, and assert the other links, video identity and playback URLs remain correct. |
| Conditional visibility and provider changes | Exercise authorised linked create, Link Existing from either side, and edit-pair drawers. Assert the accessible field appears only for qualifying selections and is removed for unsupported providers and URL shapes. Check draft retention, stale replies, simultaneous changes and cancellation. |
| Server-side prevention | Submit malformed, fractional, overflowing and unsupported values through the public API and attempt forged/stale APEX requests. Test supported-to-unsupported platform and URL edits with saved starts, then explicit clear and retry. Demonstrate that concurrent link and video changes serialize or reject stale versions without losing data. |
| Provider-specific playback | Assert raw and generated playback targets for YouTube short, watch and verified embed links, Vimeo public/player URLs with parameters, and Twitch past broadcasts. Validate outgoing playback against current provider Share output. Check reader mode, recovery and hosted application URL escaping. |
| Legacy playback and existing data preserved | Fresh install and upgrade from an approved disposable baseline. Compare existing IDs, pair memberships, shared URLs and versions. Confirm null legacy offsets, old API calls, repeated seed replay and no changes to omitted or manually edited offsets. |
| All types and downstream paths | Check four SQL views and page 122 branches against actual fixture pairs. Open each existing reader and editor path and confirm the same pair and time. Verify no offset leaks between subjects in a reused session or report refresh. |

Run focused Chess Python checks covering administration, video reports, APEX callbacks, schema, seed refresh and viewer code. Run `plugins/orac_chess/browser/apex.test.mjs` with Node and any focused relationship acceptance tests. Run `generate_viewer_apex.py --check`, `generate_eco_apex.py --check`, `generate_mle_recovery.py --check` and the offline seed `--check`. Extend rollback-only `db/acceptance/verify_subject_videos.sql` or add an integrated companion with failure propagation. Record environment identity, compile results, row and version invariants, fresh/upgrade evidence and read-only versus administrator browser checks. Browser and database execution need an authorised environment and a known APEX import baseline. Record actual results and any unavailable evidence.

## Decisions to confirm and handoff

### Video maintenance form revision

The engineer identified the existing Video maintenance drawer as the intended
editor and supplied a screenshot of the Video details tab. This revision
supersedes the report-row controls and the earlier dedicated offset dialog.

- Place one native **Start at** item immediately below **Video URL** in
  **Video details** when the Video form is opened for a specific association
  with a supported provider and URL. Use the existing **Save** and **Cancel**
  buttons. Display `0:00:00` for an unset offset and keep a blank value as
  the clear operation. An untouched default preserves the stored null and
  original URL. An explicitly entered zero remains a valid offset.
- Reuse the existing subject-side Edit action to open the Video form with
  the association selected. When opened directly from the Videos catalogue,
  the same form offers a native association selector within **Video details**
  for the Video's existing links, including Variations. Initial selection is
  blank. Keep **Start at** immediately below **Video URL**, hidden until a
  qualifying pair is selected, and place the selector below the clock.
  Include subject type and name in each option. Require confirmation before
  abandoning a dirty offset on switching selection. The selector never
  appears in a report or in a preselected subject-side edit.
  Bind the edit context to the app/session/page/intent, entity type, both IDs
  and both versions. Verify signed context, authorisation and current pair
  membership server-side before saving. Keep the create-link use case in
  its existing form.
- Save video metadata and the association offset in one transaction using
  the existing APIs. Reuse returned versions when both change. If the
  proposed provider/URL becomes ineligible, allow explicit clearing of the
  current pair before the metadata validation and reject the change if
  another pair still has an offset. Roll back both operations on failure.
  Propagate changed versions through the existing signed drawer close and
  refresh path. Cancel writes no data.
- Remove the inline input, Save button, status widgets and offset-specific
  AJAX plumbing from the relationship reports. Preserve their existing
  Edit, View and Watch actions, including provider-aware playback links.
  No database migration or seed replay is required.
- Verify the rendered field order with the supplied screenshot as the
  reference. Exercise the signed edit path, Save, Cancel, default display,
  unsupported providers and URLs, cross-pair isolation, navigation from
  both sides, stale versions, and the absence of report widgets. Use a
  scoped, independently reviewed APEX import preserving existing installed
  customisations. Compare video and association fingerprints before and
  after import.

### Recorded duration validation

The engineer subsequently required every new or explicitly edited start time
to be strictly earlier than the recorded duration when a duration is present.
This supersedes the original proposal to leave recorded duration out of
validation. Clearing a start and setting a start on a video with no recorded
duration remain supported.

Provider research establishes capabilities and candidate syntax. Confirm actual current playback and recognised URL fixtures for YouTube direct links, Vimeo and Twitch before claiming those integrations verified. A provider discrepancy that affects supported links requires revising this design and its acceptance cases.

Vikunja currently reports task 34 in Doing. Adoption of that claim requires the coordinator’s recorded authority and evidence under the repository workflow. Keep the plan draft and record its exact reviewed and approved revision, the actual role assignments, the agreed review location and the authorised test environment before implementation. Publish or move the task only through the approved workflow after verification and handoff.
