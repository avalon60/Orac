--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store the archive index size and current archive ordinal for active Chess.com runs.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_run_archive_progress context:plugin,prod labels:plugin endDelimiter:/
declare
  l_columns varchar2(100);
  procedure check_column(p_column varchar2) is
    l_exists number;
    l_valid number;
  begin
    select count(*),
           count(case when data_type='NUMBER' and data_precision is null and data_scale is null
                        and nullable='Y' and virtual_column='NO' and hidden_column='NO'
                        and identity_column='NO' and data_default_vc is null then 1 end)
      into l_exists,l_valid
      from user_tab_cols
     where table_name='CHESS_SYNC_RUN' and column_name=p_column;
    if l_exists=0 then
      l_columns := l_columns||case when l_columns is not null then ', ' end||p_column||' number';
    elsif l_valid<>1 then
      raise_application_error(-20180,'CHESS_SYNC_RUN.'||p_column||' has an unexpected definition.');
    end if;
  end;
begin
  check_column('ARCHIVE_TOTAL');
  check_column('ARCHIVE_POSITION');
  if l_columns is not null then
    execute immediate 'alter table orac_chess.chess_sync_run add ('||l_columns||')';
  end if;
end;
/
-- Keep nullable progress metadata through application rollback so persisted runs remain available.
--rollback select 1 from dual;
