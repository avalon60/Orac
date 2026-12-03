--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 03-Dec-2026
-- Purpose: Install the managed Chess.com synchronisation feature.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.

--changeset clive:orac_chess_sync_dispatch_body context:plugin,prod labels:plugin runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_sync_dispatch_api as
  c_action constant varchar2(128) := 'ORAC_CHESS.CHESS_SYNC_WORKER.EXECUTE_RUN';
  c_logging_full constant varchar2(4) := 'FULL';

  function job_binding(p_run chess_sync_run%rowtype) return varchar2 is
  begin
    return 'ORAC Chess.com sync '||rawtohex(p_run.run_id)||' '||rawtohex(p_run.nonce);
  end;

  function binding_matches(p_run chess_sync_run%rowtype, p_job user_scheduler_jobs%rowtype) return boolean is
  begin
    if p_job.comments=job_binding(p_run) and p_job.job_name=p_run.job_name
       and p_job.job_type='STORED_PROCEDURE' and p_job.job_action=c_action
       and p_job.number_of_arguments=2 and p_job.repeat_interval is null
       and p_job.program_name is null and p_job.schedule_name is null and p_job.event_queue_name is null
       and p_job.destination is null and p_job.credential_name is null
       and p_job.start_date between p_run.created_at and systimestamp and p_job.auto_drop='FALSE' then
      return true;
    end if;
    return false;
  end;

  function definition_matches(p_run chess_sync_run%rowtype, p_job user_scheduler_jobs%rowtype) return boolean is
    l_arguments number;
    l_matches number;
  begin
    if not binding_matches(p_run,p_job) then return false; end if;
    select count(*), count(case
      when argument_position=1 and value=rawtohex(p_run.run_id) then 1
      when argument_position=2 and value=rawtohex(p_run.nonce) then 1
      end) into l_arguments,l_matches
      from user_scheduler_job_args where job_name=p_run.job_name;
    if l_arguments=2 and l_matches=2 and p_job.max_runs=1
       and p_job.restartable='FALSE' and p_job.logging_level=c_logging_full then
      return true;
    end if;
    return false;
  end;

  function pre_attempt_job(p_run chess_sync_run%rowtype, p_job user_scheduler_jobs%rowtype) return boolean is
    l_mismatch number;
    l_evidence number;
  begin
    if not binding_matches(p_run,p_job) then return false; end if;
    if p_job.enabled='FALSE' and p_job.state='DISABLED'
       and p_job.run_count=0 and p_job.last_start_date is null then
      select count(*) into l_mismatch from user_scheduler_job_args
       where job_name=p_run.job_name
         and case
           when argument_position=1 and (value is null or value=rawtohex(p_run.run_id)) then 0
           when argument_position=2 and (value is null or value=rawtohex(p_run.nonce)) then 0
           else 1
         end=1;
      select count(*) into l_evidence from (
        select job_name from user_scheduler_running_jobs where job_name=p_run.job_name
        union all
        select job_name from user_scheduler_job_run_details
         where job_name=p_run.job_name and log_date>=p_run.created_at
      );
      return l_mismatch=0 and l_evidence=0;
    end if;
    return false;
  end;

  procedure mark_attempt(p_id raw) is
    pragma autonomous_transaction;
  begin
    update chess_sync_dispatch set enable_attempted_at=systimestamp
      where run_id=p_id and enable_attempted_at is null;
    if sql%rowcount<>1 then
      rollback;
      raise_application_error(-20171,'Scheduler enablement has already been attempted.');
    end if;
    commit;
  end;

  procedure prepare_job(p_run chess_sync_run%rowtype) is
    pragma autonomous_transaction;
    l_job user_scheduler_jobs%rowtype;
  begin
    begin
      select * into l_job from user_scheduler_jobs where job_name=p_run.job_name;
    exception
      when no_data_found then
        dbms_scheduler.create_job(job_name=>p_run.job_name, job_type=>'STORED_PROCEDURE',
          job_action=>c_action, number_of_arguments=>2, start_date=>systimestamp,
          repeat_interval=>null, enabled=>false, auto_drop=>false, comments=>job_binding(p_run));
        select * into l_job from user_scheduler_jobs where job_name=p_run.job_name;
    end;
    if not pre_attempt_job(p_run,l_job) then
      raise_application_error(-20172,'Scheduler job binding requires administrator review.');
    end if;
    dbms_scheduler.set_job_argument_value(p_run.job_name,1,rawtohex(p_run.run_id));
    dbms_scheduler.set_job_argument_value(p_run.job_name,2,rawtohex(p_run.nonce));
    dbms_scheduler.set_attribute(p_run.job_name,'max_runs',1);
    dbms_scheduler.set_attribute(p_run.job_name,'restartable',false);
    dbms_scheduler.set_attribute(p_run.job_name,'logging_level',dbms_scheduler.logging_full);
    select * into l_job from user_scheduler_jobs where job_name=p_run.job_name;
    if not definition_matches(p_run,l_job) or nvl(l_job.enabled,'?')<>'FALSE' then
      raise_application_error(-20172,'Scheduler job definition requires administrator review.');
    end if;
    commit;
  exception
    when others then rollback; raise;
  end;

  procedure enable_job(p_run chess_sync_run%rowtype) is
    pragma autonomous_transaction;
    l_job user_scheduler_jobs%rowtype;
  begin
    select * into l_job from user_scheduler_jobs where job_name=p_run.job_name;
    if not definition_matches(p_run,l_job) or not pre_attempt_job(p_run,l_job) then
      raise_application_error(-20172,'Scheduler job definition requires administrator review.');
    end if;
    dbms_scheduler.enable(p_run.job_name);
    commit;
  exception
    when others then rollback; raise;
  end;

  procedure fence_job(p_run chess_sync_run%rowtype, p_drop boolean, p_pre_attempt boolean default false) is
    pragma autonomous_transaction;
    l_job user_scheduler_jobs%rowtype;
  begin
    select * into l_job from user_scheduler_jobs where job_name=p_run.job_name;
    if p_pre_attempt then
      if not pre_attempt_job(p_run,l_job) then
        raise_application_error(-20172,'Scheduler job binding requires administrator review.');
      end if;
    elsif not definition_matches(p_run,l_job) then
      raise_application_error(-20172,'Scheduler job definition requires administrator review.');
    end if;
    if p_drop then
      if nvl(l_job.enabled,'?')<>'FALSE' then
        raise_application_error(-20172,'Scheduler job must be disabled before cleanup.');
      end if;
      dbms_scheduler.drop_job(p_run.job_name,force=>false);
    else
      dbms_scheduler.disable(p_run.job_name,force=>false);
    end if;
    commit;
  exception
    when others then rollback; raise;
  end;

  procedure reconcile_run(p_id raw, p_operator_fence boolean default false) is
    l_run chess_sync_run%rowtype;
    l_job user_scheduler_jobs%rowtype;
    l_exists boolean := true;
    l_running number;
    l_completed number;
    l_mark timestamp with time zone;
    l_reason varchar2(500);
    l_terminal boolean;
    l_can_fence boolean;
    l_partial_job boolean := false;
  begin
    select * into l_run from chess_sync_run where run_id=p_id for update wait 2;
    select enable_attempted_at into l_mark from chess_sync_dispatch where run_id=p_id;
    l_terminal := l_run.state in ('SUCCEEDED','FAILED','PARTIAL');
    begin
      select * into l_job from user_scheduler_jobs where job_name=l_run.job_name;
    exception
      when no_data_found then l_exists := false;
    end;
    if l_exists and l_mark is null and not l_terminal then
      l_partial_job := pre_attempt_job(l_run,l_job);
    end if;
    if l_exists and not l_partial_job and not definition_matches(l_run,l_job) then
      if not l_terminal then
        update chess_sync_run set reason='A Scheduler job conflicts with this request. Contact your administrator.'
         where run_id=p_id;
      end if;
      return;
    end if;
    select count(*) into l_running from user_scheduler_running_jobs where job_name=l_run.job_name;
    if l_running<>0 then return; end if;
    l_can_fence := p_operator_fence or (l_exists and l_job.state in
      ('COMPLETED','SUCCEEDED','FAILED','STOPPED','BROKEN'));
    if l_exists and l_job.enabled='TRUE' and l_can_fence and (l_mark is not null or l_terminal) then
      fence_job(l_run,false);
      select * into l_job from user_scheduler_jobs where job_name=l_run.job_name;
      select count(*) into l_running from user_scheduler_running_jobs where job_name=l_run.job_name;
      if l_running<>0 or not definition_matches(l_run,l_job) then return; end if;
    end if;
    if l_exists and nvl(l_job.enabled,'?')<>'FALSE' then return; end if;
    if l_terminal then
      if l_exists then fence_job(l_run,true); end if;
      return;
    end if;

    select count(*) into l_completed from user_scheduler_job_run_details
      where job_name=l_run.job_name and status in ('SUCCEEDED','FAILED','STOPPED')
       and log_date>=l_run.created_at;
    if l_partial_job then
      if p_operator_fence then
        fence_job(l_run,true,p_pre_attempt=>true);
        l_exists := false;
      else
        return;
      end if;
    end if;
    if l_completed>0 or p_operator_fence or (l_mark is null and not l_exists) then
      if l_mark is not null then
        l_reason := 'The background request was interrupted. Review progress and retry.';
      else
        l_reason := 'The background request was never started. Submit it again.';
      end if;
      update chess_sync_run set state=case when imported_count>0 then 'PARTIAL' else 'FAILED' end,
        stage='Finished', finished_at=systimestamp, retryable='Y', reason=l_reason where run_id=p_id;
    elsif l_mark is not null then
      update chess_sync_run set reason='Scheduler confirmation is pending. Contact your administrator if this persists.'
        where run_id=p_id;
    end if;
  end;

  procedure dispatch_run(p_id raw) is
    l_run chess_sync_run%rowtype;
    l_mark timestamp with time zone;
    l_allowed char(1);
    l_enabling boolean := false;
    l_error number;
  begin
    -- Hold the control and run locks across isolated Scheduler calls. Rollback
    -- and withdrawal take the same control lock before fencing submissions.
    select accepting_jobs into l_allowed from chess_sync_control where control_id=1 for update wait 2;
    select * into l_run from chess_sync_run where run_id=p_id for update wait 2;
    if l_run.state not in ('QUEUED','DISPATCHING') then return; end if;
    select enable_attempted_at into l_mark from chess_sync_dispatch where run_id=p_id;
    if l_mark is not null or l_allowed<>'Y' then
      update chess_sync_run set state='DISPATCHING', stage='Awaiting Scheduler confirmation' where run_id=p_id;
      reconcile_run(p_id);
      return;
    end if;
    update chess_sync_run set state='DISPATCHING', stage='Preparing Scheduler job' where run_id=p_id;
    begin
      prepare_job(l_run);
      mark_attempt(p_id);
      l_enabling := true;
      enable_job(l_run);
      update chess_sync_run set state='SUBMITTED', stage='Waiting for background worker' where run_id=p_id;
    exception
      when others then
        l_error := sqlcode;
        update chess_sync_run set stage='Awaiting Scheduler confirmation' where run_id=p_id;
        if not l_enabling or l_error=-27486 then
          reconcile_run(p_id,true);
        else
          reconcile_run(p_id);
        end if;
    end;
  end;

  procedure withdraw is
    l_active number;
  begin
    if sys_context('USERENV','SESSION_USER') not in ('ORAC_CHESS','SYSTEM') then
      raise_application_error(-20173,'Run withdrawal as the Chess schema owner or approved administrator.');
    end if;
    update chess_sync_control set accepting_jobs='N' where control_id=1;
    commit;
    for run in (select run_id from chess_sync_run
                 where state in ('QUEUED','DISPATCHING','SUBMITTED','RUNNING')) loop
      reconcile_run(run.run_id,true);
      commit;
    end loop;
    for run in (select run_id from chess_sync_run where state in ('SUCCEEDED','PARTIAL','FAILED')
                 and job_name in (select job_name from user_scheduler_jobs)) loop
      reconcile_run(run.run_id);
      commit;
    end loop;
    select count(*) into l_active from chess_sync_run where active_owner is not null;
    if l_active<>0 then
      raise_application_error(-20173,'Chess.com requests are still active or uncertain. Reconcile them before withdrawal.');
    end if;
  end;
end chess_sync_dispatch_api;
/
--rollback drop package body orac_chess.chess_sync_dispatch_api;
