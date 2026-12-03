--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_chs_srm_run_fk context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_exact number;
begin
  select count(*) into l_existing from user_constraints where constraint_name='CHS_SRM_RUN_FK';
  if l_existing=0 then
    execute immediate q'~alter table orac_chess.chess_sync_run_month add constraint chs_srm_run_fk foreign key (run_id) references orac_chess.chess_sync_run(run_id)~';
  else
    select count(*) into l_exact from user_constraints c
     where constraint_name='CHS_SRM_RUN_FK' and table_name='CHESS_SYNC_RUN_MONTH'
     and constraint_type='R'
     and status='ENABLED'
     and validated='VALIDATED'
     and deferrable='NOT DEFERRABLE'
     and deferred='IMMEDIATE'
     and (select listagg(column_name,',') within group (order by position) from user_cons_columns where constraint_name='CHS_SRM_RUN_FK')='RUN_ID'
     and r_owner='ORAC_CHESS'
     and delete_rule='NO ACTION'
     and exists (select 1 from user_constraints ref where ref.constraint_name=c.r_constraint_name and ref.table_name='CHESS_SYNC_RUN' and ref.constraint_type='P' and (select listagg(column_name,',') within group (order by position) from user_cons_columns where constraint_name=ref.constraint_name)='RUN_ID');
    if l_exact<>1 then
      raise_application_error(-20180,'Existing constraint CHS_SRM_RUN_FK has an unexpected definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
