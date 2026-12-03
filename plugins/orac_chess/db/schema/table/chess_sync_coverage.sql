--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_table_chess_sync_coverage context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_total number;
  l_exact number;
begin
  select count(*) into l_existing from user_tables where table_name='CHESS_SYNC_COVERAGE';
  if l_existing=0 then
    execute immediate q'~create table orac_chess.chess_sync_coverage (
  owner_name varchar2(255 char) not null,
  account_key varchar2(80 char) not null,
  archive_month char(7 byte) not null,
  time_class varchar2(5 char) not null,
  etag varchar2(1024 char),
  last_modified varchar2(128 char),
  fresh_until timestamp with time zone
)~';
  else
    select count(*) into l_total from user_tab_cols where table_name='CHESS_SYNC_COVERAGE' and hidden_column='NO';
    select count(*) into l_exact from user_tab_cols
     where table_name='CHESS_SYNC_COVERAGE' and hidden_column='NO' and (
    (column_name='OWNER_NAME'
      and data_type='VARCHAR2'
      and char_length=255
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='ACCOUNT_KEY'
      and data_type='VARCHAR2'
      and char_length=80
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='ARCHIVE_MONTH'
      and data_type='CHAR'
      and char_length=7
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='TIME_CLASS'
      and data_type='VARCHAR2'
      and char_length=5
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='ETAG'
      and data_type='VARCHAR2'
      and char_length=1024
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='LAST_MODIFIED'
      and data_type='VARCHAR2'
      and char_length=128
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='FRESH_UNTIL'
      and data_type='TIMESTAMP(6) WITH TIME ZONE'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    );
    if l_total<>7 or l_exact<>7 then
      raise_application_error(-20180,'Existing CHESS_SYNC_COVERAGE has an unexpected column definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
