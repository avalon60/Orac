# Opening definition audit

## Data convention

A principal PGN ends at the first position that defines its subject. For a
named variation, the PGN ends at the position that defines that variation.
A different history reaching the same position is an alternative move order.
Compare piece placement, side to move, castling rights and legal en passant
availability when testing equivalence. PGN move counters can differ.

A continuation extends from the end of its parent. A variation can branch
earlier. A trap is a tactical continuation that takes advantage of inaccurate
play. Use its documented name when available. The current model stores a trap
as a continuation and explains its character in the annotation. It represents
a transposed move order as an alternative, with the divergence recorded in
half-moves from the initial position. The viewer's term **principal line**
identifies the root of the tree. The retained `MAIN` value is the database
role for that root.

## Corrections

| Subject | Original principal PGN, preserved as a child | Corrected principal PGN | ECO, principal / child |
| --- | --- | --- | --- |
| Tennison Gambit | Brigg's Trap · `1. e4 d5 2. Nf3 dxe4 3. Ng5 Nf6 4. Nc3 Bf5 5. Qe2 Qd4 *` | `1. e4 d5 2. Nf3 *` | A06 / A06 |
| Diemer-Duhm Gambit | Diemer-Duhm Gambit Accepted · `1. e4 e6 2. d4 d5 3. c4 dxe4 *` | `1. e4 e6 2. d4 d5 3. c4 *` | C00 / C00 |
| Belgrade Gambit | Modern Defense · `1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4 exd4 5. Nd5 Nxe4 6. Qe2 f5 *` | `1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4 exd4 5. Nd5 *` | C47 / C47 |
| King's Knight Opening | Konstantinopolsky · `1. e4 e5 2. Nf3 Nc6 3. g3 *` | `1. e4 e5 2. Nf3 *` | C40 (previously C44) / C44 |

Tennison's alternative `1. Nf3 d5 2. e4 *` reaches the same position after
three half-moves and carries A06. Its alternative branches at half-move 0.
Brigg's Trap continues from half-move 3. The original Zukertort Opening
reference rows already represent both named positions in that opening's tree.
The Gambit remains linked to Zukertort Opening.

