-- Author: Clive Bostock
-- Date: 21-Nov-2026
-- Purpose: Exercise all three exact creator-correction blocks with rollback-isolated DEV fixtures.
-- Usage: Approved SYSTEM SQLcl @plugins/orac_chess/db/acceptance/verify_chess_vibes_correction.sql
-- Temporarily detaches only old/new creator references under the singleton lock.
-- No DDL, commits or identity generation; all fixture and original data changes roll back.
-- This embedded immutable migration is checked against its source by the seed-refresh tests.
whenever sqlerror exit failure rollback
whenever oserror exit failure rollback
set define off
set serveroutput on

declare
  l_chess_sql varchar2(32767) := q'~declare
  l_old orac_chess.chess_content_source%rowtype;
  l_new orac_chess.chess_content_source%rowtype;
  l_old_found boolean := false;
  l_new_found boolean := false;
begin
  orac_chess.chess_validation_api.lock_control;
  -- The singleton coordinates with administration APIs; lock both identities in order.
  for r in (
    select creator from orac_chess.chess_content_source
    where creator in ('ChessVibes','Chess Vibes') order by creator for update
  ) loop
    if r.creator='ChessVibes'
    then
      select * into l_old from orac_chess.chess_content_source where creator=r.creator;
      l_old_found := true;
    else
      select * into l_new from orac_chess.chess_content_source where creator=r.creator;
      l_new_found := true;
    end if;
  end loop;
  if not l_old_found
  then
    return;
  end if;
  if l_new_found
  then
    if (l_old.author is null and l_new.author is not null)
      or (l_old.author is not null and l_new.author is null)
      or l_old.author<>l_new.author
      or (l_old.notes is null and l_new.notes is not null)
      or (l_old.notes is not null and l_new.notes is null)
      or dbms_lob.compare(l_old.notes,l_new.notes)<>0
    then
      raise_application_error(-20014,'Chess Vibes correction stopped: existing content sources have conflicting author or notes.');
    end if;
  else
    insert into orac_chess.chess_content_source
      (creator,author,notes,created_on,updated_on,row_version)
    values ('Chess Vibes',l_old.author,l_old.notes,l_old.created_on,systimestamp,l_old.row_version+1);
  end if;
  -- Keep the immediate foreign key enabled by creating/reusing the parent first.
  update orac_chess.chess_video
  set creator='Chess Vibes',updated_on=systimestamp,row_version=row_version+1
  where creator='ChessVibes';
  delete from orac_chess.chess_content_source where creator='ChessVibes';
end;~';
  l_gotham_sql varchar2(32767) := q'~declare
  l_old orac_chess.chess_content_source%rowtype;
  l_new orac_chess.chess_content_source%rowtype;
  l_old_found boolean := false;
  l_new_found boolean := false;
begin
  orac_chess.chess_validation_api.lock_control;
  -- The singleton coordinates with administration APIs; lock both identities in order.
  for r in (
    select creator from orac_chess.chess_content_source
    where creator in ('Gotham Chess','GothamChess') order by creator for update
  ) loop
    if r.creator='Gotham Chess'
    then
      select * into l_old from orac_chess.chess_content_source where creator=r.creator;
      l_old_found := true;
    else
      select * into l_new from orac_chess.chess_content_source where creator=r.creator;
      l_new_found := true;
    end if;
  end loop;
  if not l_old_found
  then
    return;
  end if;
  if l_new_found
  then
    if (l_old.author is null and l_new.author is not null)
      or (l_old.author is not null and l_new.author is null)
      or l_old.author<>l_new.author
      or (l_old.notes is null and l_new.notes is not null)
      or (l_old.notes is not null and l_new.notes is null)
      or dbms_lob.compare(l_old.notes,l_new.notes)<>0
    then
      raise_application_error(-20014,'GothamChess correction stopped: existing content sources have conflicting author or notes.');
    end if;
  else
    insert into orac_chess.chess_content_source
      (creator,author,notes,created_on,updated_on,row_version)
    values ('GothamChess',l_old.author,l_old.notes,l_old.created_on,systimestamp,l_old.row_version+1);
  end if;
  -- Keep the immediate foreign key enabled by creating/reusing the parent first.
  update orac_chess.chess_video
  set creator='GothamChess',updated_on=systimestamp,row_version=row_version+1
  where creator='Gotham Chess';
  delete from orac_chess.chess_content_source where creator='Gotham Chess';
end;~';
  l_centurion_sql varchar2(32767) := q'~declare
  l_old orac_chess.chess_content_source%rowtype;
  l_new orac_chess.chess_content_source%rowtype;
  l_old_found boolean := false;
  l_new_found boolean := false;
