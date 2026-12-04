-- Author: Clive Bostock
-- Date: 04-Dec-2026
-- Purpose: Apply one explicit reviewed offering side after a blocked upgrade.
-- Usage: Set gambit_id, expected_version and gambit_side SQLcl binds, then
--        run @db/recovery/assign_gambit_side.sql and review before committing.
declare
  l_id number := :gambit_id;
  l_side varchar2(32767) := :gambit_side;
  l_gambit orac_chess.chess_gambit_v%rowtype;
  l_next number;
begin
  if l_id is null or :expected_version is null or l_side is null then
    raise_application_error(-20015,'Supply a reviewed gambit ID, row version and side.');
  end if;
  if l_side not in ('W','B') then
    raise_application_error(-20014,'Invalid gambit offering side.');
  end if;
  select gambit_id, name, description, strategy, row_version, gambit_side
    into l_gambit
    from orac_chess.chess_gambit_v
    where gambit_id = l_id;
  if l_gambit.gambit_side = l_side then
    return;
  elsif l_gambit.gambit_side is not null then
    raise_application_error(-20014,'Gambit already has a different offering side.');
  end if;
  orac_chess.chess_admin_api.save_gambit(l_id, :expected_version, l_gambit.name,
    l_gambit.description, l_gambit.strategy, l_side, l_next);
end;
/
