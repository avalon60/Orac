--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install Chess.com synchronisation through the managed Chess plugin.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_request_owner context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace function orac_chess.chess_request_owner return varchar2 authid definer is
  l_owner varchar2(255 char);
  l_workspace number;
begin
  if sys_context('APEX$SESSION', 'APP_ID') = '10030'
     and sys_context('APEX$SESSION', 'APP_SESSION') is not null
     and apex_authentication.is_authenticated then
    l_workspace := apex_util.find_security_group_id(p_workspace => 'ORAC');
    if l_workspace is not null and sys_context('APEX$SESSION','WORKSPACE_ID') = to_char(l_workspace) then
      l_owner := upper(trim(sys_context('APEX$SESSION', 'APP_USER')));
    end if;
  end if;
  return l_owner;
end chess_request_owner;
/
--rollback select 1 from dual;
