--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_chs_srn_state_ck context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_exact number;
begin
  select count(*) into l_existing from user_constraints where constraint_name='CHS_SRN_STATE_CK';
  if l_existing=0 then
    execute immediate q'~alter table orac_chess.chess_sync_run add constraint chs_srn_state_ck check (state in ('QUEUED','DISPATCHING','SUBMITTED','RUNNING','SUCCEEDED','PARTIAL','FAILED'))~';
  else
    select count(*) into l_exact from user_constraints c
     where constraint_name='CHS_SRN_STATE_CK' and table_name='CHESS_SYNC_RUN'
     and constraint_type='C'
     and status='ENABLED'
     and validated='VALIDATED'
     and deferrable='NOT DEFERRABLE'
     and deferred='IMMEDIATE'
     and regexp_replace(upper(search_condition_vc),'[[:space:]"]')='STATEIN(''QUEUED'',''DISPATCHING'',''SUBMITTED'',''RUNNING'',''SUCCEEDED'',''PARTIAL'',''FAILED'')'
     and instr(search_condition_vc,'''QUEUED''')>0
     and instr(search_condition_vc,'''DISPATCHING''')>0
     and instr(search_condition_vc,'''SUBMITTED''')>0
     and instr(search_condition_vc,'''RUNNING''')>0
     and instr(search_condition_vc,'''SUCCEEDED''')>0
     and instr(search_condition_vc,'''PARTIAL''')>0
     and instr(search_condition_vc,'''FAILED''')>0;
    if l_exact<>1 then
      raise_application_error(-20180,'Existing constraint CHS_SRN_STATE_CK has an unexpected definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
