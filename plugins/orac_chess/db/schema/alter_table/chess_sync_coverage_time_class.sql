--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Fit all supported Chess.com time classes in durable archive coverage.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_coverage_time_class context:plugin,prod labels:plugin endDelimiter:/
declare
  l_length user_tab_cols.char_length%type;
begin
  select char_length into l_length
    from user_tab_cols
   where table_name='CHESS_SYNC_COVERAGE' and column_name='TIME_CLASS'
     and data_type='VARCHAR2' and char_used='C' and nullable='N'
     and virtual_column='NO' and hidden_column='NO' and identity_column='NO'
     and data_default_vc is null;
  case l_length
    when 5 then
      execute immediate 'alter table orac_chess.chess_sync_coverage modify (time_class varchar2(6 char))';
    when 6 then null;
    else
      raise_application_error(-20180,'CHESS_SYNC_COVERAGE.TIME_CLASS has an unexpected length.');
  end case;
exception
  when no_data_found then
    raise_application_error(-20180,'CHESS_SYNC_COVERAGE.TIME_CLASS has an unexpected definition.');
end;
/
--rollback select 1 from dual;
