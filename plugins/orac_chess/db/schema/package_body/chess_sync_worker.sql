--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_worker_body context:plugin,prod labels:plugin runAlways:true runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_sync_worker as
  c_month_index constant varchar2(20) := '/games/archives';

  function public_failure(p_response chess_sync_http.response, p_missing varchar2) return varchar2 is
  begin
    case p_response.status
      when 404 then return p_missing;
      when 410 then return p_missing;
      when 429 then
        if p_response.retry_seconds is not null then
          return 'Chess.com rate limited this request. Retry after '||p_response.retry_seconds||' seconds.';
        end if;
        return 'Chess.com rate limited this request. Try again later.';
      when 0 then return 'Chess.com did not respond in time. Try again later.';
      else return 'Chess.com is temporarily unavailable. Try again later.';
    end case;
  end;

  function cached_fetch(
    p_run chess_sync_run%rowtype, p_username varchar2, p_kind varchar2,
    p_key varchar2, p_deadline timestamp with time zone
  ) return chess_sync_http.response is
    l_cached chess_sync_cache%rowtype;
    l_response chess_sync_http.response;
    l_resource varchar2(20);
  begin
    if p_kind = 'INDEX' then l_resource := c_month_index; end if;
    begin
      select * into l_cached from chess_sync_cache
       where owner_name=p_run.owner_name and cache_kind=p_kind and resource_key=p_key;
    exception
      when no_data_found then null;
    end;
    -- An explicit validation always checks the current identity with the provider.
    if p_kind = 'INDEX' and l_cached.fresh_until > systimestamp then
      l_response.status := 200;
      l_response.payload := l_cached.payload;
      l_response.from_fresh_cache := true;
      return l_response;
    end if;
    l_response := chess_sync_http.fetch_response(p_username, l_resource, p_run.contact,
      p_run.wallet_path, p_deadline, l_cached.etag, l_cached.last_modified);
    if l_response.status = 304 and l_cached.payload is not null then
      l_response.status := 200;
      l_response.payload := l_cached.payload;
      if not l_response.no_store then
        l_response.etag := coalesce(l_response.etag, l_cached.etag);
        l_response.last_modified := coalesce(l_response.last_modified, l_cached.last_modified);
      end if;
    elsif l_response.status = 304 then
      l_response := chess_sync_http.fetch_response(p_username, l_resource, p_run.contact, p_run.wallet_path, p_deadline);
    end if;
    return l_response;
  end;

  procedure save_cache(
    p_run chess_sync_run%rowtype, p_kind varchar2, p_key varchar2, p_response chess_sync_http.response
  ) is
  begin
    if p_response.from_fresh_cache then return; end if;
    if p_response.no_store then
      delete from chess_sync_cache
       where owner_name=p_run.owner_name and cache_kind=p_kind and resource_key=p_key;
      return;
    end if;
    merge into chess_sync_cache c
    using (select p_run.owner_name owner_name, p_kind cache_kind, p_key resource_key from dual) s
       on (c.owner_name=s.owner_name and c.cache_kind=s.cache_kind and c.resource_key=s.resource_key)
    when matched then update set c.payload=p_response.payload, c.etag=p_response.etag,
      c.last_modified=p_response.last_modified, c.fresh_until=p_response.fresh_until
    when not matched then insert (owner_name, cache_kind, resource_key, payload, etag, last_modified, fresh_until)
      values (s.owner_name, s.cache_kind, s.resource_key, p_response.payload, p_response.etag,
        p_response.last_modified, p_response.fresh_until);
  end;

  procedure finish(p_id raw, p_state varchar2, p_reason varchar2 default null, p_retryable char default 'N') is
  begin
    update chess_sync_run set state=p_state, stage='Finished', reason=p_reason, retryable=p_retryable,
      finished_at=systimestamp where run_id=p_id;
    commit;
  end;

  procedure month_failure(p_id raw, p_month varchar2, p_reason varchar2) is
  begin
    insert into chess_sync_run_month(run_id, archive_month, reason, retryable)
      values (p_id, p_month, p_reason, 'Y');
  end;

  procedure process_month(
    p_run chess_sync_run%rowtype, p_month varchar2, p_refresh boolean, p_deadline timestamp with time zone
  ) is
    l_response chess_sync_http.response;
    l_document json_object_t;
    l_games json_array_t;
    l_game json_object_t;
    l_key varchar2(100);
    l_url varchar2(32767);
    l_pgn clob;
    l_class varchar2(32767);
    l_rules varchar2(32767);
    l_reason varchar2(500);
    l_selected number;
    l_covered number;
    l_fresh_until timestamp with time zone;
    l_etag varchar2(1024);
    l_modified varchar2(128);
    l_retrieved number := 0;
    l_imported number := 0;
    l_skipped number := 0;
    l_excluded number := 0;
    l_failed number := 0;
    l_resource varchar2(20) := '/games/'||replace(p_month,'-','/');
    function selected_type(p_class varchar2) return boolean is
    begin
      return case p_class
        when 'rapid' then p_run.rapid='Y'
        when 'blitz' then p_run.blitz='Y'
        when 'bullet' then p_run.bullet='Y'
        when 'daily' then p_run.daily='Y'
        else false
      end;
    end;
  begin
    savepoint chess_archive_month;
    l_selected := case when p_run.rapid='Y' then 1 else 0 end
      + case when p_run.blitz='Y' then 1 else 0 end
      + case when p_run.bullet='Y' then 1 else 0 end
      + case when p_run.daily='Y' then 1 else 0 end;
    select count(*), case when count(fresh_until)=l_selected then min(fresh_until) end,
           case when count(etag)=l_selected and count(distinct etag)=1 then min(etag) end,
           case when count(last_modified)=l_selected and count(distinct last_modified)=1 then min(last_modified) end
      into l_covered, l_fresh_until, l_etag, l_modified
      from chess_sync_coverage where owner_name=p_run.owner_name and account_key=p_run.account_key
       and archive_month=p_month and
       ((time_class='rapid' and p_run.rapid='Y') or (time_class='blitz' and p_run.blitz='Y')
       or (time_class='bullet' and p_run.bullet='Y') or (time_class='daily' and p_run.daily='Y'));
    if l_covered=l_selected and (not p_refresh or l_fresh_until > systimestamp) then return; end if;

    l_response := chess_sync_http.fetch_response(p_run.canonical_name, l_resource, p_run.contact, p_run.wallet_path,
      p_deadline, l_etag, l_modified);
    if l_response.status=304 and (l_covered<>l_selected or (l_etag is null and l_modified is null)) then
      l_response := chess_sync_http.fetch_response(p_run.canonical_name, l_resource, p_run.contact, p_run.wallet_path, p_deadline);
    end if;
    if l_response.status=200 then
      l_document := json_object_t.parse(l_response.payload);
      l_games := l_document.get_array('games');
      l_retrieved := l_games.get_size;
      for i in 0..l_retrieved-1 loop
        begin
          l_game := treat(l_games.get(i) as json_object_t);
          l_class := l_game.get_string('time_class');
          l_rules := l_game.get_string('rules');
          if l_rules is null or l_class is null then
            l_failed := l_failed + 1;
          elsif l_rules <> 'chess' or not selected_type(l_class) then
            l_excluded := l_excluded + 1;
          else
            l_url := l_game.get_string('url');
            l_key := regexp_substr(l_url,
              '^https://(www\.)?chess\.com/game/((daily|live)/[1-9][0-9]{0,39})/?$',1,1,'c',2);
            if l_key is null and regexp_like(l_url,
              '^https://(www\.)?chess\.com/(daily|live)/game/[1-9][0-9]{0,39}/?$','c') then
              l_key := regexp_substr(l_url,'(daily|live)/game',1,1,'c',1)
                ||'/'||regexp_substr(l_url,'[0-9]+/?$',1,1,'c');
              l_key := rtrim(l_key,'/');
            end if;
            l_pgn := l_game.get_clob('pgn');
            if l_key is null or l_pgn is null then
              l_failed := l_failed + 1;
            elsif chess_admin_tapi.import_provider_game(p_run.owner_name, l_key, l_pgn, l_url) then
              l_imported := l_imported + 1;
            else
              l_skipped := l_skipped + 1;
            end if;
          end if;
          if dbms_lob.istemporary(l_pgn)=1 then dbms_lob.freetemporary(l_pgn); end if;
          l_pgn := null;
        exception
          when others then
            if dbms_lob.istemporary(l_pgn)=1 then dbms_lob.freetemporary(l_pgn); end if;
            l_pgn := null;
            l_failed := l_failed + 1;
        end;
      end loop;
      if dbms_lob.istemporary(l_response.payload)=1 then dbms_lob.freetemporary(l_response.payload); end if;
      if l_failed > 0 then l_reason := 'Some games could not be imported. Retry this archive.'; end if;
    elsif l_response.status=304 then
      if not l_response.no_store then
        l_response.etag := coalesce(l_response.etag, l_etag);
        l_response.last_modified := coalesce(l_response.last_modified, l_modified);
      end if;
    else
      l_reason := public_failure(l_response, 'The advertised archive is missing. Retry this month later.');
    end if;

    if l_reason is null then
      for t in (select column_value time_class from table(sys.odcivarchar2list('rapid','blitz','bullet','daily'))) loop
        if selected_type(t.time_class) then
          merge into chess_sync_coverage c using (select t.time_class time_class from dual) s
            on (c.owner_name=p_run.owner_name and c.account_key=p_run.account_key
                and c.archive_month=p_month and c.time_class=s.time_class)
          when matched then update set c.etag=l_response.etag, c.last_modified=l_response.last_modified,
            c.fresh_until=l_response.fresh_until
          when not matched then insert (owner_name, account_key, archive_month, time_class, etag, last_modified, fresh_until)
            values (p_run.owner_name, p_run.account_key, p_month, s.time_class,
              l_response.etag, l_response.last_modified, l_response.fresh_until);
        end if;
      end loop;
    else
      delete from chess_sync_coverage where owner_name=p_run.owner_name and account_key=p_run.account_key
       and archive_month=p_month and
       ((time_class='rapid' and p_run.rapid='Y') or (time_class='blitz' and p_run.blitz='Y')
       or (time_class='bullet' and p_run.bullet='Y') or (time_class='daily' and p_run.daily='Y'));
      month_failure(p_run.run_id, p_month, l_reason);
    end if;
    update chess_sync_run set archives_processed=archives_processed+1,
      retrieved_count=retrieved_count+l_retrieved, imported_count=imported_count+l_imported,
      skipped_count=skipped_count+l_skipped, excluded_count=excluded_count+l_excluded,
      failed_count=failed_count+l_failed where run_id=p_run.run_id;
    commit;
  exception
    when others then
      rollback to chess_archive_month;
      if dbms_lob.istemporary(l_response.payload)=1 then dbms_lob.freetemporary(l_response.payload); end if;
      delete from chess_sync_coverage where owner_name=p_run.owner_name and account_key=p_run.account_key
        and archive_month=p_month;
      month_failure(p_run.run_id, p_month,
        case sqlcode when -20162 then 'The request deadline expired. Retry this archive.'
          when -20165 then 'Chess.com returned an unexpected redirect. Retry later.'
          else 'The archive could not be read. Retry this archive.' end);
      commit;
  end;

  procedure work(p_run_id raw, p_nonce raw, p_lock_timeout boolean) is
    pragma autonomous_transaction;
    l_run chess_sync_run%rowtype;
    l_enabled char(1);
    l_claimed boolean := false;
    l_enable_attempted timestamp with time zone;
    l_deadline timestamp with time zone := systimestamp + interval '10' minute;
    l_response chess_sync_http.response;
    l_profile json_object_t;
    l_index json_object_t;
    l_archives json_array_t;
    l_name varchar2(32767);
    l_display varchar2(300);
    l_provider_id number;
    l_key varchar2(80);
    l_url varchar2(2048);
    l_month varchar2(7);
    l_utc_month varchar2(7) := to_char(sys_extract_utc(systimestamp),'YYYY-MM');
    l_prior_month varchar2(7) := to_char(add_months(sys_extract_utc(systimestamp),-1),'YYYY-MM');
    l_failures number;
    l_imported number;
    l_processed number;
    l_archive_total pls_integer;
    l_archive_position pls_integer := 0;
    l_reason varchar2(500);
    type month_set is table of boolean index by varchar2(7);
    l_seen month_set;
  begin
    select * into l_run from chess_sync_run where run_id=p_run_id for update wait 10;
    select enable_attempted_at into l_enable_attempted
      from chess_sync_dispatch where run_id=p_run_id;
    if l_run.state not in ('QUEUED','DISPATCHING','SUBMITTED') or l_run.nonce <> p_nonce
       or l_enable_attempted is null then
      rollback;
      return;
    end if;
    select accepting_jobs into l_enabled from chess_sync_control where control_id=1;
    l_claimed := true;
    if l_enabled <> 'Y' then
      finish(p_run_id, 'FAILED', 'Chess.com synchronisation is temporarily disabled.', 'Y');
      return;
    end if;
    if p_lock_timeout then
      finish(p_run_id, 'FAILED', 'Chess.com is busy with another request. Try again shortly.', 'Y');
      return;
    end if;
    update chess_sync_run set state='RUNNING', stage='Checking Chess.com profile' where run_id=p_run_id;
    commit;
    chess_validation_api.validate_pgn(to_clob('[White "A"]'||chr(10)||'[Black "B"]'||chr(10)||
      '[Result "1-0"]'||chr(10)||chr(10)||'1. e4 1-0'),false);

    l_response := cached_fetch(l_run, l_run.username, 'PROFILE', l_run.username, l_deadline);
    if l_response.status <> 200 then
      finish(p_run_id, 'FAILED', public_failure(l_response, 'This Chess.com account is unavailable. Check the username.'), 'Y');
      return;
    end if;
    l_profile := json_object_t.parse(l_response.payload);
    l_name := lower(l_profile.get_string('username'));
    l_provider_id := l_profile.get_number('player_id');
    l_display := substr(l_profile.get_string('name'), 1, 300);
    if not chess_sync_http.valid_username(l_name) then
      finish(p_run_id, 'FAILED', 'Chess.com returned an invalid profile. Try again later.', 'Y');
      return;
    end if;
    l_url := 'https://www.chess.com/member/'||l_name;
    l_key := case when l_provider_id is not null then 'id:'||to_char(l_provider_id,'TM9') else 'name:'||l_name end;
    save_cache(l_run, 'PROFILE', l_run.username, l_response);
    if dbms_lob.istemporary(l_response.payload)=1 then dbms_lob.freetemporary(l_response.payload); end if;
    if l_run.action='VALIDATE' then
      update chess_sync_preferences set canonical_name=l_name, account_key=l_key, provider_id=l_provider_id,
        display_name=l_display, profile_url=l_url, row_version=row_version+1, updated_at=systimestamp, updated_by=l_run.owner_name
        where owner_name=l_run.owner_name and username=l_run.username and row_version=l_run.prefs_version;
      if sql%rowcount=0 then
        finish(p_run_id,'FAILED','Preferences changed during validation. Validate the saved username again.','Y');
      else
        finish(p_run_id,'SUCCEEDED');
      end if;
      return;
    end if;

    if l_key<>l_run.account_key or l_name<>l_run.canonical_name then
      update chess_sync_preferences set account_key=null, canonical_name=null, provider_id=null,
        display_name=null, profile_url=null, row_version=row_version+1, updated_at=systimestamp, updated_by=l_run.owner_name
        where owner_name=l_run.owner_name and username=l_run.username and row_version=l_run.prefs_version;
      finish(p_run_id,'FAILED','The Chess.com identity changed. Validate the saved username again.','Y');
      return;
    end if;
    update chess_sync_run set stage='Reading archive index' where run_id=p_run_id;
    commit;
    l_response := cached_fetch(l_run, l_name, 'INDEX', l_key, l_deadline);
    if l_response.status<>200 then
      finish(p_run_id,'FAILED',public_failure(l_response,'The Chess.com archive index is unavailable.'),'Y');
      return;
    end if;
    l_index := json_object_t.parse(l_response.payload);
    l_archives := l_index.get_array('archives');
    for i in 0..l_archives.get_size-1 loop
      l_url := l_archives.get_string(i);
      if l_url is null or
         not regexp_like(substr(l_url,-7),'^[0-9]{4}/(0[1-9]|1[0-2])$','c') or
         l_url <> 'https://api.chess.com/pub/player/'||l_name||'/games/'||substr(l_url,-7) then
        finish(p_run_id,'FAILED','Chess.com returned an invalid archive index. Try again later.','Y');
        return;
      end if;
      l_month := replace(substr(l_url,-7),'/','-');
      l_seen(l_month) := true;
    end loop;
    save_cache(l_run,'INDEX',l_key,l_response);
    if dbms_lob.istemporary(l_response.payload)=1 then dbms_lob.freetemporary(l_response.payload); end if;
    l_archive_total := l_seen.count;
    update chess_sync_run set archive_total=l_archive_total where run_id=p_run_id;
    commit;
    l_month := l_seen.first;
    while l_month is not null loop
      l_archive_position := l_archive_position + 1;
      update chess_sync_run
        set stage='Processing '||l_month, archive_position=l_archive_position
        where run_id=p_run_id;
      commit;
      process_month(l_run,l_month,l_month in (l_utc_month,l_prior_month),l_deadline);
      l_month := l_seen.next(l_month);
    end loop;
    select count(*) into l_failures from chess_sync_run_month where run_id=p_run_id;
    select archives_processed, imported_count into l_processed, l_imported
      from chess_sync_run where run_id=p_run_id;
    if l_failures=0 then
      finish(p_run_id,'SUCCEEDED');
    elsif l_processed>l_failures or l_imported>0 then
      finish(p_run_id,'PARTIAL','Some archives had problems. Review the affected months and run Sync now again.','Y');
    else
      finish(p_run_id,'FAILED','The archives could not be read. Review the affected months and try again.','Y');
    end if;
  exception
    when others then
      rollback;
      if l_claimed then
        l_reason := case sqlcode
          when -20020 then 'Chess PGN validation is temporarily unavailable. Contact your administrator.'
          when -20162 then 'The Chess.com request deadline expired. Try again later.'
          when -20163 then 'Chess.com returned a response that exceeded the size limit. Contact your administrator.'
          when -20164 then 'Chess.com returned malformed text. Try again later.'
          when -20165 then 'Chess.com returned an unexpected redirect. Try again later.'
          when -40597 then 'Chess.com returned an invalid response. Try again later.'
          when -40441 then 'Chess.com returned malformed JSON. Try again later.'
          else 'The request could not finish. Try again or contact your administrator.'
        end;
        select archives_processed into l_processed from chess_sync_run where run_id=p_run_id;
        finish(p_run_id,case when l_processed>0 then 'PARTIAL' else 'FAILED' end,l_reason,'Y');
      else
        raise;
      end if;
  end;

  procedure execute_run(p_run_id varchar2, p_nonce varchar2) is
    l_id raw(16);
    l_nonce raw(16);
    l_job varchar2(35);
    l_matches number;
    l_lock number;
    e_provider_busy exception;
    pragma exception_init(e_provider_busy,-30006);
  begin
    -- The job creator can be the APEX gateway. The effective owner and
    -- the running Scheduler session must both match the retained request.
    if nvl(sys_context('USERENV','CURRENT_USER'),'?') <> 'ORAC_CHESS'
       or p_run_id is null or p_nonce is null
       or not regexp_like(p_run_id,'^[0-9A-F]{32}$','c')
       or not regexp_like(p_nonce,'^[0-9A-F]{32}$','c') then
      raise_application_error(-20166,'Scheduler identity could not be verified.');
    end if;
    l_id := hextoraw(p_run_id);
    l_nonce := hextoraw(p_nonce);
    select job_name into l_job from chess_sync_run where run_id=l_id and nonce=l_nonce;
    select count(*) into l_matches from user_scheduler_running_jobs r
      join user_scheduler_jobs j on j.job_name=r.job_name
      where r.job_name=l_job and j.job_type='STORED_PROCEDURE' and j.number_of_arguments=2
        and j.job_action='ORAC_CHESS.CHESS_SYNC_WORKER.EXECUTE_RUN'
        and j.comments='ORAC Chess.com sync '||p_run_id||' '||p_nonce
        and r.session_id=to_number(sys_context('USERENV','SID'))
        and r.running_instance=to_number(sys_context('USERENV','INSTANCE'));
    if l_matches<>1 then
      raise_application_error(-20166,'Scheduler identity could not be verified.');
    end if;
    select count(*) into l_matches from user_scheduler_job_args where job_name=l_job
      and ((argument_position=1 and value=p_run_id) or (argument_position=2 and value=p_nonce));
    if l_matches<>2 then
      raise_application_error(-20166,'Scheduler identity could not be verified.');
    end if;
    begin
      select lock_id into l_lock from chess_sync_provider_lock where lock_id=1 for update wait 15;
    exception
      when e_provider_busy then
        work(l_id,l_nonce,true);
        return;
    end;
    work(l_id,l_nonce,false);
    rollback;
  exception
    when others then
      rollback;
      raise;
  end;
end chess_sync_worker;
/
--rollback drop package body orac_chess.chess_sync_worker;
