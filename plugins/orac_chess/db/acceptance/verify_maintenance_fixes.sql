-- Author: Clive Bostock
-- Date: 20-Nov-2026
-- Description: Verify full video identity and all relationship entrypoints with disposable DEV fixtures.
-- Purpose: Protect save-first validation, required commentary, identity derivation and row-specific unlink semantics.
-- Usage: Approved DEV sql /nolog, conn -name orac-db, @plugins/orac_chess/db/acceptance/verify_maintenance_fixes.sql
-- Fixtures are named and rolled back; no existing row is modified or deleted.
whenever sqlerror exit failure rollback
set define off
set serveroutput on
set sqlblanklines on
declare
  l_prefix varchar2(80) := '__DEV_CHESS_BUGHUNT_'||sys_context('userenv','sessionid');
  l_video number;
  l_other number;
  l_opening number;
  l_gambit number;
  l_concept number;
  l_variation number;
  l_image number;
  l_game number;
  l_comment number;
  l_version number;
  l_new number;
  l_count number;
  l_value varchar2(2048 char);
  l_url varchar2(2048 char);
  l_blob blob;
  l_raw raw(32767) := hextoraw('89504E470D0A1A0A0000000D49484452000000010000000108060000001F15C4890000000D49444154789C63606060F80F00010401005FE5C34B0000000049454E44AE426082');
  l_checks number := 0;
  procedure check_true(p_value boolean,p_message varchar2) is
  begin
    if p_value is null or not p_value then raise_application_error(-20999,p_message); end if;
    l_checks := l_checks+1;
  end;
  procedure expected(p_expected number,p_actual number,p_message varchar2) is
  begin check_true(p_expected=p_actual,p_message||': received '||p_actual); end;
  procedure create_video(p_platform varchar2,p_url varchar2) is
  begin
    l_other := null;
    orac_chess.chess_admin_api.save_video(l_other,null,p_platform,'ignored browser input',p_url,l_prefix,null,null,null,null,l_new);
  end;
  procedure exercise_link(p_method varchar2,p_table varchar2,p_key varchar2,p_id number,p_target number) is
    l_sql varchar2(1000);
    l_before number;
    procedure call_link(p_kind varchar2,p_base number,p_related number,p_observed number) is
    begin
      execute immediate 'begin orac_chess.chess_admin_api.'||p_method||'(:a,:b,:c,'||p_kind||',:d); end;'
        using p_base,p_related,p_observed,out l_new;
    end;
    procedure version_now is
    begin
      execute immediate 'select row_version from orac_chess.'||p_table||' where '||p_key||'=:id' into l_before using p_id;
    end;
  begin
    version_now;
    begin call_link('true',null,p_target,l_before); raise_application_error(-20999,'Unsaved accepted');
    exception when others then expected(-20015,sqlcode,p_method||' unsaved'); end;
    begin call_link('true',p_id,null,l_before); raise_application_error(-20999,'No selection accepted');
    exception when others then expected(-20015,sqlcode,p_method||' empty selection'); end;
    call_link('true',p_id,p_target,l_before);
    check_true(l_new=l_before+1,p_method||' link increments aggregate');
    version_now;
    begin call_link('true',p_id,p_target,l_before); raise_application_error(-20999,'Duplicate link accepted');
    exception when others then expected(-20009,sqlcode,p_method||' duplicate'); end;
    begin call_link('false',p_id,p_target,l_before-1); raise_application_error(-20999,'Stale accepted');
    exception when others then expected(-20001,sqlcode,p_method||' stale'); end;
    call_link('false',p_id,p_target,l_before);
    version_now;
    begin call_link('false',p_id,p_target,l_before); raise_application_error(-20999,'Missing unlink accepted');
    exception when others then expected(-20012,sqlcode,p_method||' repeated unlink'); end;
    call_link('true',p_id,p_target,l_before);
    version_now;
    call_link('false',p_id,p_target,l_before);
  end;
