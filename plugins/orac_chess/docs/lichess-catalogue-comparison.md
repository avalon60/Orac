# Lichess catalogue comparison

The pinned Lichess dataset contains **3,865 source occurrences**. The comparison found **12 proposed catalogue additions**.

See the [machine-readable report](lichess-catalogue-comparison.json) for every TSV locator, reviewed owner context, move sequence, terminal position and relationship finding.

## Inputs

- Lichess revision `3ba6b20d31b2e6125cb0e6a2e792f400717d9d39`
- [Portable baseline](../seed/current.json) SHA-256 `21cd65cd7973ed4ea850a7644e9347064e4d241d020701de3fd3ffbca0fac965`
- Baseline semantic catalogue revision `79124e22d671f2a0ce3b94beb96905af0c8e053a6a958437f8cf42cb83fd32f2`
- 3,177 distinct source names and 4,637 frozen owner and concept groups

| Baseline records | Count |
| --- | ---: |
| Concepts | 53 |
| Content sources | 34 |
| ECO codes | 500 |
| Gambits | 613 |
| Openings | 131 |
| Variations | 4,634 |
| Videos | 77 |

| Occurrence classification | Count |
| --- | ---: |
| Represented | 3,158 |
| New | 12 |
| Ambiguous | 1 |
| Unsupported | 694 |
| Invalid | 0 |

| Reason | Occurrences |
| --- | ---: |
| Exact named or reviewed identity and UCI history | 3,158 |
| Occupied identity with a different stored UCI history | 609 |
| Bare family history lacks a distinct branch name | 70 |
| Distinct named variation with verified owner and parent | 12 |
| Exact UCI history under a different stored identity | 10 |
| Bare family history is a strict prefix of the owner main line | 4 |
| Named history is a strict prefix of the owner main line | 1 |
| Reviewed mapping deferred because the source line does not establish the family | 1 |

## Matching evidence

Reviewed owner and concept contexts come from the frozen release. The portable snapshot provides the current names, aliases, lines and relationships. A represented occurrence requires the same coordinate move sequence (UCI) and a reviewed identity under that owner. An exact history under a different identity is recorded as unsupported because creating a second named record requires a taxonomy decision. A strict main-line prefix establishes history coverage without a separate suitable branch under the frozen catalogue's rules. Alternate histories with an occupied name or no distinct branch name are deferred. Normalised terminal positions and Encyclopaedia of Chess Openings (ECO) links are supporting evidence.

- `b.tsv:17` Lion Defense: Lion's Jaw (B00). `1. e4 d6 2. d4 Nf6 3. f3`. Unresolved broad Lion Defense / Black Lion mapping: insufficient compatible root moves.

### Exact histories with different stored identities

- `a.tsv:234` Nimzo-Larsen Attack: Norfolk Gambit (A06) matches Larsen's Opening Main Line.
- `a.tsv:265` King's Indian Attack: Sicilian Variation (A08) matches King's Indian Attack: Sicilian Variation (former principal move order).
- `a.tsv:312` Réti Opening: Anglo-Slav Variation, with g3 (A11) matches Réti Opening: Anglo-Slav Variation, with g3 (former principal move order).
- `a.tsv:353` English Opening: Agincourt Defense, Neo-Catalan Declined (A14) matches English Opening: Agincourt Defense, Neo-Catalan Declined (former principal move order).
- `c.tsv:696` King's Knight Opening: Konstantinopolsky (C44) matches Konstantinopolsky.
- `c.tsv:807` Four Knights Game: Spanish Variation, Rubinstein Variation (C48) matches Four Knights Game: Spanish Variation, Rubinstein Variation (former principal move order).
- `d.tsv:103` Queen's Pawn Game: Symmetrical Variation, Pseudo-Catalan (D02) matches Queen's Pawn Game: Symmetrical Variation, Pseudo-Catalan (former principal move order).
- `d.tsv:191` Slav Defense: Modern Line (D11) matches Slav Defense: Modern Line (former principal move order).
- `d.tsv:360` Queen's Gambit Declined: Exchange Variation (D35) matches Queen's Gambit Declined: Exchange Variation (former principal move order).
- `e.tsv:19` Catalan Opening: Closed (E06) matches Catalan Opening: Closed (former principal move order).

