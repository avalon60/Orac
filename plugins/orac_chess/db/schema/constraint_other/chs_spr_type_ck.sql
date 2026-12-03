--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_chs_spr_type_ck context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_exact number;
begin
  select count(*) into l_existing from user_constraints where constraint_name='CHS_SPR_TYPE_CK';
  if l_existing=0 then
    execute immediate q'~alter table orac_chess.chess_sync_preferences add constraint chs_spr_type_ck check (rapid in ('Y','N') and blitz in ('Y','N') and bullet in ('Y','N') and daily in ('Y','N'))~';
  else
    select count(*) into l_exact from user_constraints c
     where constraint_name='CHS_SPR_TYPE_CK' and table_name='CHESS_SYNC_PREFERENCES'
     and constraint_type='C'
     and status='ENABLED'
     and validated='VALIDATED'
     and deferrable='NOT DEFERRABLE'
     and deferred='IMMEDIATE'
     and regexp_replace(upper(search_condition_vc),'[[:space:]"]')='RAPIDIN(''Y'',''N'')ANDBLITZIN(''Y'',''N'')ANDBULLETIN(''Y'',''N'')ANDDAILYIN(''Y'',''N'')'
     and instr(search_condition_vc,'''Y''')>0
     and instr(search_condition_vc,'''N''')>0
     and instr(search_condition_vc,'''Y''')>0
     and instr(search_condition_vc,'''N''')>0
     and instr(search_condition_vc,'''Y''')>0
     and instr(search_condition_vc,'''N''')>0
     and instr(search_condition_vc,'''Y''')>0
     and instr(search_condition_vc,'''N''')>0;
    if l_exact<>1 then
      raise_application_error(-20180,'Existing constraint CHS_SPR_TYPE_CK has an unexpected definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
