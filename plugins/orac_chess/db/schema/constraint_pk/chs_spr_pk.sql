--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_chs_spr_pk context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_exact number;
begin
  select count(*) into l_existing from user_constraints where constraint_name='CHS_SPR_PK';
  if l_existing=0 then
    execute immediate q'~alter table orac_chess.chess_sync_preferences add constraint chs_spr_pk primary key (preference_id)~';
  else
    select count(*) into l_exact from user_constraints c
     where constraint_name='CHS_SPR_PK' and table_name='CHESS_SYNC_PREFERENCES'
     and constraint_type='P'
     and status='ENABLED'
     and validated='VALIDATED'
     and deferrable='NOT DEFERRABLE'
     and deferred='IMMEDIATE'
     and (select listagg(column_name,',') within group (order by position) from user_cons_columns where constraint_name='CHS_SPR_PK')='PREFERENCE_ID';
    if l_exact<>1 then
      raise_application_error(-20180,'Existing constraint CHS_SPR_PK has an unexpected definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
