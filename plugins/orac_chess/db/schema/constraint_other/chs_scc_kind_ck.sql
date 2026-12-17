--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_chs_scc_kind_ck context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_exact number;
begin
  select count(*) into l_existing from user_constraints where constraint_name='CHS_SCC_KIND_CK';
  if l_existing=0 then
    execute immediate q'~alter table orac_chess.chess_sync_cache add constraint chs_scc_kind_ck check (cache_kind in ('PROFILE','INDEX'))~';
  else
    select count(*) into l_exact from user_constraints c
     where constraint_name='CHS_SCC_KIND_CK' and table_name='CHESS_SYNC_CACHE'
     and constraint_type='C'
     and status='ENABLED'
     and validated='VALIDATED'
     and deferrable='NOT DEFERRABLE'
     and deferred='IMMEDIATE'
     and regexp_replace(upper(search_condition_vc),'[[:space:]"]')='CACHE_KINDIN(''PROFILE'',''INDEX'')'
     and instr(search_condition_vc,'''PROFILE''')>0
     and instr(search_condition_vc,'''INDEX''')>0;
    if l_exact<>1 then
      raise_application_error(-20180,'Existing constraint CHS_SCC_KIND_CK has an unexpected definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