begin
  orac_chess.chess_validation_api.lock_control;
  -- The singleton coordinates with administration APIs; lock both identities in order.
  for r in (
    select creator from orac_chess.chess_content_source
    where creator in ('ChessCenturion','Chess Centurion') order by creator for update
  ) loop
    if r.creator='ChessCenturion'
    then
      select * into l_old from orac_chess.chess_content_source where creator=r.creator;
      l_old_found := true;
    else
      select * into l_new from orac_chess.chess_content_source where creator=r.creator;
      l_new_found := true;
    end if;
  end loop;
  if not l_old_found
  then
    return;
  end if;
  if l_new_found
  then
    if (l_old.author is null and l_new.author is not null)
      or (l_old.author is not null and l_new.author is null)
      or l_old.author<>l_new.author
      or (l_old.notes is null and l_new.notes is not null)
      or (l_old.notes is not null and l_new.notes is null)
      or dbms_lob.compare(l_old.notes,l_new.notes)<>0
    then
      raise_application_error(-20014,'Chess Centurion correction stopped: existing content sources have conflicting author or notes.');
    end if;
  else
    insert into orac_chess.chess_content_source
      (creator,author,notes,created_on,updated_on,row_version)
    values ('Chess Centurion',l_old.author,l_old.notes,l_old.created_on,systimestamp,l_old.row_version+1);
  end if;
  -- Keep the immediate foreign key enabled by creating/reusing the parent first.
  update orac_chess.chess_video
  set creator='Chess Centurion',updated_on=systimestamp,row_version=row_version+1
  where creator='ChessCenturion';
  delete from orac_chess.chess_content_source where creator='ChessCenturion';
end;~';
  l_sql varchar2(32767);
  l_old_name varchar2(300);
  l_new_name varchar2(300);
  l_count number;
  l_version number;
  l_creator varchar2(300);
  l_title varchar2(500);
  l_created timestamp with time zone;
  l_changed timestamp with time zone;
  l_description clob;
  l_opening number;
  l_concept number;
  l_created_on constant timestamp with time zone := to_timestamp_tz('2020-01-02 03:04:05 +00:00','YYYY-MM-DD HH24:MI:SS TZH:TZM');
  procedure require(p_ok boolean,p_message varchar2) is
  begin
    if p_ok is null or not p_ok
    then
      raise_application_error(-20999,p_message);
    end if;
  end;
  procedure migrate is
  begin
    execute immediate l_sql;
  end;
  procedure source_row(p_creator varchar2,p_author varchar2 default 'Fixture author',p_notes varchar2 default 'Fixture notes') is
  begin
    insert into orac_chess.chess_content_source(creator,author,notes,created_on,updated_on,row_version)
    values(p_creator,p_author,p_notes,l_created_on,l_created_on,7);
  end;
  procedure video_row is
  begin
    insert into orac_chess.chess_video(video_id,platform,external_video_id,video_url,title,creator,description,duration_seconds,published_on,created_on,updated_on,row_version)
    values(-9832121,'Fixture','creator-correction-fixture','https://example.invalid/creator-correction',
      'Preserve this title',l_old_name,to_clob('Preserve this description'),123,date '2020-01-02',l_created_on,l_created_on,7);
    insert into orac_chess.chess_video_opening(video_id,opening_id) values(-9832121,l_opening);
    insert into orac_chess.chess_video_concept(video_id,concept_id) values(-9832121,l_concept);
  end;
  procedure require_video(p_creator varchar2,p_version number) is
    l_number number;
    l_date date;
    l_external varchar2(255);
    l_url varchar2(2048);
  begin
    select creator,row_version,title,description,duration_seconds,published_on,created_on,updated_on,external_video_id,video_url
    into l_creator,l_version,l_title,l_description,l_number,l_date,l_created,l_changed,l_external,l_url
    from orac_chess.chess_video where video_id=-9832121;
    require(l_creator=p_creator and l_version=p_version and l_title='Preserve this title'
      and dbms_lob.compare(l_description,to_clob('Preserve this description'))=0
      and l_number=123 and l_date=date '2020-01-02' and l_created=l_created_on
      and l_external='creator-correction-fixture' and l_url='https://example.invalid/creator-correction','Video values or identity changed.');
    select count(*) into l_count from orac_chess.chess_video_opening where video_id=-9832121 and opening_id=l_opening;
    require(l_count=1,'Opening link changed.');
    select count(*) into l_count from orac_chess.chess_video_concept where video_id=-9832121 and concept_id=l_concept;
    require(l_count=1,'Concept link changed.');
  end;
