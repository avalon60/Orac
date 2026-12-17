-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Exercise the installed Chess Scheduler with deterministic provider responses.
-- Usage: Approved DEV maintenance window as ORAC_CHESS with browser submission fenced
-- and no live Chess.com run. SQLcl @plugins/orac_chess/db/acceptance/chesscom/verify_sync.sql
-- If interrupted, restore the runtime with @restore_transport.sql before reopening APEX.
-- Codex-assisted generated/modified.
whenever sqlerror exit failure rollback
whenever oserror exit failure rollback
set define off
set serveroutput on
set sqlblanklines on
declare
  l_active number;
begin
  if sys_context('USERENV','SESSION_USER') <> 'ORAC_CHESS'
     or sys_context('USERENV','CON_NAME') <> 'FREEPDB1' then
    raise_application_error(-20998,'Wrong fixture target.');
  end if;
  select count(*) into l_active from chess_sync_run where active_owner is not null;
  if l_active<>0 then raise_application_error(-20998,'Drain existing work before replacing the transport.'); end if;
end;
/
create table chess_sync_fixture_control (fixture_id number primary key, fixture_cycle number not null);
create table chess_sync_fixture_calls (
  username varchar2(35), request_path varchar2(100), response_status number,
  request_etag varchar2(128), started_at timestamp with time zone, finished_at timestamp with time zone
);
insert into chess_sync_fixture_control values (1,1);
commit;
@@fixture_transport.sql
declare
  l_owner_one varchar2(255) := 'fixture-chess-'||lower(rawtohex(sys_guid()));
  l_owner_two varchar2(255) := 'fixture-chess-'||lower(rawtohex(sys_guid()));
  l_owner_missing varchar2(255) := 'fixture-chess-'||lower(rawtohex(sys_guid()));
  l_first raw(16);
  l_second raw(16);
  l_missing raw(16);
  l_count number;
  l_first_row chess_sync_run%rowtype;
  l_error varchar2(2000);

  procedure assert_count(p_count number, p_expected number, p_description varchar2) is
  begin
    if p_count<>p_expected or p_count is null then
      raise_application_error(-20997,p_description||': expected '||p_expected||', got '||p_count);
    end if;
  end;

  procedure submit_fixture(p_owner varchar2, p_action varchar2, p_id out raw) is
  begin
    p_id := sys_guid();
    insert into chess_sync_run(run_id,owner_name,submission_key,job_name,nonce,action,state,username,
      prefs_version,account_key,provider_id,canonical_name,rapid,blitz,bullet,daily,contact)
    select p_id, owner_name, rawtohex(p_id), 'CS_'||rawtohex(p_id),sys_guid(),p_action,'QUEUED',username,
      row_version,account_key,provider_id,canonical_name,rapid,blitz,bullet,daily,'fixture@example.invalid'
      from chess_sync_preferences where owner_name=p_owner;
    insert into chess_sync_dispatch(run_id) values(p_id);
    commit;
    chess_sync_dispatch_api.dispatch_run(p_id);
    commit;
  end;

  procedure expect_state(p_id raw, p_state varchar2) is
    l_run chess_sync_run%rowtype;
  begin
    for tick in 1..80 loop
      select * into l_run from chess_sync_run where run_id=p_id;
      exit when l_run.active_owner is null;
      dbms_session.sleep(.5);
    end loop;
    if l_run.state<>p_state then
      raise_application_error(-20997,'Fixture expected '||p_state||', got '||l_run.state||' '||l_run.reason);
    end if;
  end;

  procedure expect_direct_call_denied(p_id raw) is
    l_nonce raw(16);
  begin
    select nonce into l_nonce from chess_sync_run where run_id=p_id;
    begin
      chess_sync_worker.execute_run(rawtohex(p_id),rawtohex(l_nonce));
      raise_application_error(-20997,'Direct worker call accepted an existing run and nonce.');
    exception
      when others then
        if sqlcode<>-20166 then raise; end if;
    end;
  end;

  procedure clean(p_owner varchar2) is
  begin
    for run in (select run_id from chess_sync_run where owner_name=p_owner) loop
      chess_sync_dispatch_api.reconcile_run(run.run_id,true);
      commit;
      chess_sync_dispatch_api.reconcile_run(run.run_id,true);
      commit;
    end loop;
    select count(*) into l_count from chess_sync_run where active_owner=p_owner;
    assert_count(l_count,0,'Fixture job still active');
    delete from chess_sync_run_month where run_id in (select run_id from chess_sync_run where owner_name=p_owner);
    delete from chess_sync_dispatch where run_id in (select run_id from chess_sync_run where owner_name=p_owner);
    delete from chess_sync_coverage where owner_name=p_owner;
    delete from chess_sync_cache where owner_name=p_owner;
    delete from chess_game where import_owner=p_owner;
    delete from chess_sync_run where owner_name=p_owner;
    delete from chess_sync_preferences where owner_name=p_owner;
    commit;
  end;

  procedure preference_fixture(p_owner varchar2, p_username varchar2) is
  begin
    insert into chess_sync_preferences(owner_name,username,rapid,blitz,bullet,daily,created_by,updated_by)
       values(p_owner,p_username,'Y','N','N','N',p_owner,p_owner);
  end;
