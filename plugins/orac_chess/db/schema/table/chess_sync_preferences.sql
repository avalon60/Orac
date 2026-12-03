--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_table_chess_sync_preferences context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_total number;
  l_exact number;
begin
  select count(*) into l_existing from user_tables where table_name='CHESS_SYNC_PREFERENCES';
  if l_existing=0 then
    execute immediate q'~create table orac_chess.chess_sync_preferences (
  preference_id number generated always as identity not null,
  owner_name varchar2(255 char) not null,
  username varchar2(25 char),
  rapid char(1 byte) default 'Y' not null,
  blitz char(1 byte) default 'Y' not null,
  bullet char(1 byte) default 'Y' not null,
  daily char(1 byte) default 'Y' not null,
  account_key varchar2(80 char),
  provider_id number,
  canonical_name varchar2(25 char),
  display_name varchar2(300 char),
  profile_url varchar2(2048 char),
  row_version number default 1 not null,
  created_at timestamp with time zone default systimestamp not null,
  created_by varchar2(255 char) not null,
  updated_at timestamp with time zone default systimestamp not null,
  updated_by varchar2(255 char) not null
)~';
  else
    select count(*) into l_total from user_tab_cols where table_name='CHESS_SYNC_PREFERENCES' and hidden_column='NO';
    select count(*) into l_exact from user_tab_cols
     where table_name='CHESS_SYNC_PREFERENCES' and hidden_column='NO' and (
    (column_name='PREFERENCE_ID'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='YES'
      and virtual_column='NO'
      and exists (select 1 from user_tab_identity_cols where table_name='CHESS_SYNC_PREFERENCES' and column_name='PREFERENCE_ID' and generation_type='ALWAYS'))
    or (column_name='OWNER_NAME'
      and data_type='VARCHAR2'
      and char_length=255
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='USERNAME'
      and data_type='VARCHAR2'
      and char_length=25
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='RAPID'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and trim(data_default_vc)='''Y''')
    or (column_name='BLITZ'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and trim(data_default_vc)='''Y''')
    or (column_name='BULLET'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and trim(data_default_vc)='''Y''')
    or (column_name='DAILY'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and trim(data_default_vc)='''Y''')
    or (column_name='ACCOUNT_KEY'
      and data_type='VARCHAR2'
      and char_length=80
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='PROVIDER_ID'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='CANONICAL_NAME'
      and data_type='VARCHAR2'
      and char_length=25
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='DISPLAY_NAME'
      and data_type='VARCHAR2'
      and char_length=300
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='PROFILE_URL'
      and data_type='VARCHAR2'
      and char_length=2048
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='ROW_VERSION'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='1')
    or (column_name='CREATED_AT'
      and data_type='TIMESTAMP(6) WITH TIME ZONE'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='SYSTIMESTAMP')
    or (column_name='CREATED_BY'
      and data_type='VARCHAR2'
      and char_length=255
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='UPDATED_AT'
      and data_type='TIMESTAMP(6) WITH TIME ZONE'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='SYSTIMESTAMP')
    or (column_name='UPDATED_BY'
      and data_type='VARCHAR2'
      and char_length=255
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    );
    if l_total<>17 or l_exact<>17 then
      raise_application_error(-20180,'Existing CHESS_SYNC_PREFERENCES has an unexpected column definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
