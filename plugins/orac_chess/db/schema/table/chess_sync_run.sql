--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Store durable private Chess.com synchronisation state.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_table_chess_sync_run context:plugin,prod labels:plugin endDelimiter:/
declare
  l_existing number;
  l_total number;
  l_exact number;
begin
  select count(*) into l_existing from user_tables where table_name='CHESS_SYNC_RUN';
  if l_existing=0 then
    execute immediate q'~create table orac_chess.chess_sync_run (
  run_id raw(16) not null,
  owner_name varchar2(255 char) not null,
  submission_key varchar2(64 char) not null,
  job_name varchar2(35 char) not null,
  nonce raw(16) not null,
  action varchar2(8 char) not null,
  state varchar2(12 char) not null,
  active_owner varchar2(255 char) generated always as (
    case when state in ('QUEUED','DISPATCHING','SUBMITTED','RUNNING') then owner_name end
  ) virtual,
  username varchar2(25 char) not null,
  prefs_version number not null,
  account_key varchar2(80 char),
  provider_id number,
  canonical_name varchar2(25 char),
  rapid char(1 byte) not null,
  blitz char(1 byte) not null,
  bullet char(1 byte) not null,
  daily char(1 byte) not null,
  contact varchar2(254 char) not null,
  wallet_path varchar2(1000 char),
  stage varchar2(100 char) default 'Queued' not null,
  reason varchar2(500 char),
  retryable char(1 byte) default 'N' not null,
  archives_processed number default 0 not null,
  retrieved_count number default 0 not null,
  imported_count number default 0 not null,
  skipped_count number default 0 not null,
  excluded_count number default 0 not null,
  failed_count number default 0 not null,
  created_at timestamp with time zone default systimestamp not null,
  finished_at timestamp with time zone
)~';
  else
    select count(*) into l_total from user_tab_cols where table_name='CHESS_SYNC_RUN' and hidden_column='NO';
    select count(*) into l_exact from user_tab_cols
     where table_name='CHESS_SYNC_RUN' and hidden_column='NO' and (
    (column_name='RUN_ID'
      and data_type='RAW'
      and data_length=16
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='OWNER_NAME'
      and data_type='VARCHAR2'
      and char_length=255
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='SUBMISSION_KEY'
      and data_type='VARCHAR2'
      and char_length=64
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='JOB_NAME'
      and data_type='VARCHAR2'
      and char_length=35
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='NONCE'
      and data_type='RAW'
      and data_length=16
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='ACTION'
      and data_type='VARCHAR2'
      and char_length=8
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='STATE'
      and data_type='VARCHAR2'
      and char_length=12
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='ACTIVE_OWNER'
      and data_type='VARCHAR2'
      and char_length=255
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='YES'
      and regexp_replace(upper(data_default_vc),'[[:space:]"]')='CASEWHENSTATEIN(''QUEUED'',''DISPATCHING'',''SUBMITTED'',''RUNNING'')THENOWNER_NAMEEND'
      and instr(data_default_vc,'''QUEUED''')>0
      and instr(data_default_vc,'''DISPATCHING''')>0
      and instr(data_default_vc,'''SUBMITTED''')>0
      and instr(data_default_vc,'''RUNNING''')>0)
    or (column_name='USERNAME'
      and data_type='VARCHAR2'
      and char_length=25
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='PREFS_VERSION'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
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
    or (column_name='RAPID'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='BLITZ'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='BULLET'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='DAILY'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='CONTACT'
      and data_type='VARCHAR2'
      and char_length=254
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='WALLET_PATH'
      and data_type='VARCHAR2'
      and char_length=1000
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='STAGE'
      and data_type='VARCHAR2'
      and char_length=100
      and char_used='C'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and trim(data_default_vc)='''Queued''')
    or (column_name='REASON'
      and data_type='VARCHAR2'
      and char_length=500
      and char_used='C'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    or (column_name='RETRYABLE'
      and data_type='CHAR'
      and char_length=1
      and char_used='B'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and trim(data_default_vc)='''N''')
    or (column_name='ARCHIVES_PROCESSED'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='0')
    or (column_name='RETRIEVED_COUNT'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='0')
    or (column_name='IMPORTED_COUNT'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='0')
    or (column_name='SKIPPED_COUNT'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='0')
    or (column_name='EXCLUDED_COUNT'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='0')
    or (column_name='FAILED_COUNT'
      and data_type='NUMBER'
      and data_precision is null
      and data_scale is null
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='0')
    or (column_name='CREATED_AT'
      and data_type='TIMESTAMP(6) WITH TIME ZONE'
      and nullable='N'
      and identity_column='NO'
      and virtual_column='NO'
      and upper(trim(data_default_vc))='SYSTIMESTAMP')
    or (column_name='FINISHED_AT'
      and data_type='TIMESTAMP(6) WITH TIME ZONE'
      and nullable='Y'
      and identity_column='NO'
      and virtual_column='NO'
      and data_default_vc is null)
    );
    if l_total<>30 or l_exact<>30 then
      raise_application_error(-20180,'Existing CHESS_SYNC_RUN has an unexpected column definition.');
    end if;
  end if;
end;
/
--rollback select 1 from dual;