begin
  preference_fixture(l_owner_one,'chessfixturealpha');
  preference_fixture(l_owner_two,'chessfixturebeta');
  preference_fixture(l_owner_missing,'chessfixturemissing');
  submit_fixture(l_owner_one,'VALIDATE',l_first);
  submit_fixture(l_owner_two,'VALIDATE',l_second);
  expect_state(l_first,'SUCCEEDED');
  expect_state(l_second,'SUCCEEDED');
  expect_direct_call_denied(l_first);
  submit_fixture(l_owner_missing,'VALIDATE',l_missing);
  expect_state(l_missing,'FAILED');
  select count(*) into l_count from chess_sync_run where run_id=l_missing
    and retryable='Y' and reason like '%unavailable%';
  assert_count(l_count,1,'Durable unavailable-profile reason');

  submit_fixture(l_owner_one,'SYNC',l_first);
  submit_fixture(l_owner_two,'SYNC',l_second);
  expect_state(l_first,'PARTIAL');
  expect_state(l_second,'PARTIAL');
  select * into l_first_row from chess_sync_run where run_id=l_first;
  assert_count(l_first_row.archive_total,2,'Duplicate archive index entries are counted once');
  assert_count(l_first_row.archive_position,2,'Partial run recorded the final archive ordinal');
  assert_count(l_first_row.imported_count,2,'Initial rapid imports');
  assert_count(l_first_row.excluded_count,3,'Unselected types');
  assert_count(l_first_row.failed_count,1,'Invalid PGN count');
  select count(*) into l_count from chess_sync_run_month where run_id=l_first and retryable='Y' and reason is not null;
  assert_count(l_count,1,'Durable retry reason for partial month');
  select count(*) into l_count from chess_game where import_owner=l_owner_one and provider_key='live/18200101'
    and dbms_lob.getlength(pgn)>32768 and source_url='https://www.chess.com/live/game/18200101';
  assert_count(l_count,1,'Original source URL and long PGN');
  select count(*) into l_count from chess_game_v where game_id in
    (select game_id from chess_game where import_owner in (l_owner_one,l_owner_two));
  assert_count(l_count,0,'Private imports with no authenticated APEX context');
  select count(*) into l_count from chess_sync_fixture_calls a join chess_sync_fixture_calls b
    on a.username='chessfixturealpha' and b.username='chessfixturebeta'
    and a.started_at<b.finished_at and b.started_at<a.finished_at;
  assert_count(l_count,0,'Provider calls overlapping across owners');

  update chess_sync_fixture_control set fixture_cycle=2;
  update chess_sync_preferences set blitz='Y',bullet='Y',daily='Y',row_version=row_version+1
    where owner_name=l_owner_one;
  submit_fixture(l_owner_one,'SYNC',l_first);
  expect_state(l_first,'SUCCEEDED');
  select * into l_first_row from chess_sync_run where run_id=l_first;
  assert_count(l_first_row.imported_count,4,'Newly enabled history and successful retry');
  assert_count(l_first_row.skipped_count,2,'Prior imports remain duplicates');
  select count(*) into l_count from chess_sync_fixture_calls where response_status=304;
  if l_count=0 then raise_application_error(-20997,'Conditional transport was never used.'); end if;
  submit_fixture(l_owner_one,'SYNC',l_first);
  expect_state(l_first,'SUCCEEDED');
  select * into l_first_row from chess_sync_run where run_id=l_first;
  assert_count(l_first_row.archive_total,2,'Covered archive still appears in the index total');
  assert_count(l_first_row.archive_position,2,'Ordinal advances past the covered archive');
  assert_count(l_first_row.archives_processed,1,'Covered historical archive does not increment processed count');
  clean(l_owner_one);
  clean(l_owner_two);
  clean(l_owner_missing);
  dbms_output.put_line('CHESS_SYNC_FIXTURE_PASSED');
exception
  when others then
    l_error := sqlerrm;
    clean(l_owner_one);
    clean(l_owner_two);
    clean(l_owner_missing);
    raise_application_error(-20997,l_error);
end;
/
@@restore_transport.sql
exit success
