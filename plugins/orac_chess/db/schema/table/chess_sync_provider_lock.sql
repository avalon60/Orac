--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_table_chess_sync_provider_lock context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_total number;
  l_exact number;
begin
  select count(*) into l_existing from user_tables where table_name='CHESS_SYNC_PROVIDER_LOCK';
  if l_existing=0 then
    execute immediate q'~create table orac_chess.chess_sync_provider_lock (
  lock_id number not null
)~';
  else
    select count(*) into l_total from user_tab_cols where table_name='CHESS_SYNC_PROVIDER_LOCK' and hidden_column='NO';
    select count(*) into l_exact from user_tab_cols
     where table_name='CHESS_SYNC_PROVIDER_LOCK' and hidden_column='NO' and (
    (column_name='LOCK_ID'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    );
    if l_total<>1 or l_exact<>1 then
      raise_application_error(-20180,'Existing CHESS_SYNC_PROVIDER_LOCK has an unexpected column definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