begin
  require(user='SYSTEM' and sys_context('userenv','con_name')='FREEPDB1','Wrong DEV fixture target.');
  select count(*) into l_count from orac_chess.chess_video where video_id=-9832121
    or (platform='Fixture' and external_video_id='creator-correction-fixture');
  require(l_count=0,'Fixture video identity occupied; refusing to run.');
  select min(opening_id) into l_opening from orac_chess.chess_opening;
  select min(concept_id) into l_concept from orac_chess.chess_concept;
  require(l_opening is not null and l_concept is not null,'Seeded opening/concept required for link assertions.');
  select count(*) into l_count from all_constraints where owner='ORAC_CHESS'
    and constraint_name='CHS_VID_CREATOR_FK' and status='ENABLED' and deferrable='NOT DEFERRABLE';
  require(l_count=1,'Creator FK must remain enabled and immediate.');
  for scenario in 1..3 loop
    l_old_name := case scenario when 1 then 'ChessVibes' when 2 then 'Gotham Chess' else 'ChessCenturion' end;
    l_new_name := case scenario when 1 then 'Chess Vibes' when 2 then 'GothamChess' else 'Chess Centurion' end;
    l_sql := case scenario when 1 then l_chess_sql when 2 then l_gotham_sql else l_centurion_sql end;
    savepoint correction_acceptance;
    orac_chess.chess_validation_api.lock_control;
    -- Restore all these real rows using the outer rollback, even when an assertion fails.
    update orac_chess.chess_video set creator=null where creator in (l_old_name,l_new_name);
    delete from orac_chess.chess_content_source where creator in (l_old_name,l_new_name);
    savepoint fixture_case;
    migrate;
    select count(*) into l_count from orac_chess.chess_content_source where creator in (l_old_name,l_new_name);
    require(l_count=0,'Neither-existing state must be a no-op.');
    source_row(l_old_name);
    video_row;
    migrate;
    require_video(l_new_name,8);
    require(l_changed>l_created_on,'Corrected video audit time not advanced.');
    select count(*) into l_count from orac_chess.chess_content_source where creator=l_old_name;
    require(l_count=0,'Old parent retained.');
    select created_on,row_version into l_created,l_version from orac_chess.chess_content_source where creator=l_new_name;
    require(l_created=l_created_on and l_version=8,'Target parent creation history not preserved.');
    select count(*) into l_count from orac_chess.chess_content_source
    where creator=l_new_name and author='Fixture author'
      and dbms_lob.compare(notes,to_clob('Fixture notes'))=0;
    require(l_count=1,'Target author or CLOB notes changed.');
    migrate;
    require_video(l_new_name,8);
    select row_version into l_version from orac_chess.chess_content_source where creator=l_new_name;
    require(l_version=8,'Repeat correction changed parent version.');
    rollback to fixture_case;
    source_row(l_old_name,null,null);
    source_row(l_new_name,null,null);
    video_row;
    migrate;
    require_video(l_new_name,8);
    select row_version into l_version from orac_chess.chess_content_source where creator=l_new_name;
    require(l_version=7,'Compatible existing target was overwritten.');
    rollback to fixture_case;
    source_row(l_old_name);
    source_row(l_new_name);
    video_row;
    migrate;
    require_video(l_new_name,8);
    rollback to fixture_case;
    for i in 1..4 loop
      source_row(l_old_name);
      source_row(l_new_name);
      video_row;
      if i=1 then update orac_chess.chess_content_source set author=null where creator=l_new_name;
      elsif i=2 then update orac_chess.chess_content_source set author='Conflicting author' where creator=l_new_name;
      elsif i=3 then update orac_chess.chess_content_source set notes=null where creator=l_new_name;
      else update orac_chess.chess_content_source set notes=to_clob('Conflicting notes') where creator=l_new_name; end if;
      begin
        migrate;
        raise_application_error(-20999,'Conflicting target was accepted.');
      exception
        when others then
          if sqlcode<>-20014 then raise; end if;
      end;
      require_video(l_old_name,7);
      select count(*) into l_count from orac_chess.chess_content_source where creator in (l_old_name,l_new_name);
      require(l_count=2,'Conflict altered parent rows.');
      rollback to fixture_case;
    end loop;
    select count(*) into l_count from all_constraints where owner='ORAC_CHESS'
      and constraint_name='CHS_VID_CREATOR_FK' and status='ENABLED' and deferrable='NOT DEFERRABLE';
    require(l_count=1,'Creator FK state changed.');
    rollback to correction_acceptance;
  end loop;
  dbms_output.put_line('Chess Vibes, GothamChess and Chess Centurion correction fixtures passed; all changes rolled back.');
exception
  when others then
    rollback;
    raise;
end;
/
