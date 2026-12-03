-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Restore the managed Chess.com transport after DEV fixture use.
-- Usage: Approved DEV acceptance as ORAC_CHESS. @restore_transport.sql
-- Codex-assisted generated/modified.
whenever sqlerror exit failure rollback
set define off
set sqlblanklines on
declare
  l_active number;
begin
  if sys_context('USERENV','SESSION_USER') <> 'ORAC_CHESS'
     or sys_context('USERENV','CON_NAME') <> 'FREEPDB1' then
    raise_application_error(-20998,'Wrong fixture target.');
  end if;
  select count(*) into l_active from chess_sync_run where active_owner is not null;
  if l_active<>0 then raise_application_error(-20998,'Drain fixture jobs before restoring the transport.'); end if;
end;
/
@@../../schema/package_body/chess_sync_http.sql
declare
  l_valid number;
begin
  select count(*) into l_valid from user_objects where object_name='CHESS_SYNC_HTTP'
    and object_type='PACKAGE BODY' and status='VALID';
  if l_valid<>1 then raise_application_error(-20998,'Production Chess.com transport did not compile.'); end if;
end;
/
drop table if exists chess_sync_fixture_calls purge;
drop table if exists chess_sync_fixture_control purge;
