# SPEC-0002 Chess video links and variation editing

Status: draft

Orac Chess Explorer users report that video links appear in sync across Opening, Gambit and Variation regions after linking or unlinking. The same ticket asks for direct access to variation PGN editing from Opening and Gambit reports. The affected application is 10030.

## Video link isolation

The packaged Video page already queries the three dedicated association views separately. The shared Link Existing dialogue and unlink dispatch already branch by relationship type, as does the linked videos report. The 27 November archived export also contains the independent Video page queries. These findings leave the reported runtime behaviour unresolved.

Before changing a video path, compare the displayed rows, link and unlink requests, installed APEX components and the actual subject/video pairs in the three association views. Use development application 10030 and an authorised disposable fixture or rollback-only API checks. Compare pair identities after each mutation. Preserve intentionally shared videos and their independent associations.

Fix the demonstrated source of any cross-region mutation, display or refresh error. The generation owners are the relationship drawers and video report builders. The browser relationship module owns refresh routing. The chess administration API owns database writes. If the installed application differs from the source, identify the specific drift and retain the evidence. Database or deployment changes require their applicable approval. If runtime access cannot establish the cause, record the failed or unavailable check and present the unresolved scope before handoff.

## Edit variation PGN from parent reports

Add a per-row **Edit PGN** action to the Variations reports on Opening and Gambit pages 11 and 21 and their generated drawer pages 211 and 221. Route to the existing page 31 editor using its native checksummed EDIT URL, clear page 31 cache and pass the selected row’s variation ID. This includes variations belonging to a gambit listed under an opening. Preserve existing View links and report scope.

Show the action to users with administration rights on these parent reports, including while viewing a parent. Keep the existing authorisation and save checks on the variation editor. Omit the action and its report configuration from the read-only recovery application. Test the nested dialogue path. Refresh the originating Variations report on successful save where the existing workflow needs it, preserving parent state and avoiding refresh of unrelated regions. Cancel must leave data intact.

## Verification and handoff

- For one video associated with three distinct subjects, verify that linking and unlinking each association changes only its own membership set. Verify the Video page regions, counts and linked videos report reflect their own records. Check duplicate and stale requests through the existing contract.
- Verify all four parent reports pass the selected variation ID and preserve their View path. Exercise PGN validation, save, reopen and cancel in an authorised development session. Verify an ordinary reader and the recovery application have no Edit PGN action.
- Run targeted repository tests and generation checks for APEX, recovery and browser behaviour. Add focused tests for acceptance paths the current suite does not cover. Update the relevant Chess plugin administration and verification documentation.
- Preserve local APEX export and test edits. Compare generated component changes against the working-tree baseline. Keep the reviewed diff in the current workspace for engineer review. Any development import needs separate authority and an appropriate rollback baseline.

The plan is subject to independent requirements and engineering review and engineer approval of the exact passing revision.
