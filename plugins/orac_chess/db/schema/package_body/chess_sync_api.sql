--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_api_body context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_sync_api as
  function request_owner return varchar2 is
    l_owner varchar2(255 char) := chess_request_owner;
  begin
    if l_owner is null then
      raise_application_error(-20170,'Chess.com access requires a signed-in Chess Explorer administrator.');
    end if;
    if not apex_authorization.is_authorized(p_authorization_name=>'Administration Rights') then
      raise_application_error(-20170,'Chess.com access requires a signed-in Chess Explorer administrator.');
    end if;
    return l_owner;
  end;

  function configured return number is
    l_owner varchar2(255 char) := request_owner;
    l_result number;
  begin
    select count(*) into l_result from chess_sync_preferences where owner_name=l_owner and username is not null;
    return l_result;
  end;

  function preferences return clob is
    l_owner varchar2(255 char) := request_owner;
    l_json clob;
  begin
    select json_object('username' value username, 'rapid' value rapid, 'blitz' value blitz,
      'bullet' value bullet, 'daily' value daily, 'version' value row_version,
      'canonicalName' value canonical_name, 'displayName' value display_name, 'profileUrl' value profile_url,
      'validated' value case when account_key is not null then 'Y' else 'N' end returning clob)
      into l_json from chess_sync_preferences where owner_name=l_owner;
    return l_json;
  exception
    when no_data_found then
      return to_clob('{"username":null,"rapid":"Y","blitz":"Y","bullet":"Y","daily":"Y","version":0,"validated":"N"}');
  end;

  procedure save_preferences(
    p_username varchar2, p_rapid varchar2, p_blitz varchar2, p_bullet varchar2, p_daily varchar2,
    p_version number
  ) is
    l_owner varchar2(255 char) := request_owner;
    l_username varchar2(32767) := lower(trim(p_username));
  begin
    if l_username is not null and not chess_sync_http.valid_username(l_username) then
      raise_application_error(-20174,'Enter a valid Chess.com username.');
    end if;
    if nvl(p_rapid,'?') not in ('Y','N') or nvl(p_blitz,'?') not in ('Y','N')
       or nvl(p_bullet,'?') not in ('Y','N') or nvl(p_daily,'?') not in ('Y','N') then
      raise_application_error(-20174,'The game type selection is invalid.');
    end if;
    if p_version=0 then
      insert into chess_sync_preferences(owner_name,username,rapid,blitz,bullet,daily,created_by,updated_by)
        values(l_owner,l_username,p_rapid,p_blitz,p_bullet,p_daily,l_owner,l_owner);
    else
      update chess_sync_preferences
        set username=l_username, rapid=p_rapid, blitz=p_blitz, bullet=p_bullet, daily=p_daily,
          account_key=case when username=l_username then account_key end,
          provider_id=case when username=l_username then provider_id end,
          canonical_name=case when username=l_username then canonical_name end,
          display_name=case when username=l_username then display_name end,
          profile_url=case when username=l_username then profile_url end,
          row_version=row_version+1, updated_at=systimestamp, updated_by=l_owner
        where owner_name=l_owner and row_version=p_version;
      if sql%rowcount<>1 then raise_application_error(-20175,'Preferences changed. Reload before saving.'); end if;
    end if;
  exception
    when dup_val_on_index then raise_application_error(-20175,'Preferences changed. Reload before saving.');
  end;

  procedure require_request(p_action varchar2, p_submission_key varchar2) is
  begin
    if p_action is null or p_action not in ('VALIDATE','SYNC') or p_submission_key is null
       or not regexp_like(p_submission_key,'^[0-9A-Fa-f-]{32,64}$','c') then
      raise_application_error(-20176,'Invalid Chess.com submission.');
    end if;
  end;

  function find_replay(p_owner varchar2, p_action varchar2, p_submission_key varchar2) return raw is
    l_found raw(16);
    l_action varchar2(8);
  begin
    select run_id, action into l_found,l_action from chess_sync_run
      where owner_name=p_owner and submission_key=p_submission_key;
    if l_action<>p_action then
      raise_application_error(-20176,'This submission key belongs to a different action.');
    end if;
    return l_found;
  exception
    when no_data_found then return null;
  end;

  function replay(p_action varchar2, p_submission_key varchar2) return varchar2 is
    l_owner varchar2(255 char) := request_owner;
  begin
    require_request(p_action,p_submission_key);
    return rawtohex(find_replay(l_owner,p_action,p_submission_key));
  end;

  function submit(p_action varchar2, p_submission_key varchar2) return varchar2 is
    pragma autonomous_transaction;
    l_owner varchar2(255 char) := request_owner;
    l_contact varchar2(32767);
    l_wallet varchar2(32767);
    l_allowed char(1);
    l_prefs chess_sync_preferences%rowtype;
    l_id raw(16);
    l_existing raw(16);
    l_state varchar2(12);
  begin
    require_request(p_action,p_submission_key);
    l_existing := find_replay(l_owner,p_action,p_submission_key);
    if l_existing is not null then
      rollback;
      return rawtohex(l_existing);
    end if;
    select accepting_jobs into l_allowed from chess_sync_control where control_id=1 for update wait 2;
    if l_allowed<>'Y' then
      raise_application_error(-20177,'Chess.com synchronisation is temporarily disabled.');
    end if;
    l_existing := find_replay(l_owner,p_action,p_submission_key);
    if l_existing is not null then
      commit;
      return rawtohex(l_existing);
    end if;
    for active_run in (select run_id from chess_sync_run where active_owner=l_owner) loop
      select state into l_state from chess_sync_run where run_id=active_run.run_id;
      if l_state in ('QUEUED','DISPATCHING') then
        chess_sync_dispatch_api.dispatch_run(active_run.run_id);
      end if;
      chess_sync_dispatch_api.reconcile_run(active_run.run_id);
      commit;
    end loop;
    for terminal_run in (select r.run_id from chess_sync_run r join user_scheduler_jobs j
                          on j.job_name=r.job_name where r.owner_name=l_owner
                          and r.state in ('SUCCEEDED','PARTIAL','FAILED') and rownum<=5) loop
      chess_sync_dispatch_api.reconcile_run(terminal_run.run_id);
      commit;
    end loop;
    select accepting_jobs into l_allowed from chess_sync_control where control_id=1 for update wait 2;
    if l_allowed<>'Y' then
      raise_application_error(-20177,'Chess.com synchronisation is temporarily disabled.');
    end if;
    begin
      select * into l_prefs from chess_sync_preferences where owner_name=l_owner for update;
    exception
      when no_data_found then null;
    end;
    if l_prefs.username is null then
      raise_application_error(-20178,'Save your Chess.com username in Preferences first.');
    end if;
    if p_action='SYNC' and (l_prefs.account_key is null
      or (l_prefs.rapid='N' and l_prefs.blitz='N' and l_prefs.bullet='N' and l_prefs.daily='N')) then
      raise_application_error(-20178,'Validate the username and select at least one type in Preferences first.');
    end if;

    l_contact := trim(apex_app_setting.get_value('CHESS_SYNC_OPERATOR_CONTACT'));
    l_wallet := trim(apex_app_setting.get_value('CHESS_SYNC_WALLET'));
    if l_contact is null or length(l_contact)>254 or
       not regexp_like(l_contact,'^[A-Za-z0-9._%+!-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$','c') then
      raise_application_error(-20179,'Ask your administrator to configure the Chess.com operator contact.');
    end if;
    if l_wallet is not null and (length(l_wallet)>1000 or
      not regexp_like(l_wallet,'^file:/[A-Za-z0-9/_-]+$','c')) then
      raise_application_error(-20179,'Ask your administrator to check the approved Chess.com wallet path.');
    end if;
    l_id := sys_guid();
    begin
      insert into chess_sync_run(run_id,owner_name,submission_key,job_name,nonce,action,state,username,
        prefs_version,account_key,provider_id,canonical_name,rapid,blitz,bullet,daily,contact,wallet_path)
      values(l_id,l_owner,p_submission_key,'CS_'||rawtohex(l_id),sys_guid(),p_action,'QUEUED',l_prefs.username,
        l_prefs.row_version,l_prefs.account_key,l_prefs.provider_id,l_prefs.canonical_name,
        l_prefs.rapid,l_prefs.blitz,l_prefs.bullet,l_prefs.daily,l_contact,l_wallet);
    exception
      when dup_val_on_index then
        l_existing := find_replay(l_owner,p_action,p_submission_key);
        if l_existing is null then
          raise_application_error(-20177,'A Chess.com request is already in progress. Check its status before retrying.');
        end if;
        commit;
        return rawtohex(l_existing);
    end;
    insert into chess_sync_dispatch(run_id) values(l_id);
    commit;
    begin
      chess_sync_dispatch_api.dispatch_run(l_id);
      commit;
    exception
      when others then
        -- The submission already has a durable identity. An interrupted
        -- dispatch can be recovered without changing the accepted response.
        rollback;
    end;
    return rawtohex(l_id);
  exception
    when others then rollback; raise;
  end;

  function status return clob is
    l_owner varchar2(255 char) := request_owner;
    l_run chess_sync_run%rowtype;
    l_sync chess_sync_run%rowtype;
    l_activity chess_sync_run%rowtype;
    l_username chess_sync_preferences.username%type;
    l_account chess_sync_preferences.account_key%type;
    l_preferences_version number;
    l_success timestamp with time zone;
    l_months clob;
    l_sync_months clob;
    l_sync_json clob;
    l_activity_json clob;
    l_history clob;
    l_json clob;

    function month_errors(p_run_id chess_sync_run.run_id%type) return clob is
      l_errors clob;
    begin
      select json_arrayagg(json_object('month' value archive_month, 'reason' value reason,
        'retryable' value retryable) order by archive_month returning clob)
        into l_errors from chess_sync_run_month where run_id=p_run_id;
      return coalesce(l_errors,to_clob('[]'));
    end;
  begin
    begin
      select * into l_run from chess_sync_run where owner_name=l_owner
        order by created_at desc,run_id desc fetch first 1 row only;
    exception
      when no_data_found then null;
    end;

    select username,account_key,row_version into l_username,l_account,l_preferences_version
      from chess_sync_preferences where owner_name=l_owner and username is not null;

    begin
      select * into l_activity from chess_sync_run
        where owner_name=l_owner and username=l_username
        order by created_at desc,run_id desc fetch first 1 row only;
      select json_object('state' value l_activity.state, 'action' value l_activity.action,
        'stage' value l_activity.stage, 'reason' value l_activity.reason,
        'archiveTotal' value l_activity.archive_total, 'archivePosition' value l_activity.archive_position
        returning clob)
        into l_activity_json from dual;
    exception
      when no_data_found then null;
    end;

    select max(finished_at) into l_success from chess_sync_run
      where owner_name=l_owner and account_key=l_account and action='SYNC' and state='SUCCEEDED';

    begin
      select * into l_sync from chess_sync_run
        where owner_name=l_owner and account_key=l_account and action='SYNC'
        order by created_at desc,run_id desc fetch first 1 row only;

      l_sync_months := month_errors(l_sync.run_id);
      select json_object('state' value l_sync.state, 'stage' value l_sync.stage,
        'reason' value l_sync.reason, 'retryable' value l_sync.retryable,
        'archivesProcessed' value l_sync.archives_processed, 'retrieved' value l_sync.retrieved_count,
        'imported' value l_sync.imported_count, 'skipped' value l_sync.skipped_count,
        'excluded' value l_sync.excluded_count, 'failed' value l_sync.failed_count,
        'months' value l_sync_months format json returning clob)
        into l_sync_json from dual;

      select json_arrayagg(json_object(
        'state' value state, 'createdAt' value created_at, 'finishedAt' value finished_at,
        'durationSeconds' value (extract(day from elapsed) * 86400 +
          extract(hour from elapsed) * 3600 + extract(minute from elapsed) * 60 +
          extract(second from elapsed))
        ) order by created_at desc,run_id desc returning clob)
        into l_history
        from (
          select run_id, state, created_at, finished_at, finished_at-created_at elapsed
          from chess_sync_run
          where owner_name=l_owner and account_key=l_account and action='SYNC'
            and state in ('SUCCEEDED','PARTIAL','FAILED')
            and (created_at<l_sync.created_at or (created_at=l_sync.created_at and run_id<l_sync.run_id))
          order by created_at desc,run_id desc fetch first 5 rows only
        );
    exception
      when no_data_found then null;
    end;

    l_months := month_errors(l_run.run_id);
    select json_object('runId' value rawtohex(l_run.run_id), 'state' value l_run.state,
      'action' value l_run.action,
      'stage' value l_run.stage, 'reason' value l_run.reason, 'retryable' value l_run.retryable,
      'archivesProcessed' value l_run.archives_processed, 'retrieved' value l_run.retrieved_count,
      'imported' value l_run.imported_count, 'skipped' value l_run.skipped_count,
      'excluded' value l_run.excluded_count, 'failed' value l_run.failed_count,
      'lastSuccess' value l_success, 'months' value l_months format json,
      'preferencesVersion' value l_preferences_version, 'activity' value l_activity_json format json,
      'sync' value l_sync_json format json, 'history' value coalesce(l_history,to_clob('[]')) format json returning clob)
      into l_json from dual;
    return l_json;
  exception
    when no_data_found then raise_application_error(-20178,'Save your Chess.com username in Preferences first.');
  end;
end chess_sync_api;
/
--rollback drop package body orac_chess.chess_sync_api;
