# Tactical and strategic concepts

The maintained catalogue supplies 25 tactical concepts and 25 strategic concepts.
Tactics concern concrete threats and combinations whose success depends on
calculation. Strategy concerns plans, piece placement and lasting features of a
position. The ideas overlap: Pawn Storms is a strategic king-attack plan that can
produce tactical sacrifices, discovered attacks and mating nets. Each concept
has one stable identity and one classification, rather than duplicate records.

Every entry includes a definition, practical application, objective, favourable
conditions, common mistakes and alternative terminology. Difficulty is suggested
as BEGINNER, INTERMEDIATE or ADVANCED. `learning_order` is the category-local
rank below; consumers should sort by category, learning order (nulls last), then
name or code. No unverified FEN/PGN examples are supplied by this catalogue.

## Tactical catalogue

| Rank | Concept | Difficulty |
| --- | --- | --- |
| 1 | Fork | Beginner |
| 2 | Pin | Beginner |
| 3 | Skewer | Beginner |
| 4 | Discovered Attack | Intermediate |
| 5 | Double Attack | Beginner |
| 6 | Removing the Defender | Intermediate |
| 7 | Deflection | Intermediate |
| 8 | Decoy | Intermediate |
| 9 | Overloading | Intermediate |
| 10 | Zwischenzug (Intermediate Move) | Intermediate |
| 11 | Discovered Check | Intermediate |
| 12 | Double Check | Intermediate |
| 13 | Back-Rank Mate | Beginner |
| 14 | Mating Net | Intermediate |
| 15 | Sacrifice | Intermediate |
| 16 | Clearance | Intermediate |
| 17 | Interference | Intermediate |
| 18 | X-Ray Attack | Intermediate |
| 19 | Trapped Piece | Beginner |
| 20 | Perpetual Check | Intermediate |
| 21 | Windmill | Advanced |
| 22 | Desperado | Advanced |
| 23 | Pawn Breakthrough | Intermediate |
| 24 | Underpromotion | Intermediate |
| 25 | Stalemate Trap | Intermediate |

## Strategic catalogue

| Rank | Concept | Difficulty |
| --- | --- | --- |
| 1 | Centre Control | Beginner |
| 2 | Piece Development | Beginner |
| 3 | King Safety | Beginner |
| 4 | Pawn Structure | Beginner |
| 5 | Piece Activity | Beginner |
| 6 | Initiative | Intermediate |
| 7 | Space Advantage | Intermediate |
| 8 | Open Files and Ranks | Beginner |
| 9 | Outposts | Intermediate |
| 10 | Weak Squares | Intermediate |
| 11 | Pawn Breaks | Intermediate |
| 12 | Pawn Storms | Intermediate |
| 13 | Opposite-Side Castling Attacks | Intermediate |
| 14 | Minority Attack | Intermediate |
| 15 | Prophylaxis | Intermediate |
| 16 | Improving the Worst-Placed Piece | Beginner |
| 17 | Good and Bad Bishops | Beginner |
| 18 | Bishop Pair Advantage | Intermediate |
| 19 | Knight versus Bishop | Intermediate |
| 20 | Rook Activity and the Seventh Rank | Intermediate |
| 21 | Weak Pawns and Pawn Islands | Beginner |
| 22 | Passed Pawns | Beginner |
| 23 | Blockade | Intermediate |
| 24 | Trading and Simplification | Beginner |
| 25 | Converting an Advantage | Intermediate |

## Maintaining authored content

Edit `seed/current.json`, adding or updating `kind: CONCEPT` entries in
`catalogue.entries`. Retain the existing `key` and immutable `concept_code` when
renaming or revising an entry. Set category to `TACTIC` or `STRATEGY` for this
curriculum, assign a distinct positive `learning_order` within that category,
and choose the suggested difficulty. Keep all six educational sections useful
and specific. Aliases live in the description's Aliases section. Concept links
use stable `opening_keys`, `gambit_keys` and `variation_keys` in `relationships`.

Run the existing refresh command from the repository root:

```bash
.venv/bin/python plugins/orac_chess/tools/refresh_seeds.py \
  --from-snapshot plugins/orac_chess/seed/current.json
.venv/bin/python plugins/orac_chess/tools/refresh_seeds.py \
  --from-snapshot plugins/orac_chess/seed/current.json --check
```

This regenerates the maintained SQL, including
`db/schema/seed_data/chess_catalogue.sql`; it does not write to a live
database. The existing managed plugin installation/upgrade applies the SQL:

```bash
bin/orac-plugin.sh install --bundled orac_chess
```

Run deployment only against an authorised target through the host workflow.
Concepts use the existing private catalogue ledger and three-way merge. Seed
updates change fields that still match their applied baseline; manual field
edits remain overrides. Existing manual records with a matching concept code
are adopted without replacing their scalar values. A matching name (ignoring
case and surrounding whitespace) with a different code refuses synchronisation
rather than creating a duplicate or recoding a manual record. Review that
identity conflict and reconcile the authored snapshot with the intended existing
identity before retrying; no automatic rename or recode is performed. Omitted manual concepts
remain, and deleted tracked concepts retain tombstone protection. Reapplying
unchanged data must not advance entity versions. See
[seed workflow](bootstrap-seeds.md) for the complete capture and merge policy.

## Instructional videos

`CHESS_VIDEO` remains the shared metadata store, with creators/publishers in
`CHESS_CONTENT_SOURCE`. `CHESS_VIDEO_CONCEPT` is the existing many-to-many link:
one concept can have several videos and one video can explain several concepts.
The same refresh command also handles `CHESS_VIDEO_OPENING`,
`CHESS_VIDEO_GAMBIT` and `CHESS_VIDEO_VARIATION`.

In a portable video's `concept_keys`, list the stable catalogue keys of the
concepts it demonstrably teaches. Use only verified existing records or
repository-supplied verified URLs and external IDs. This release adds no videos
or inferred associations. An empty `concept_keys` is valid and does not fail
installation. Validation refuses a reference to a missing concept; correct the
reviewed snapshot rather than silently creating a target or dropping the link.

`db/schema/seed_data/chess_video.sql` resolves identities and adds missing
links through existing APIs after catalogue creation. Repeated links are skipped.
Existing video metadata and manual links are preserved. Removing an association
from the seed does not unlink it: the established video policy is additive.
Remove obsolete relationships explicitly through the existing administration
workflow when appropriate; seed refresh does not perform destructive cleanup.

For a selective refresh of concepts and their video associations, repeat `--only`:

```bash
.venv/bin/python plugins/orac_chess/tools/refresh_seeds.py \
  --from-snapshot plugins/orac_chess/seed/current.json \
  --only concepts
```

Concept selection also regenerates video links so the reviewed concept graph and
its associated instructional videos stay together. See the seed guide for group
selection and dependency validation. The application remains `10030`, workspace
`ORAC`, parsing schema `ORAC_APX_PUB`; this change does not create an application.
