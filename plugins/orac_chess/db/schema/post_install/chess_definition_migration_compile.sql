--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Verify the private definition writer before data corrections.
-- Purpose: Fail deployment on a missing or invalid package or body.
-- Usage: Managed Chess plugin deployment after the private package body.

--changeset clive:orac_chess_definition_migration_recompile_2026_12_04 context:plugin,prod labels:plugin stripComments:false runAlways:true
-- Revalidate the body after replacement of the catalogue API it calls.
alter package orac_chess.chess_definition_migration_api compile body reuse settings;
--rollback empty

--changeset clive:orac_chess_definition_migration_compile context:plugin,prod labels:plugin stripComments:false runAlways:true endDelimiter:/
declare
  l_count number;
begin
  select count(*) into l_count from user_objects
  where object_name='CHESS_DEFINITION_MIGRATION_API'
    and object_type in ('PACKAGE','PACKAGE BODY') and status='VALID';
  if l_count<>2 then
    raise_application_error(-20020,'Private definition migration compilation failed; inspect USER_ERRORS.');
  end if;
end;
/
--rollback empty

--changeset clive:orac_chess_compile_optional_local_dependants_2026_12_04 context:plugin,prod labels:plugin stripComments:false runAlways:true endDelimiter:/
-- Earlier deployment steps can invalidate these optional local dependants.
-- The final managed validity check still applies to every schema object.
begin
  for dependant in (
    select object_name
      from user_objects
     where status = 'INVALID'
       and ((object_name = 'CHESS_MLE_GAME_METADATA' and object_type = 'FUNCTION')
         or (object_name = 'CHESS_SYNC_WORKER' and object_type = 'PACKAGE BODY'))
  ) loop
    case dependant.object_name
      when 'CHESS_MLE_GAME_METADATA' then
        execute immediate 'alter function orac_chess.chess_mle_game_metadata compile reuse settings';
      when 'CHESS_SYNC_WORKER' then
        execute immediate 'alter package orac_chess.chess_sync_worker compile body reuse settings';
    end case;
  end loop;
end;
/
--rollback empty