begin
  if user<>'SYSTEM' or sys_context('userenv','con_name')<>'FREEPDB1' then raise_application_error(-20998,'Wrong approved DEV target'); end if;
  savepoint maintenance_fixtures;
  orac_chess.chess_admin_api.save_opening(l_opening,null,l_prefix,'OPENING',null,null,l_version);
  orac_chess.chess_admin_api.save_gambit(l_gambit,null,l_prefix,null,null,'W',l_version);
  orac_chess.chess_admin_api.save_concept(l_concept,null,l_prefix,l_prefix,'OTHER',null,l_version);
  orac_chess.chess_variation_api.save_variation(l_variation,null,l_opening,null,null,null,l_prefix,'MAIN',to_clob('1.e4 e5 *'),null,null,l_version);
  dbms_lob.createtemporary(l_blob,true);
  dbms_lob.writeappend(l_blob,utl_raw.length(l_raw),l_raw);
  orac_chess.chess_image_api.save_image(l_image,null,l_prefix||'.png','image/png',null,'Test pixel',l_blob,l_version);
  create_video('Other','https://example.invalid/'||l_prefix);
  l_video := l_other;
  exercise_link('link_opening_gambit','chess_opening','opening_id',l_opening,l_gambit);
  exercise_link('link_gambit_opening','chess_gambit','gambit_id',l_gambit,l_opening);
  exercise_link('link_concept_opening','chess_concept','concept_id',l_concept,l_opening);
  exercise_link('link_concept_gambit','chess_concept','concept_id',l_concept,l_gambit);
  exercise_link('link_concept_variation','chess_concept','concept_id',l_concept,l_variation);
  exercise_link('link_video_opening','chess_video','video_id',l_video,l_opening);
  exercise_link('link_video_gambit','chess_video','video_id',l_video,l_gambit);
  exercise_link('link_video_concept','chess_video','video_id',l_video,l_concept);
  exercise_link('link_video_variation','chess_video','video_id',l_video,l_variation);
  exercise_link('link_image_opening','chess_image','image_id',l_image,l_opening);
  exercise_link('link_image_gambit','chess_image','image_id',l_image,l_gambit);
  exercise_link('link_image_variation','chess_image','image_id',l_image,l_variation);
  -- URL-sized Unicode values exercise character rather than byte capacity and digest indexing.
  l_url := 'https://example.invalid/'||l_prefix||'/'||rpad(unistr('\00E9'),2048-length('https://example.invalid/'||l_prefix||'/'),unistr('\00E9'));
  create_video('Other',l_url);
  select external_video_id into l_value from orac_chess.chess_video_v where video_id=l_other;
  check_true(length(l_value)=2048 and l_value=l_url,'Full 2048 character Unicode URL retained');
  begin create_video('Other',l_url); raise_application_error(-20999,'Duplicate identity accepted');
  exception when others then expected(-20009,sqlcode,'Full identity duplicate'); end;
  for r in (select 'https://youtu.be/abcdefghijk?t=3' url from dual union all
            select 'https://www.youtube.com/watch?x=1&v=abcdefghijk&t=3' from dual union all
            select 'https://m.youtube.com/shorts/abcdefghijk' from dual union all
            select 'https://youtube.com/embed/abcdefghijk' from dual union all
            select 'https://youtube.com/live/abcdefghijk' from dual) loop
    create_video('YouTube',r.url);
    select external_video_id into l_value from orac_chess.chess_video_v where video_id=l_other;
    check_true(l_value='abcdefghijk','Recognised YouTube URL');
    orac_chess.chess_admin_api.delete_video(l_other,l_new);
  end loop;
  for r in (select 'https://youtu.be/abcdefghijk/extra' url from dual union all
            select 'https://youtube.com/watch?v=abcdefghijk&v=zyxwvutsrqp' from dual union all
            select 'https://youtube.com.evil.invalid/watch?v=abcdefghijk' from dual union all
            select 'https://youtube.com/shorts/abcdefghijkXXX' from dual) loop
    begin create_video('YouTube',r.url); raise_application_error(-20999,'Malformed YouTube URL accepted');
    exception when others then expected(-20014,sqlcode,'Invalid YouTube URL'); end;
  end loop;
  select row_version into l_version from orac_chess.chess_video_v where video_id=l_video;
  orac_chess.chess_admin_api.save_video(l_video,l_version,'YouTube','forged','https://youtu.be/abcdefghijk',l_prefix,null,null,null,null,l_version);
  select external_video_id into l_value from orac_chess.chess_video_v where video_id=l_video;
  check_true(l_value='abcdefghijk','URL/platform change derives identity');
  orac_chess.chess_admin_api.save_video(l_video,l_version,'Other','forged','https://youtu.be/abcdefghijk',l_prefix,null,null,null,null,l_version);
  select external_video_id into l_value from orac_chess.chess_video_v where video_id=l_video;
  check_true(l_value='https://youtu.be/abcdefghijk','Platform-only change derives full URL');
  orac_chess.chess_admin_api.save_video(l_video,l_version,'Other','forged','https://youtu.be/abcdefghijk',l_prefix||' edited',null,null,null,null,l_version);
  select external_video_id into l_value from orac_chess.chess_video_v where video_id=l_video;
  check_true(l_value='https://youtu.be/abcdefghijk','Unchanged URL/platform ignores tampered identity');
  for i in 1..3 loop
    l_comment := null;
    begin
      orac_chess.chess_admin_api.save_commentary(l_comment,null,l_opening,null,null,case when i=1 then null else 'FACT' end,case when i=2 then null else l_prefix end,case when i=3 then null else to_clob('Content') end,l_version);
      raise_application_error(-20999,'Missing commentary required value accepted');
    exception when others then
      expected(-20015,sqlcode,'Commentary required field');
      check_true(instr(sqlerrm,case i when 1 then 'kind' when 2 then 'Title' else 'content' end)>0,'Field-specific commentary message');
    end;
  end loop;
  orac_chess.chess_admin_api.save_commentary(l_comment,null,l_opening,null,null,'FACT',l_prefix,to_clob('Content'),l_version);
  orac_chess.chess_admin_api.save_commentary(l_comment,l_version,l_opening,null,null,'FACT',l_prefix||' edited',to_clob('Edited'),l_version);
  orac_chess.chess_admin_api.delete_commentary(l_comment,l_version);
  -- Exercise real edit/delete entrypoints after removing every fixture relationship.
  select row_version into l_version from orac_chess.chess_variation_v where variation_id=l_variation;
  orac_chess.chess_variation_api.save_variation(l_variation,l_version,l_opening,null,null,null,l_prefix||' edited','MAIN',to_clob('1.e4 e5 *'),null,null,l_version);
  begin orac_chess.chess_variation_api.delete_variation(l_variation,l_version-1); raise_application_error(-20999,'Stale variation delete');
  exception when others then expected(-20001,sqlcode,'Variation stale delete'); end;
  orac_chess.chess_variation_api.delete_variation(l_variation,l_version);
  select row_version into l_version from orac_chess.chess_image_v where image_id=l_image;
  orac_chess.chess_image_api.save_image(l_image,l_version,l_prefix||'.png','image/png','Edited','Test pixel',null,l_version);
  begin orac_chess.chess_image_api.delete_image(l_image,l_version-1); raise_application_error(-20999,'Stale image delete');
  exception when others then expected(-20001,sqlcode,'Image stale delete'); end;
  orac_chess.chess_image_api.delete_image(l_image,l_version);
  select row_version into l_version from orac_chess.chess_concept_v where concept_id=l_concept;
  orac_chess.chess_admin_api.save_concept(l_concept,l_version,l_prefix,l_prefix||' edited','OTHER',null,l_version);
  begin orac_chess.chess_admin_api.delete_concept(l_concept,l_version-1); raise_application_error(-20999,'Stale concept delete');
  exception when others then expected(-20001,sqlcode,'Concept stale delete'); end;
  orac_chess.chess_admin_api.delete_concept(l_concept,l_version);
  select row_version into l_version from orac_chess.chess_gambit_v where gambit_id=l_gambit;
  orac_chess.chess_admin_api.save_gambit(l_gambit,l_version,l_prefix||' edited',null,l_version);
  begin orac_chess.chess_admin_api.delete_gambit(l_gambit,l_version-1); raise_application_error(-20999,'Stale gambit delete');
  exception when others then expected(-20001,sqlcode,'Gambit stale delete'); end;
  orac_chess.chess_admin_api.delete_gambit(l_gambit,l_version);
  select row_version into l_version from orac_chess.chess_opening_v where opening_id=l_opening;
  orac_chess.chess_admin_api.save_opening(l_opening,l_version,l_prefix||' edited','OPENING',null,null,l_version);
  begin orac_chess.chess_admin_api.delete_opening(l_opening,l_version-1); raise_application_error(-20999,'Stale opening delete');
  exception when others then expected(-20001,sqlcode,'Opening stale delete'); end;
  orac_chess.chess_admin_api.delete_opening(l_opening,l_version);
  orac_chess.chess_game_api.save_game(l_game,null,'Fixture white','Fixture black',l_prefix,null,null,'*',null,null,to_clob('1.e4 e5 *'),null,null,l_version);
  orac_chess.chess_game_api.save_game(l_game,l_version,'Edited white','Fixture black',l_prefix,null,null,'*',null,null,to_clob('1.e4 e5 *'),null,null,l_version);
  begin orac_chess.chess_game_api.delete_game(l_game,l_version-1); raise_application_error(-20999,'Stale game delete');
  exception when others then expected(-20001,sqlcode,'Game stale delete'); end;
  orac_chess.chess_game_api.delete_game(l_game,l_version);
  orac_chess.chess_admin_api.save_content_source(null,null,l_prefix,'Fixture author',null,l_version);
  orac_chess.chess_admin_api.save_content_source(l_prefix,l_version,l_prefix,'Edited author',to_clob('Edited notes'),l_version);
  begin orac_chess.chess_admin_api.delete_content_source(l_prefix,l_version-1); raise_application_error(-20999,'Stale source delete');
  exception when others then expected(-20001,sqlcode,'Content source stale delete'); end;
  orac_chess.chess_admin_api.delete_content_source(l_prefix,l_version);
  rollback to maintenance_fixtures;
  dbms_lob.freetemporary(l_blob);
  select count(*) into l_count from orac_chess.chess_opening_v where name like l_prefix||'%';
  check_true(l_count=0,'Caller rollback removes fixtures');
  dbms_output.put_line('CHESS_MAINTENANCE_FIXES_PASSED checks='||l_checks);
exception when others then rollback; raise;
end;
/
rollback;
exit
