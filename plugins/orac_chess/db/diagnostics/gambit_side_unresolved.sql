-- Author: Clive Bostock
-- Date: 04-Dec-2026
-- Purpose: Identify gambits requiring a reviewed offering-side assignment.
-- Usage: Run @db/diagnostics/gambit_side_unresolved.sql in SQLcl with Chess view access.
select g.gambit_id, g.row_version, g.name, v.variation_id, v.name as line_name, v.pgn
from orac_chess.chess_gambit_v g
left join orac_chess.chess_variation_v v
  on v.gambit_id = g.gambit_id and v.parent_variation_id is null
where g.gambit_side is null
order by g.name, g.gambit_id, v.name, v.variation_id;
