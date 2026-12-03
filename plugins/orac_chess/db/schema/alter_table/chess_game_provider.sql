--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install Chess.com synchronisation through the managed Chess plugin.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_game_provider context:plugin,prod labels:plugin endDelimiter:/
declare
  l_total number;
  l_exact number;
begin
  select count(*), count(case when data_type='VARCHAR2' and char_used='C'
    and nullable='Y' and virtual_column='NO' and hidden_column='NO' and identity_column='NO'
    and data_default_vc is null
    and ((column_name='IMPORT_OWNER' and char_length=255)
      or (column_name='PROVIDER_KEY' and char_length=80)) then 1 end)
    into l_total,l_exact from user_tab_cols
   where table_name='CHESS_GAME' and column_name in ('IMPORT_OWNER','PROVIDER_KEY');
  if l_total=0 then
    execute immediate q'~alter table orac_chess.chess_game add (
  import_owner varchar2(255 char),
  provider_key varchar2(80 char)
)~';
  elsif l_exact<>2 then
    raise_application_error(-20180,'CHESS_GAME has incomplete or unexpected provider columns.');
  end if;
end;
/
--rollback select 1 from dual;