The pinned Lichess sources are [a.tsv lines 242–243](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L242-L243)
and [c.tsv lines 11–12](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L11-L12),
[563](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L563),
[696](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L696)
and [795–796](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L795-L796).
Eric Schiller gives the knight-first Tennison move order in
[*Unorthodox Chess Openings*](https://masterinchess.com/Media/2025/11/Unorthodox-Chess-Openings-by-Eric-Schiller.pdf).

## Catalogue-wide findings

The original portable snapshot includes 131 openings, 613 gambits and 4,558
variation rows. The production PGN adapter replayed every line successfully.
All 4,558 move histories match an occurrence in the pinned source, and every
line has at least one ECO code from a matching occurrence. Matching a history
and ECO confirms that the sequence is a sourced line. Determining whether it
defines the subject also requires checking the name and the position.

Each of the 740 subjects with a PGN had one principal line. The 3,818 child
rows had valid parent ownership and branch prefixes. The snapshot represents
3,128 distinct terminal positions. Shared positions include deliberate reuse
across opening and gambit trees, so position equality alone is insufficient
evidence for deleting a row. Among 3,818 rows with both a literal source name
and matching history, 104 include additional ECO codes. The audit does not
attribute those additional codes to a classification error without reviewing
the individual associations and their provenance.

Four subjects have no principal PGN. The source lists a Pillsbury Attack
position at D55. Its installation record needs a reviewed owner and parent
mapping. The separately stored `Scandanavian Defence` spelling merits an
identity review before any merge. The other two entries carry
`ZZ_UI_BUGHUNT` fixture names.

The shorter-prefix scan found 47 principal rows with an owner's name in a
source occurrence at an earlier position. This includes family-name matches
that require judgement. An exact-name subset of 25 includes 24 roots with
dependent branches. Shortening those lines requires deciding how to preserve
their existing children and branch relationships. This change addresses the
source-confirmed candidates with no existing child dependency. The follow-up reviewed each of those trees and the cross-history candidates.
The results and any remaining discrepancies are recorded below.

### Exact-name candidates with dependent branches

| Subject | Stored principal PGN | Earlier exact-name source PGN | Source ECO | Direct children |
| --- | --- | --- | --- | ---: |
| Alekhine Defense | `1. e4 Nf6 2. e5 Nd5 3. Bc4 Nb6 4. Bb3 c5 5. d3 *` | `1. e4 Nf6 *` | [B02](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L131) | 23 |
| Benko Gambit | `1. d4 Nf6 2. c4 c5 3. d5 b5 4. cxb5 a6 5. bxa6 Bxa6 6. Nc3 d6 7. Nf3 g6 8. Nd2 *` | `1. d4 Nf6 2. c4 c5 3. d5 b5 *` | [A57](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L690) | 18 |
| Benko Gambit | `1. d4 Nf6 2. c4 c5 3. d5 b5 4. Nf3 *` | `1. d4 Nf6 2. c4 c5 3. d5 b5 *` | [A57](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L690) | 20 |
| Blackmar-Diemer Gambit | `1. d4 d5 2. e4 dxe4 3. Nc3 Bf5 4. f3 Nf6 5. Bc4 *` | `1. d4 d5 2. e4 *` | [D00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L3) | 30 |
| Caro-Kann Defense | `1. e4 c6 2. Nf3 d5 3. d3 dxe4 4. dxe4 Qxd1+ 5. Kxd1 *` | `1. e4 c6 *` | [B10](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L264) | 44 |
| Center Game | `1. e4 e5 2. d4 exd4 3. Bd3 *` | `1. e4 e5 2. d4 *` | [C20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L217) | 11 |
| Danish Gambit | `1. e4 e5 2. d4 exd4 3. c3 d5 *` | `1. e4 e5 2. d4 exd4 3. c3 *` | [C21](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L256) | 6 |
| Dutch Defense | `1. d4 f5 2. g3 c6 3. Bg2 g6 4. Nf3 Bg7 5. O-O Nh6 *` | `1. d4 f5 *` | [A80](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L754) | 42 |
| Elephant Gambit | `1. e4 e5 2. Nf3 d5 3. Nxe5 dxe4 4. Bc4 Qg5 *` | `1. e4 e5 2. Nf3 d5 *` | [C40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L558) | 2 |
| Englund Gambit | `1. d4 e5 2. dxe5 Nc6 3. Nf3 Bc5 *` | `1. d4 e5 *` | [A40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L504) | 13 |
| Englund Gambit | `1. d4 e5 2. dxe5 Nc6 3. Nf3 Bc5 *` | `1. d4 e5 *` | [A40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L504) | 14 |
| French Defense | `1. e4 e6 2. d4 a6 3. Nf3 b5 4. Bd3 c5 5. c3 Bb7 6. O-O Nf6 *` | `1. e4 e6 *` | [C00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L2) | 54 |
| Hungarian Opening | `1. g3 Nc6 2. Nc3 d5 3. d4 e5 4. dxe5 d4 5. Ne4 f5 *` | `1. g3 *` | [A00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L39) | 18 |
| King's Gambit | `1. e4 e5 2. f4 exf4 3. Bc4 Qh4+ 4. Kf1 Ne7 5. Nc3 g5 6. d4 Bg7 *` | `1. e4 e5 2. f4 *` | [C30](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L366) | 114 |
| Nimzo-Indian Defense | `1. d4 Nf6 2. c4 e6 3. Nc3 Bb4 4. Qc2 O-O 5. a3 Bxc3+ 6. Qxc3 b6 *` | `1. d4 Nf6 2. c4 e6 3. Nc3 Bb4 *` | [E20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/e.tsv#L138) | 29 |
| Nimzowitsch Defense | `1. e4 Nc6 2. Nc3 Nf6 3. d4 e5 *` | `1. e4 Nc6 *` | [B00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L18) | 16 |
| Petrov's Defense | `1. e4 e5 2. Nf3 Nf6 3. Qe2 Nc6 4. d4 *` | `1. e4 e5 2. Nf3 Nf6 *` | [C42](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L642) | 16 |
| Pirc Defense | `1. e4 d6 2. d4 Nf6 3. Nf3 *` | `1. e4 d6 *` | [B00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L69) | 10 |
| Ponziani Opening | `1. e4 e5 2. Nf3 Nc6 3. c3 d5 4. Qa4 Bd7 *` | `1. e4 e5 2. Nf3 Nc6 3. c3 *` | [C44](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L706) | 9 |
| Ruy Lopez | `1. e4 e5 2. Nf3 Nc6 3. Bb5 g6 4. c3 a6 5. Ba4 d6 6. d4 Bd7 *` | `1. e4 e5 2. Nf3 Nc6 3. Bb5 *` | [C60](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L1017) | 42 |
| Scandinavian Defense | `1. e4 d5 2. exd5 e5 3. dxe6 Bxe6 *` | `1. e4 d5 *` | [B01](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L85) | 24 |
| Sicilian Defense | `1. e4 c5 2. Nf3 Nf6 3. e5 Nd5 4. Nc3 e6 5. Nxd5 exd5 6. d4 Nc6 *` | `1. e4 c5 *` | [B20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L374) | 127 |
| Trompowsky Attack | `1. d4 Nf6 2. Bg5 c5 3. d5 Qb6 4. Nc3 *` | `1. d4 Nf6 2. Bg5 *` | [A45](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L605) | 5 |
| Vienna Game | `1. e4 e5 2. Nc3 Bb4 3. Qg4 Nf6 *` | `1. e4 e5 2. Nc3 *` | [C25](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L320) | 31 |

The King's Knight correction also exposes the shorter C44 **Normal Variation**
as an optional addition in the [Lichess comparison](lichess-catalogue-comparison.md).
The old principal line is preserved as **Konstantinopolsky**. Normal Variation
is a separate intermediate position and remains a catalogue proposal.

## Installation and development database

The editable source is `seed/current.json`. Its generated SQL is
`db/schema/seed_data/chess_catalogue.sql`. The controller
`db/liquibase/controllers/15_eco_seed_batches.xml` runs
`db/schema/seed_data/chess_defining_lines_2026_11_27.sql` before the current
catalogue seed. The migration compares the known old source PGNs, uses the
existing validated writers and catalogue ledger, and keeps the original
principal IDs. A savepoint rolls back the group if a stored line conflicts or
a child cannot be established. Liquibase rollback preserves corrected records
and later edits. Historical releases and the pinned source remain intact.

The scoped changeset ran against `ORAC_CHESS` in development `FREEPDB1` on
27 November 2026. It recorded one executed Liquibase history row. The four
principal IDs are 134 (Tennison), 142 (Diemer-Duhm), 133 (Belgrade) and 107
(King's Knight). The new variation IDs are 5493 (Tennison via `1.Nf3`), 5494
(Brigg's Trap), 5495 (Diemer-Duhm Accepted), 5496 (Modern Defense) and 5497
(Konstantinopolsky). The upgraded PGNs, names, ECO codes, parents and branch
lengths match the seed. Tennison gambit 203 still links to video 684. The
affected principal lines had no variation-level video, concept, image or
commentary associations before migration. Oracle reported zero orphan
variation parents and zero invalid Chess objects after deployment.

Two rollback-only executions produced identical rows and row versions, and the
rollback removed the rehearsal changes. The managed deployment was then run
twice. The second run retained the original principal IDs at version 2, the
same five inserted IDs at version 1 and the single Liquibase history record.
The managed update logs are in the development database deployment log
directories `20261127_173216` and `20261127_173907`.

## Initial deployment validation

The whole-snapshot replay after the four repairs and the ICBM addition
validated 4,564 PGNs and 3,824 child edges. Automated viewer tests verified
selecting the Tennison alternative, Brigg's Trap and the nested ICBM Trap,
then returning to the principal. The installed APEX Gambit report ran as
`ORAC_APX_PUB` and returned four Tennison lines, including one ICBM Trap
with the expected parent and branch point. The temporary test session was
deleted. The browser session expired, so visual verification stopped at
sign-in. An isolated fresh installation remains unverified.

The Oracle catalogue fixture harness initially reached a JSON serialisation
size limit while inspecting the deprecated-key report. It passed after its
assertion was changed to inspect a CLOB. The fixture exercises creation,
repeat, corrections, user overrides, adoption, tombstones, deprecation and
atomic failures. The broader Chess suite finished with 269 passing tests and
18 failures in the pre-existing APEX exports and their test expectations.
The focused seed, seed refresh, ECO, viewer and Lichess comparison suites passed
all 106 tests.

## Intercontinental Ballistic Missile Trap

The second migration, `db/schema/seed_data/chess_icbm_trap_2026_11_27.sql`,
added variation 5504 under Tennison gambit 203 in development `FREEPDB1`.
It is an A06 continuation at half-move 3 of the knight-first variation 5493.
The 15-half-move PGN ends with `8.Qxd8`. Tennison's principal 134 and
Brigg's Trap 5494 retained their PGNs, IDs and row versions. The variation
annotation stores the short name, alternate names, colour and tactical themes.
The existing model displays the annotation on the variation detail page.
The Variations report searches the canonical name.

The managed deployment recorded one successful changeset. Oracle validated
the PGN, parent edge, annotation and A06 association after deployment and
matched the other corrected records to the seed again. The rollback rehearsal
ran the new SQL twice and obtained the same variation ID and version before
rolling back. The managed update log is in deployment directory
`20261127_175238`.


## Reviewed dependent-tree corrections

The follow-up compared each principal history and its terminal position with the
pinned reference, using source names and owner context together. This caught
overlong principals and roots on different move orders, such as the Sicilian
Defense and the Scotch Game. Exact duplicate defining histories already in a
tree are promoted. The former root becomes a named branch and both records keep
their IDs and existing associations. The remaining roots are revised in place,
and their previous full PGNs are preserved in new branches with sourced names.

The controller installs `chess_definition_migration_api` as a private writer
with no consumer grants. In each update it checks stored identities and PGNs,
takes the existing catalogue lock, and validates the complete revised tree
before returning. The immutable data changeset rolls back as a unit on failure.
The writer keeps child PGNs, identities, and relationship references. It
moves a direct child only when the old parent history is needed after the
reviewed split. No supported data model or APEX API changes are required.
The already deployed Tennison and ICBM changesets are kept intact.

The reviewed batch contains 78 principal corrections, with 69 in-place
revisions and 9 promotions. The portable seed plans to change
1,466 direct parent edges. Existing owner-level
ECO groups are independent of the corrected principal line tags. The
original ECO remains on each preserved full history.

For the Pirc, the defining setup includes `3...g6`, which distinguishes it
from other openings beginning with `1...d6`. The Benoni root uses the
reference's generic A56 move order. The King's Indian Attack is a system,
so A07 represents one early reference move order and the alternative routes
remain in its tree. The similarly named Polish Gambit and Czech Defense
retain their source families. The Irish Gambit namesake entered via
`1.d4` is a separate identity.
[Chess.com Pirc main line](https://www.chess.com/openings/Pirc-Defense-Main-Line)
[Chess.com Benoni reference](https://www.chess.com/openings/Benoni-Defense)

| Subject | Former principal PGN | Named line retained | Reviewed defining PGN | ECO former → defining | DEV principal / retained ID |
| --- | --- | --- | --- | --- | --- |
| Albin Countergambit (gambit) | `1. d4 d5 2. c4 e5 3. dxe5 d4 4. e3 Bb4+ 5. Bd2 dxe3 *` | Queen's Gambit Declined: Albin Countergambit, Lasker Trap | `1. d4 d5 2. c4 e5 *` | D08 → [D08](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L164) | 126 / 5612 |
| Alekhine Defense (opening) | `1. e4 Nf6 2. e5 Nd5 3. Bc4 Nb6 4. Bb3 c5 5. d3 *` | Alekhine Defense: Kmoch Variation | `1. e4 Nf6 *` | B02 → [B02](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L131) | 74 / 5631 |
| Benko Gambit (gambit) | `1. d4 Nf6 2. c4 c5 3. d5 b5 4. Nf3 *` | Benko Gambit Declined: Main Line | `1. d4 Nf6 2. c4 c5 3. d5 b5 *` | A57 → [A57](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L690) | 123 / 5608 |
| Benko Gambit (opening) | `1. d4 Nf6 2. c4 c5 3. d5 b5 4. cxb5 a6 5. bxa6 Bxa6 6. Nc3 d6 7. Nf3 g6 8. Nd2 *` | Benko Gambit: Nd2 Variation | `1. d4 Nf6 2. c4 c5 3. d5 b5 *` | A58 → [A57](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L690) | 94 / 5630 |
| Benoni Defense (opening) | `1. d4 e6 2. c4 c5 3. d5 exd5 4. cxd5 d6 5. Nc3 g6 6. e4 Bg7 7. Nf3 Ne7 *` | Benoni Defense: Franco-Sicilian Hybrid | `1. d4 Nf6 2. c4 c5 *` | A40 → [A56](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L683) | 93 / 5662 |
| Bird Opening (opening) | `1. e4 c5 2. f4 d5 3. Nf3 dxe4 *` | Bird Opening: Dutch Variation, Batavo Gambit | `1. f4 *` | B21 → [A02](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L161) | 80 / 5658 |
| Bishop's Opening (opening) | `1. e4 e5 2. Nc3 Nc6 3. Bc4 Nf6 4. d3 Bb4 5. Ne2 *` | Bishop's Opening: Vienna Hybrid, Hromádka Variation | `1. e4 e5 2. Bc4 *` | C28 → [C23](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L271) | 70 / 5650 |
| Blackmar-Diemer Gambit (gambit) | `1. d4 d5 2. e4 dxe4 3. Nc3 Bf5 4. f3 Nf6 5. Bc4 *` | Blackmar-Diemer Gambit: Zeller Defense, Soller Attack | `1. d4 d5 2. e4 *` | D00 → [D00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L3) | 119 / 5605 |
| Bogo-Indian Defense (opening) | `1. d4 Nf6 2. c4 e6 3. Nf3 b6 4. g3 Bb7 5. Bg2 Bb4+ 6. Bd2 Bxd2+ 7. Qxd2 O-O 8. Nc3 Ne4 9. Qc2 Nxc3 10. Ng5 *` | Bogo-Indian Defense: Monticelli Trap | `1. d4 Nf6 2. c4 e6 3. Nf3 Bb4+ *` | E11 → [E11](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/e.tsv#L44) | 91 / 5668 |
| Borg Defense (opening) | `1. d4 g5 *` | Borg Defense: Borg Gambit | `1. e4 g5 *` | A40 → [B00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L3) | 1089 / 5671 |
| Budapest Gambit (gambit) | `1. d4 Nf6 2. c4 e5 3. dxe5 Ng4 4. Nf3 *` | Indian Defense: Budapest Gambit Accepted, Main Line, Adler Variation | `1. d4 Nf6 2. c4 e5 *` | A52 → [A51](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L659) | 122 / 5611 |
| Caro-Kann Defense (opening) | `1. e4 c6 2. Nf3 d5 3. d3 dxe4 4. dxe4 Qxd1+ 5. Kxd1 *` | Caro-Kann Defense: Endgame Variation | `1. e4 c6 *` | B10 → [B10](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L264) | 63 / 5625 |
| Catalan Opening (opening) | `1. c4 e6 2. Nf3 d5 3. g3 Nf6 4. Bg2 Be7 5. d4 O-O 6. O-O c6 *` | Catalan Opening: Closed (former principal move order) | `1. d4 Nf6 2. c4 e6 3. g3 *` | E06 → [E00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/e.tsv#L2) | 100 / 5664 |
| Center Game (opening) | `1. e4 e5 2. d4 exd4 3. Bd3 *` | Center Game: Ross Gambit | `1. e4 e5 2. d4 *` | C21 → [C20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L217) | 104 / 5641 |
| Cochrane Gambit (gambit) | `1. e4 e5 2. Nf3 Nf6 3. Nxe5 d6 4. Nxf7 Kxf7 5. d4 *` | Petrov's Defense: Cochrane Gambit, Center Variation | `1. e4 e5 2. Nf3 Nf6 3. Nxe5 d6 4. Nxf7 *` | C42 → [C42](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L663) | 141 / 5619 |
| Colle System (opening) | `1. d4 Nf6 2. Nf3 e6 3. e3 c5 4. Bd3 d5 5. c3 *` | Queen's Pawn Game: Colle System, Traditional Colle | `1. d4 d5 2. Nf3 Nf6 3. e3 *` | D05 → [D04](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L120) | 101 / 5660 |
| Danish Gambit (gambit) | `1. e4 e5 2. d4 exd4 3. c3 d5 *` | Danish Gambit Declined: Sörensen Defense | `1. e4 e5 2. d4 exd4 3. c3 *` | C21 → [C21](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L256) | 114 / 5617 |
| Double Muzio Gambit (gambit) | `1. e4 e5 2. f4 exf4 3. Nf3 g5 4. Bc4 g4 5. O-O gxf3 6. Qxf3 Qf6 7. Nc3 *` | King's Gambit Accepted: Double Muzio Gambit, Bello Gambit | `1. e4 e5 2. f4 exf4 3. Nf3 g5 4. Bc4 g4 5. O-O gxf3 6. Qxf3 Qf6 7. e5 Qxe5 8. Bxf7+ *` | C37 → [C37](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L490) | 1749 / 1281 |
| Dresden Opening (opening) | `1. e4 e5 2. Nf3 Nc6 3. c4 Nf6 4. Nxe5 *` | Dresden Opening: The Goblin | `1. e4 e5 2. Nf3 Nc6 3. c4 *` | C44 → [C44](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L698) | 1095 / 5645 |
| Dutch Defense (opening) | `1. d4 f5 2. g3 c6 3. Bg2 g6 4. Nf3 Bg7 5. O-O Nh6 *` | Dutch Defense: Leningrad, Basman System | `1. d4 f5 *` | A81 → [A80](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L754) | 95 / 5629 |
| Elephant Gambit (gambit) | `1. e4 e5 2. Nf3 d5 3. Nxe5 dxe4 4. Bc4 Qg5 *` | Elephant Gambit: Wasp Variation | `1. e4 e5 2. Nf3 d5 *` | C40 → [C40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L558) | 127 / 5620 |
| English Opening (opening) | `1. Nf3 d5 2. g3 Nf6 3. Bg2 e6 4. O-O Be7 5. c4 O-O 6. b3 c5 *` | English Opening: Agincourt Defense, Neo-Catalan Declined (former principal move order) | `1. c4 *` | A14 → [A10](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L281) | 78 / 5648 |
| Englund Gambit (gambit) | `1. d4 e5 2. dxe5 Nc6 3. Nf3 Bc5 *` | Englund Gambit: Felbecker Gambit | `1. d4 e5 *` | A40 → [A40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L504) | 129 / 5607 |
| Englund Gambit (opening) | `1. d4 e5 2. dxe5 Nc6 3. Nf3 Bc5 *` | Englund Gambit: Felbecker Gambit | `1. d4 e5 *` | A40 → [A40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L504) | 108 / 5635 |
| Evans Gambit (gambit) | `1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. b4 Bxb4 5. c3 Bf8 *` | Italian Game: Evans Gambit, Mayet Defense | `1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. b4 *` | C51 → [C51](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L851) | 113 / 5606 |
| Falkbeer Countergambit (gambit) | `1. e4 e5 2. f4 d5 3. Nf3 *` | King's Gambit Declined: Falkbeer Countergambit, Blackburne Attack | `1. e4 e5 2. f4 d5 *` | C31 → [C31](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L398) | 140 / 5609 |
| Four Knights Game (opening) | `1. e4 e5 2. Nf3 Nf6 3. Nc3 Nc6 4. Bb5 Nd4 5. Nxe5 Qe7 6. f4 *` | Four Knights Game: Spanish Variation, Rubinstein Variation (former principal move order) | `1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 *` | C48 → [C47](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L781) | 67 / 5655 |
| Franco-Hiva Gambit (gambit) | `1. e4 e6 2. d3 f5 *` | French Defense: King's Indian Attack, Franco-Hiva Gambit | `1. e4 e6 2. d4 f5 *` | C00 → [C00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L13) | 2368 / 1306 |
| French Defense (opening) | `1. e4 e6 2. d4 a6 3. Nf3 b5 4. Bd3 c5 5. c3 Bb7 6. O-O Nf6 *` | French Defense: St. George Defense, Traditional Line | `1. e4 e6 *` | C00 → [C00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L2) | 62 / 5626 |
| From's Gambit (gambit) | `1. f4 e5 2. fxe5 d6 3. exd6 Bxd6 4. Nf3 Nh6 5. d4 *` | Bird Opening: From's Gambit, Lipke Variation | `1. f4 e5 *` | A02 → [A02](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L164) | 121 / 5613 |
| Grünfeld Defense (opening) | `1. d4 d5 2. c4 c6 3. Nc3 Nf6 4. e3 g6 5. Nf3 Bg7 6. Bd3 O-O 7. O-O Bf5 *` | Grünfeld Defense: Flohr Defense | `1. d4 Nf6 2. c4 g6 3. Nc3 d5 *` | D94 → [D80](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L589) | 92 / 5653 |
| Göring Gambit (gambit) | `1. e4 e5 2. Nf3 Nc6 3. d4 exd4 4. c3 dxc3 5. Nxc3 Bb4 *` | Scotch Game: Göring Gambit, Main Line | `1. e4 e5 2. Nf3 Nc6 3. d4 exd4 4. c3 *` | C44 → [C44](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L727) | 131 / 5618 |
| Halloween Gambit (gambit) | `1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. Nxe5 Nxe5 5. d4 Ng6 6. e5 Ng8 7. Bc4 Bb4 8. Qf3 f5 *` | Four Knights Game: Halloween Gambit, Oldtimer Variation | `1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. Nxe5 *` | C47 → [C47](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L786) | 130 / 5614 |
| Hungarian Opening (opening) | `1. g3 Nc6 2. Nc3 d5 3. d4 e5 4. dxe5 d4 5. Ne4 f5 *` | Hungarian Opening: Asten Gambit | `1. g3 *` | A00 → [A00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L39) | 106 / 5639 |
| Italian Game (opening) | `1. e4 e5 2. Nf3 Nc6 3. d4 exd4 4. Bc4 Nf6 5. O-O Nxe4 6. Re1 d5 7. Nc3 *` | Italian Game: Scotch Gambit, Canal Variation | `1. e4 e5 2. Nf3 Nc6 3. Bc4 *` | C56 → [C50](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L830) | 65 / 5651 |
| Kieseritzky Gambit (gambit) | `1. e4 e5 2. f4 exf4 3. Nf3 g5 4. h4 g4 5. Ng5 h6 6. Nxf7 *` | King's Gambit Accepted: Kieseritzky Gambit, Cotter Gambit | `1. e4 e5 2. f4 exf4 3. Nf3 g5 4. h4 g4 5. Ne5 *` | C39 → [C39](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L536) | 1893 / 139 |
| King's Gambit (gambit) | `1. e4 e5 2. f4 exf4 3. Bc4 Qh4+ 4. Kf1 Ne7 5. Nc3 g5 6. d4 Bg7 *` | King's Gambit Accepted: Bishop's Gambit, Classical Defense | `1. e4 e5 2. f4 *` | C33 → [C30](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L366) | 111 / 5603 |
| King's Indian Attack (opening) | `1. e4 e6 2. d3 d5 3. Nd2 Nf6 4. Ngf3 c5 5. g3 Nc6 6. Bg2 Be7 7. O-O O-O 8. Re1 *` | King's Indian Attack: Sicilian Variation (former principal move order) | `1. Nf3 d5 2. g3 *` | A08 → [A07](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L246) | 83 / 5643 |
| King's Indian Defense (opening) | `1. d4 Nf6 2. c4 g6 3. Nf3 Bg7 4. g3 d6 5. Bg2 O-O 6. O-O c5 *` | King's Indian Defense: Fianchetto Variation, Yugoslav System | `1. d4 Nf6 2. c4 g6 3. Nc3 *` | E64 → [E61](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/e.tsv#L256) | 88 / 5634 |
| Latvian Gambit (gambit) | `1. e4 e5 2. Nf3 Nc6 3. d3 f5 4. exf5 *` | Latvian Gambit: Clam Gambit | `1. e4 e5 2. Nf3 f5 *` | C44 → [C40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L573) | 2460 / 128 |
| Lisitsyn Gambit (gambit) | `1. Nf3 f5 2. d3 Nf6 3. e4 *` | Zukertort Opening: Lisitsyn Gambit Deferred | `1. Nf3 f5 2. e4 *` | A04 → [A04](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L203) | 233 / 135 |
| London System (opening) | `1. d4 g6 2. Nf3 Bg7 3. Bf4 c5 4. c3 cxd4 5. cxd4 Qa5+ *` | Queen's Pawn Game: London System, Pterodactyl Variation | `1. d4 d5 2. Nf3 Nf6 3. Bf4 *` | D02 → [D02](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L93) | 97 / 5667 |
| Marshall Attack (gambit) | `1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 O-O 8. c3 d5 9. exd5 e4 *` | Ruy Lopez: Marshall Attack, Steiner Variation | `1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 O-O 8. c3 d5 *` | C89 → [C89](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L1211) | 125 / 5621 |
| Milner-Barry Gambit (gambit) | `1. e4 e6 2. d4 d5 3. e5 c5 4. c3 Nc6 5. Nf3 Qb6 6. Bd3 cxd4 7. O-O *` | French Defense: Advance Variation, Milner-Barry Gambit, Hector Variation | `1. e4 e6 2. d4 d5 3. e5 c5 4. c3 Nc6 5. Nf3 Qb6 6. Bd3 *` | C02 → [C02](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L61) | 118 / 5615 |
| Modern Defense (opening) | `1. d4 g6 2. c4 Bg7 3. Nc3 c5 4. d5 Bxc3+ 5. bxc3 f5 *` | Modern Defense: Beefeater Variation | `1. e4 g6 *` | A40 → [B06](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L187) | 73 / 5627 |
| Muzio Gambit (gambit) | `1. e4 e5 2. f4 exf4 3. Nf3 g5 4. Bc4 g4 5. O-O gxf3 6. Qxf3 Nc6 *` | King's Gambit Accepted: Muzio Gambit, Holloway Defense | `1. e4 e5 2. f4 exf4 3. Nf3 g5 4. Bc4 g4 5. O-O *` | C37 → [C37](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L508) | 138 / 5604 |
| Nimzo-Indian Defense (opening) | `1. d4 Nf6 2. c4 e6 3. Nc3 Bb4 4. Qc2 O-O 5. a3 Bxc3+ 6. Qxc3 b6 *` | Nimzo-Indian Defense: Classical Variation, Keres Defense | `1. d4 Nf6 2. c4 e6 3. Nc3 Bb4 *` | E32 → [E20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/e.tsv#L138) | 89 / 5628 |
| Nimzowitsch Defense (opening) | `1. e4 Nc6 2. Nc3 Nf6 3. d4 e5 *` | Nimzowitsch Defense: Breyer Variation | `1. e4 Nc6 *` | B00 → [B00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L18) | 76 / 5636 |
| Owen Defense (opening) | `1. e4 f6 2. d4 b6 3. c4 Bb7 *` | Owen Defense: Unicorn Variation | `1. e4 b6 *` | B00 → [B00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L61) | 77 / 5663 |
| Petrov's Defense (opening) | `1. e4 e5 2. Nf3 Nf6 3. Qe2 Nc6 4. d4 *` | Petrov's Defense: Moody Gambit | `1. e4 e5 2. Nf3 Nf6 *` | C42 → [C42](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L642) | 68 / 5632 |
| Philidor Defense (opening) | `1. e4 d6 2. d4 Nf6 3. Nc3 Nbd7 4. Nf3 e5 5. Bc4 Be7 6. dxe5 dxe5 7. Bxf7+ *` | Philidor Defense: Lion Variation, Delayed Bishop Sacrifice | `1. e4 e5 2. Nf3 d6 *` | C41 → [C41](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L598) | 71 / 5661 |
| Pirc Defense (opening) | `1. e4 d6 2. d4 Nf6 3. Nf3 *` | Pirc Defense: Roscher Gambit | `1. e4 d6 2. d4 Nf6 3. Nc3 g6 *` | B00 → [B07](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L240) | 72 / 5642 |
| Polish Opening (opening) | `1. Nf3 Nf6 2. b4 g6 3. Bb2 *` | Polish Opening: Zukertort System | `1. b4 *` | A05 → [A00](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L72) | 81 / 5652 |
| Ponziani Opening (opening) | `1. e4 e5 2. Nf3 Nc6 3. c3 d5 4. Qa4 Bd7 *` | Ponziani Opening: Caro Gambit | `1. e4 e5 2. Nf3 Nc6 3. c3 *` | C44 → [C44](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L706) | 105 / 5637 |
| Portuguese Gambit (gambit) | `1. e4 d5 2. exd5 Nf6 3. d4 Bg4 4. f3 Bf5 5. Bb5+ Nbd7 6. c4 *` | Scandinavian Defense: Portuguese Gambit, Jadoul Variation | `1. e4 d5 2. exd5 Nf6 3. d4 Bg4 *` | B01 → [B01](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L113) | 148 / 5610 |
| Pterodactyl Defense (opening) | `1. d4 g6 2. c4 Bg7 3. Nc3 c5 4. e3 *` | Pterodactyl Defense: Queen Pterodactyl, Quiet Line | `1. Nf3 c5 2. c4 g6 3. d4 Bg7 4. e4 Qa5+ 5. Nc3 d6 *` | A40 → [A42](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L559) | 1130 / 5669 |
| Queen's Gambit (gambit) | `1. d4 Nf6 2. c4 e6 3. Nf3 d5 4. e3 b6 5. Nc3 Bd6 6. cxd5 exd5 *` | Queen's Gambit Declined: Exchange Variation (former principal move order) | `1. d4 d5 2. c4 *` | D35 → [D06](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L138) | 2367 / 112 |
| Queen's Gambit Accepted (opening) | `1. d4 d5 2. c4 e6 3. Nf3 Nf6 4. Nc3 dxc4 5. Bg5 *` | Queen's Gambit Accepted | `1. d4 d5 2. c4 dxc4 *` | D24 → [D20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L229) | 85 / 5654 |
| Queen's Gambit Declined (opening) | `1. d4 Nf6 2. c4 e6 3. Nf3 d5 4. e3 b6 5. Nc3 Bd6 6. cxd5 exd5 *` | Queen's Gambit Declined: Exchange Variation (former principal move order) | `1. d4 d5 2. c4 e6 *` | D35 → [D30](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L292) | 84 / 5649 |
| Queen's Indian Defense (opening) | `1. d4 Nf6 2. c4 e6 3. Nf3 d5 4. e3 Be7 5. Nc3 O-O 6. b3 b6 *` | Queen's Indian Defense, with e3 | `1. d4 Nf6 2. c4 e6 3. Nf3 b6 *` | E14 → [E12](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/e.tsv#L65) | 90 / 5657 |
| Queen's Pawn Game (opening) | `1. Nf3 d5 2. g3 c6 3. Bg2 Nf6 4. O-O Bg4 5. d4 e6 *` | Queen's Pawn Game: Symmetrical Variation, Pseudo-Catalan (former principal move order) | `1. d4 *` | D02 → [A40](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L539) | 110 / 5656 |
| Rapport-Jobava System (opening) | `1. d4 d5 2. Nc3 e6 3. Bf4 *` | Rapport-Jobava System, with e6 | `1. d4 d5 2. Nc3 Nf6 3. Bf4 *` | D01 → [D01](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L74) | 1134 / 5670 |
| Ruy Lopez (opening) | `1. e4 e5 2. Nf3 Nc6 3. Bb5 g6 4. c3 a6 5. Ba4 d6 6. d4 Bd7 *` | Ruy Lopez: Morphy Defense, Modern Steinitz Defense, Fianchetto Variation | `1. e4 e5 2. Nf3 Nc6 3. Bb5 *` | C76 → [C60](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L1017) | 64 / 5622 |
| Réti Opening (opening) | `1. Nf3 Nf6 2. g3 d5 3. Bg2 c6 4. O-O Bf5 5. d3 h6 6. c4 e6 *` | Réti Opening: Anglo-Slav Variation, with g3 (former principal move order) | `1. Nf3 d5 2. c4 *` | A11 → [A09](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L272) | 79 / 5666 |
| Scandinavian Defense (opening) | `1. e4 d5 2. exd5 e5 3. dxe6 Bxe6 *` | Scandinavian Defense: Boehnke Gambit | `1. e4 d5 *` | B01 → [B01](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L85) | 75 / 5638 |
| Schliemann Defense (gambit) | `1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 f5 5. exf5 *` | Ruy Lopez: Morphy Defense, Schliemann Defense Deferred, Jaenisch Gambit Deferred | `1. e4 e5 2. Nf3 Nc6 3. Bb5 f5 *` | C70 → [C63](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L1043) | 137 / 5646 |
| Scotch Gambit (gambit) | `1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6 5. d4 exd4 6. O-O *` | Italian Game: Scotch Gambit, Walbrodt-Baird Gambit | `1. e4 e5 2. Nf3 Nc6 3. d4 exd4 4. Bc4 *` | C56 → [C44](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L737) | 115 / 5647 |
| Scotch Game (opening) | `1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. d4 exd4 5. e5 Ng4 *` | Scotch Game: Scotch Gambit, Kingside Variation | `1. e4 e5 2. Nf3 Nc6 3. d4 *` | C44 → [C44](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L722) | 66 / 5633 |
| Semi-Slav Defense (opening) | `1. d4 d5 2. Nf3 Nf6 3. c4 c6 4. Nc3 e6 5. e3 Ne4 6. Bd3 f5 *` | Semi-Slav Defense: Stonewall Defense | `1. d4 d5 2. c4 c6 3. Nf3 Nf6 4. Nc3 e6 *` | D45 → [D43](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L418) | 87 / 5665 |
| Sicilian Defense (opening) | `1. e4 c5 2. Nf3 Nf6 3. e5 Nd5 4. Nc3 e6 5. Nxd5 exd5 6. d4 Nc6 *` | Sicilian Defense: Nimzowitsch Variation, Main Line | `1. e4 c5 *` | B29 → [B20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L374) | 61 / 5623 |
| Slav Defense (opening) | `1. d4 d5 2. Nf3 Nf6 3. g3 c6 4. Bg2 Bg4 5. O-O Nbd7 6. c4 *` | Slav Defense: Modern Line (former principal move order) | `1. d4 d5 2. c4 c6 *` | D11 → [D10](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L177) | 86 / 5659 |
| Smith-Morra Gambit (gambit) | `1. e4 c5 2. Nf3 e6 3. d4 cxd4 4. c3 *` | Sicilian Defense: Smith-Morra Gambit Deferred | `1. e4 c5 2. d4 *` | B40 → [B21](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L414) | 1849 / 116 |
| Staunton Gambit (gambit) | `1. d4 f5 2. e4 fxe4 3. Nc3 Nf6 4. g4 *` | Dutch Defense: Staunton Gambit, Tartakower Variation | `1. d4 f5 2. e4 *` | A82 → [A82](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L779) | 120 / 5616 |
| Torre Attack (opening) | `1. d4 Nf6 2. Nf3 e6 3. Bg5 c5 4. e3 b6 5. d5 *` | Torre Attack: Classical Defense, Petrosian Gambit | `1. d4 d5 2. Nf3 Nf6 3. Bg5 *` | A46 → [D03](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L106) | 98 / 5644 |
| Trompowsky Attack (opening) | `1. d4 Nf6 2. Bg5 c5 3. d5 Qb6 4. Nc3 *` | Trompowsky Attack: Poisoned Pawn Variation | `1. d4 Nf6 2. Bg5 *` | A45 → [A45](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/a.tsv#L605) | 99 / 5640 |
| Vienna Gambit (gambit) | `1. e4 e5 2. f4 exf4 3. Nf3 Nc6 4. Nc3 g5 5. h4 g4 6. Ng5 h6 7. Nxf7 Kxf7 8. d4 *` | Vienna Gambit, with Max Lange Defense: Hamppe-Allgaier Gambit, Thorold Variation | `1. e4 e5 2. Nc3 Nf6 3. f4 *` | C25 → [C29](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L357) | 1804 / 132 |
| Vienna Game (opening) | `1. e4 e5 2. Nc3 Bb4 3. Qg4 Nf6 *` | Vienna Game: Zhuravlev Countergambit | `1. e4 e5 2. Nc3 *` | C25 → [C25](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/c.tsv#L320) | 69 / 5624 |
| Wing Gambit (gambit) | `1. e4 c5 2. Nf3 e6 3. b4 *` | Sicilian Defense: Wing Gambit Deferred | `1. e4 c5 2. b4 *` | B40 → [B20](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/b.tsv#L393) | 1792 / 117 |

## Pillsbury Attack and unresolved identities

Pillsbury Attack existed in DEV as opening 703 under Queen's Gambit with
no principal PGN or direct ECO code. The repair retains that opening ID,
sets the more specific Queen's Gambit Declined parent when the stored
parent is still Queen's Gambit, and adds the D55 principal with the pinned
source move order.

```pgn
1. d4 Nf6 2. c4 e6 3. Nf3 b6 4. Nc3 d5 5. cxd5 exd5 6. Bg5 Be7
7. e3 O-O 8. Bd3 Bb7 9. Ne5 *
```

[Lichess D55 Pillsbury source](https://github.com/lichess-org/chess-openings/blob/3ba6b20d31b2e6125cb0e6a2e792f400717d9d39/d.tsv#L512)

The misspelled `Scandanavian Defence` row has no catalogue key or PGN in
DEV. Any consolidation would need an explicit identity decision. The two
`ZZ_UI_BUGHUNT` subjects are acceptance fixtures without principal lines.
The pinned source and its family names also leave ambiguous namesakes and
some extra ECO memberships. The source comparison records where those
classifications lack a unique supported match.

## Follow-up validation

The portable installation passes the deterministic seed rendering check.
The regression test replays all 4,634 portable PGNs and verifies every
parent edge against the actual move histories. The Oracle rollback-only
acceptance covers creation, shortening and promotion of existing lines,
nested children, commentary and extra ECO preservation, conflicts and
repeat execution. All 78 reviewed roots passed the DEV rehearsal across
the original batch and the targeted Lisitsyn rerun. The targeted check
preserved variation IDs 135 and 233. Pillsbury was rehearsed twice and
preserved opening ID 703 and the same principal variation within the
transaction.

An isolated full Oracle installation and authenticated browser rendering
remain unverified. The approved database and viewer tests exercise the
existing schema and viewer contracts.

The managed DEV update committed both follow-up changesets on 28 November
2026. Its log is in deployment directory `20261128_000117`. The update
inserted 69 preserved named branches and Pillsbury principal variation 5672,
revised 69 roots in place and switched the roles of 9 existing root/child
pairs. The checked 1,466 existing parent-edge changes match the portable
snapshot.

Oracle matched the PGN, line kind and branch topology for all 4,634 seed
variations. It matched 4,535 through catalogue keys and another 99 by unique
owner, exact name and PGN because those rows lack portable keys in DEV.
Of the 99, 79 are among the moved children. Every reviewed principal and
retained line carried its expected ECO. The seed comparison reported no
PGN or topology differences. Replaying both SQL changesets preserved the
row counts and versions. The installed APEX report still returned four
Tennison lines, and the existing video association remained.

All 108 focused tests passed. The broader Chess suite recorded 278 passing
tests and 18 failures in existing APEX export checks.
