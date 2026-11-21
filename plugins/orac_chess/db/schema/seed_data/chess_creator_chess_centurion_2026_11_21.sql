--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 21-Nov-2026
-- Description: Correct the Chess Centurion creator identity without replacing videos.
-- Purpose: Preserve live metadata and associations while updating the exact old creator.
-- Usage: Final plugin controller correction after all current seed processing.

--changeset clive:orac_chess_creator_chess_centurion_2026_11_21 context:plugin,prod labels:plugin stripComments:false endDelimiter:/
declare
  l_old orac_chess.chess_content_source%rowtype;
  l_new orac_chess.chess_content_source%rowtype;
  l_old_found boolean := false;
  l_new_found boolean := false;
begin
  orac_chess.chess_validation_api.lock_control;
  -- The singleton coordinates with administration APIs; lock both identities in order.
  for r in (
    select creator from orac_chess.chess_content_source
    where creator in ('ChessCenturion','Chess Centurion') order by creator for update
  ) loop
    if r.creator='ChessCenturion'
    then
      select * into l_old from orac_chess.chess_content_source where creator=r.creator;
      l_old_found := true;
    else
      select * into l_new from orac_chess.chess_content_source where creator=r.creator;
      l_new_found := true;
    end if;
  end loop;
  if not l_old_found
  then
    return;
  end if;
  if l_new_found
  then
    if (l_old.author is null and l_new.author is not null)
      or (l_old.author is not null and l_new.author is null)
      or l_old.author<>l_new.author
      or (l_old.notes is null and l_new.notes is not null)
      or (l_old.notes is not null and l_new.notes is null)
      or dbms_lob.compare(l_old.notes,l_new.notes)<>0
    then
      raise_application_error(-20014,'Chess Centurion correction stopped: existing content sources have conflicting author or notes.');
    end if;
  else
    insert into orac_chess.chess_content_source
      (creator,author,notes,created_on,updated_on,row_version)
    values ('Chess Centurion',l_old.author,l_old.notes,l_old.created_on,systimestamp,l_old.row_version+1);
  end if;
  -- Keep the immediate foreign key enabled by creating/reusing the parent first.
  update orac_chess.chess_video
  set creator='Chess Centurion',updated_on=systimestamp,row_version=row_version+1
  where creator='ChessCenturion';
  delete from orac_chess.chess_content_source where creator='ChessCenturion';
end;
/
-- Retain the corrected identity on rollback; reversing it could overwrite later edits.
--rollback select 1 from dual;