### Relationship differences on existing records

These observations require separate review because they concern existing catalogue records.

- 68 owner ECO links

## Expected database additions

| Record or relationship | Count |
| --- | ---: |
| Openings | 0 |
| Gambits | 0 |
| Variations | 12 |
| Variation owner links | 12 |
| Variation parent links | 12 |
| Variation ECO links | 12 |
| Opening gambit links | 0 |
| Updates to existing records | 0 |

### Proposed catalogue records

- Sicilian Defense: Nimzowitsch Variation, Advance Variation (variation) under `opening_5a8394cf470541b9fe43ace4bc6298cf` with parent `opening_5a8394cf470541b9fe43ace4bc6298cf__main` and ECO B29.
- Nimzo-Indian Defense: Classical Variation (variation) under `opening_063031b05f7e4b8d81c1f44aae27f1da` with parent `opening_063031b05f7e4b8d81c1f44aae27f1da__main` and ECO E32.
- French Defense: Normal Variation (variation) under `opening_32f5ca443c535f05234678bbad6edbd9` with parent `opening_32f5ca443c535f05234678bbad6edbd9__main` and ECO C00.
- Ruy Lopez: Fianchetto Defense (variation) under `opening_44f8cc40e5e23f3b300788acde31243f` with parent `opening_44f8cc40e5e23f3b300788acde31243f__main` and ECO C60.
- Caro-Kann Defense: Endgame Offer (variation) under `opening_80e755c6b8045bfb82dea0f99c0dd523` with parent `opening_80e755c6b8045bfb82dea0f99c0dd523__main` and ECO B10.
- Torre Attack: Classical Defense (variation) under `opening_4819c6733c29ca5f957624654e34a39e` with parent `opening_4819c6733c29ca5f957624654e34a39e__main` and ECO A46.
- King's Indian Defense: Fianchetto Variation (variation) under `opening_b1b888f99f77f2251e797e6e15ee67c0` with parent `opening_b1b888f99f77f2251e797e6e15ee67c0__main` and ECO E60.
- Alekhine Defense: Normal Variation (variation) under `opening_fc9e776db52debc6bb76289931fb3fbb` with parent `opening_fc9e776db52debc6bb76289931fb3fbb__main` and ECO B02.
- French Defense: St. George Defense (variation) under `opening_32f5ca443c535f05234678bbad6edbd9` with parent `opening_32f5ca443c535f05234678bbad6edbd9__main` and ECO C00.
- Dutch Defense: Fianchetto Attack (variation) under `opening_06fbb95ea5254a14bcfb448a3703bf11` with parent `opening_06fbb95ea5254a14bcfb448a3703bf11__main` and ECO A81.
- King's Knight Opening: Normal Variation (variation) under `opening_f039ebfa9b8196ef0967194c52d92fa8` with parent `opening_f039ebfa9b8196ef0967194c52d92fa8__main` and ECO C44.
- Sicilian Defense: Nimzowitsch Variation (variation) under `opening_5a8394cf470541b9fe43ace4bc6298cf` with parent `opening_5a8394cf470541b9fe43ace4bc6298cf__main` and ECO B29.

## Regenerate and verify

Run from the repository root with Python and Node.js available.

```bash
python3 plugins/orac_chess/tools/compare_lichess_catalogue.py --check
```

Omit `--check` to reconstruct the Markdown and JSON reports after a reviewed input change or to recover missing reports. A hash, revision or coverage mismatch stops the comparison before report generation. Restore the matching pinned inputs, or review the intended input change, and repeat the check. The commands read repository files and require no database connection.

This comparison covers standard starting-position histories in the portable snapshot and the pinned source revision. Current live data and historical ECO assignments require independent evidence.
