--liquibase formatted sql
-- Author: clive
-- Date: 02-Nov-2026
-- Description: Installs the Chess administration contract.
-- Purpose: Add approved private maintenance objects without changing baseline history.
-- Usage: Managed plugin deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_eco_ext_chess_admin_tapi_package_body context:plugin,prod labels:plugin stripComments:false runAlways:true runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_admin_tapi as
  procedure save_opening(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_parent_opening_id in number, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    chess_validation_api.validate_opening(p_id,p_parent_opening_id);
    if p_id is null
    then
      insert into chess_opening (name, opening_type, description, parent_opening_id)
      values (p_name, p_opening_type, p_description, p_parent_opening_id) returning opening_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_opening where opening_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_opening set name=p_name, opening_type=p_opening_type, description=p_description, parent_opening_id=p_parent_opening_id, row_version=row_version+1
      where opening_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_opening_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_parent_opening_id in number, p_eco_codes in varchar2, p_new_version out number) is
    l_code varchar2(3);
    l_count number;
    l_seen varchar2(32767) := ':';
    l_pos pls_integer := 1;
    l_end pls_integer;
  begin
    savepoint chess_opening_and_eco;
    -- Validate the complete set before changing the subject or its links.
    if p_eco_codes is not null then
      if not regexp_like(p_eco_codes, '^[A-E][0-9][0-9](:[A-E][0-9][0-9])*$', 'c') then
        raise_application_error(-20014, 'Invalid ECO code selection.');
      end if;
      loop
        l_end := instr(p_eco_codes, ':', l_pos);
        if l_end = 0 then l_end := length(p_eco_codes) + 1; end if;
        l_code := substr(p_eco_codes, l_pos, l_end - l_pos);
        if instr(l_seen, ':' || l_code || ':') > 0 then
          raise_application_error(-20009, 'Duplicate ECO code selection.');
        end if;
        select count(*) into l_count from chess_eco_code where eco_code = l_code;
        if l_count = 0 then
          raise_application_error(-20013, 'A selected ECO code does not exist.');
        end if;
        l_seen := l_seen || l_code || ':';
        exit when l_end > length(p_eco_codes);
        l_pos := l_end + 1;
      end loop;
    end if;
    save_opening(p_id,p_expected_version,p_name,p_opening_type,p_description,p_parent_opening_id,p_new_version);
    delete from chess_opening_eco
     where opening_id = p_id and instr(l_seen, ':' || eco_code || ':') = 0;
    l_pos := 1;
    while l_pos < length(l_seen) loop
      l_end := instr(l_seen, ':', l_pos + 1);
      l_code := substr(l_seen, l_pos + 1, l_end - l_pos - 1);
      insert into chess_opening_eco (opening_id, eco_code)
      select p_id, l_code from dual
       where not exists (select 1 from chess_opening_eco where opening_id = p_id and eco_code = l_code);
      l_pos := l_end;
    end loop;
  exception
    when others then
      rollback to chess_opening_and_eco;
      raise;
  end;
  procedure delete_opening(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_opening where opening_id=p_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    delete from chess_opening where opening_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_gambit(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    if p_id is null
    then
      insert into chess_gambit (name, description)
      values (p_name, p_description) returning gambit_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_gambit where gambit_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_gambit set name=p_name, description=p_description, row_version=row_version+1
      where gambit_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_gambit_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_eco_codes in varchar2, p_new_version out number) is
    l_code varchar2(3);
    l_count number;
    l_seen varchar2(32767) := ':';
    l_pos pls_integer := 1;
    l_end pls_integer;
  begin
    savepoint chess_gambit_and_eco;
    -- Validate the complete set before changing the subject or its links.
    if p_eco_codes is not null then
      if not regexp_like(p_eco_codes, '^[A-E][0-9][0-9](:[A-E][0-9][0-9])*$', 'c') then
        raise_application_error(-20014, 'Invalid ECO code selection.');
      end if;
      loop
        l_end := instr(p_eco_codes, ':', l_pos);
        if l_end = 0 then l_end := length(p_eco_codes) + 1; end if;
        l_code := substr(p_eco_codes, l_pos, l_end - l_pos);
        if instr(l_seen, ':' || l_code || ':') > 0 then
          raise_application_error(-20009, 'Duplicate ECO code selection.');
        end if;
        select count(*) into l_count from chess_eco_code where eco_code = l_code;
        if l_count = 0 then
          raise_application_error(-20013, 'A selected ECO code does not exist.');
        end if;
        l_seen := l_seen || l_code || ':';
        exit when l_end > length(p_eco_codes);
        l_pos := l_end + 1;
      end loop;
    end if;
    save_gambit(p_id,p_expected_version,p_name,p_description,p_new_version);
    delete from chess_gambit_eco
     where gambit_id = p_id and instr(l_seen, ':' || eco_code || ':') = 0;
    l_pos := 1;
    while l_pos < length(l_seen) loop
      l_end := instr(l_seen, ':', l_pos + 1);
      l_code := substr(l_seen, l_pos + 1, l_end - l_pos - 1);
      insert into chess_gambit_eco (gambit_id, eco_code)
      select p_id, l_code from dual
       where not exists (select 1 from chess_gambit_eco where gambit_id = p_id and eco_code = l_code);
      l_pos := l_end;
    end loop;
  exception
    when others then
      rollback to chess_gambit_and_eco;
      raise;
  end;
  procedure delete_gambit(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_gambit where gambit_id=p_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    delete from chess_gambit where gambit_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_concept(p_id in out number, p_expected_version in number, p_concept_code in varchar2, p_name in varchar2, p_category_code in varchar2, p_description in clob, p_new_version out number) is
    l_order number;
    l_difficulty varchar2(20);
  begin
    if p_id is not null then
      select learning_order,difficulty_code into l_order,l_difficulty from chess_concept where concept_id=p_id;
    end if;
    save_concept(p_id,p_expected_version,p_concept_code,p_name,p_category_code,p_description,l_order,l_difficulty,p_new_version);
  exception when no_data_found then raise_application_error(-20008,'Record does not exist.');
  end;
  procedure save_concept(p_id in out number, p_expected_version in number, p_concept_code in varchar2, p_name in varchar2, p_category_code in varchar2, p_description in clob, p_learning_order in number, p_difficulty_code in varchar2, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    if p_id is null
    then
      insert into chess_concept (concept_code, name, category_code, description, learning_order, difficulty_code)
      values (p_concept_code, p_name, p_category_code, p_description, p_learning_order, p_difficulty_code) returning concept_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_concept where concept_id=p_id for update;
      declare l_code varchar2(100);
      begin
        select concept_code into l_code from chess_concept where concept_id=p_id;
        if l_code != p_concept_code then raise_application_error(-20014,'Concept codes are immutable.'); end if;
      end;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_concept set concept_code=p_concept_code, name=p_name, category_code=p_category_code, description=p_description, learning_order=p_learning_order, difficulty_code=p_difficulty_code, row_version=row_version+1
      where concept_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure delete_concept(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_concept where concept_id=p_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    delete from chess_concept where concept_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_video(p_id in out number, p_expected_version in number, p_platform in varchar2, p_external_video_id in varchar2, p_video_url in varchar2, p_title in varchar2, p_creator in varchar2, p_description in clob, p_duration_seconds in number, p_published_on in date, p_new_version out number) is
    l_version number;
    l_external varchar2(2048 char);
    l_old_url chess_video.video_url%type;
    l_old_platform chess_video.platform%type;
    l_old_external chess_video.external_video_id%type;
    l_duplicate number;
    l_offset_count number;
    function derived_identity return varchar2 is
      l_id varchar2(2048 char);
    begin
      if lower(trim(p_platform)) <> 'youtube'
      then
        return p_video_url;
      end if;
      l_id := chess_validation_api.youtube_video_id(p_video_url);
      return l_id;
    end derived_identity;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    chess_validation_api.validate_url(p_video_url);
    if trim(p_platform) is null then raise_application_error(-20015, 'Platform is required.'); end if;
    if p_video_url is null then raise_application_error(-20015, 'Video URL is required.'); end if;
    if trim(p_title) is null then raise_application_error(-20015, 'Title is required.'); end if;
    if length(p_video_url)>2048 then raise_application_error(-20016, 'Video URL must be at most 2048 characters.'); end if;
    if p_id is not null
    then
      select row_version,video_url,platform,external_video_id into l_version,l_old_url,l_old_platform,l_old_external
      from chess_video where video_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
    end if;
    if p_id is not null and p_video_url=l_old_url and p_platform=l_old_platform
    then
      l_external := l_old_external;
    else
      if p_id is not null and chess_video_playback.supports_start(p_platform,p_video_url)=0 then
        select count(*) into l_offset_count from (
          select 1 from chess_video_opening where video_id=p_id and start_offset_seconds is not null
          union all select 1 from chess_video_gambit where video_id=p_id and start_offset_seconds is not null
          union all select 1 from chess_video_concept where video_id=p_id and start_offset_seconds is not null
          union all select 1 from chess_video_variation where video_id=p_id and start_offset_seconds is not null
        );
        if l_offset_count>0 then
          raise_application_error(-20017, 'Clear the start times on this video''s links before changing its platform or URL.');
        end if;
      end if;
      l_external := derived_identity;
    end if;
    -- Compare full values; a hash match never aliases or merges two videos.
    select count(*) into l_duplicate from chess_video
    where platform=p_platform and external_video_id=l_external and (p_id is null or video_id<>p_id);
    if l_duplicate>0 then raise_application_error(-20009, 'A video with this platform and identity already exists.'); end if;
    if p_id is null
    then
      insert into chess_video (platform, external_video_id, video_url, title, creator, description, duration_seconds, published_on)
      values (p_platform, l_external, p_video_url, p_title, p_creator, p_description, p_duration_seconds, p_published_on) returning video_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_video where video_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_video set platform=p_platform, external_video_id=l_external, video_url=p_video_url, title=p_title, creator=p_creator, description=p_description, duration_seconds=p_duration_seconds, published_on=p_published_on, updated_on=systimestamp, row_version=row_version+1
      where video_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure delete_video(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_video where video_id=p_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    delete from chess_video where video_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_commentary(p_id in out number, p_expected_version in number, p_opening_id in number, p_gambit_id in number, p_variation_id in number, p_commentary_kind in varchar2, p_title in varchar2, p_content in clob, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    if trim(p_commentary_kind) is null then raise_application_error(-20015, 'Commentary kind is required.'); end if;
    if trim(p_title) is null then raise_application_error(-20015, 'Title is required.'); end if;
    if p_content is null or dbms_lob.getlength(p_content)=0 then raise_application_error(-20015, 'Commentary content is required.'); end if;
    if p_opening_id is null and p_gambit_id is null and p_variation_id is null
    then raise_application_error(-20015, 'Choose an opening, gambit or variation for this commentary.'); end if;
    if p_id is null
    then
      insert into chess_commentary (opening_id, gambit_id, variation_id, commentary_kind, title, content)
      values (p_opening_id, p_gambit_id, p_variation_id, p_commentary_kind, p_title, p_content) returning commentary_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_commentary where commentary_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_commentary set opening_id=p_opening_id, gambit_id=p_gambit_id, variation_id=p_variation_id, commentary_kind=p_commentary_kind, title=p_title, content=p_content, row_version=row_version+1
      where commentary_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure delete_commentary(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_commentary where commentary_id=p_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    delete from chess_commentary where commentary_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure insert_game(
    p_white_player varchar2, p_black_player varchar2, p_event_name varchar2, p_site varchar2,
    p_game_date date, p_result_code varchar2, p_eco_code varchar2, p_opening_id number,
    p_pgn clob, p_source_url varchar2, p_commentary clob, p_owner varchar2, p_key varchar2,
    p_id out number, p_version out number
  ) is
  begin
    insert into chess_game(
      white_player,black_player,event_name,site,game_date,result_code,eco_code,opening_id,pgn,
      source_url,commentary,import_owner,provider_key
    ) values (
      p_white_player,p_black_player,p_event_name,p_site,p_game_date,p_result_code,p_eco_code,
      p_opening_id,p_pgn,p_source_url,p_commentary,p_owner,p_key
    ) returning game_id,row_version into p_id,p_version;
  end;

  procedure save_game(p_id in out number, p_expected_version in number, p_white_player in varchar2, p_black_player in varchar2, p_event_name in varchar2, p_site in varchar2, p_game_date in date, p_result_code in varchar2, p_eco_code in varchar2, p_opening_id in number, p_pgn in clob, p_source_url in varchar2, p_commentary in clob, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    chess_validation_api.validate_pgn(p_pgn, false);
    chess_validation_api.validate_url(p_source_url);
    if p_id is null
    then
      insert_game(p_white_player,p_black_player,p_event_name,p_site,p_game_date,p_result_code,
        p_eco_code,p_opening_id,p_pgn,p_source_url,p_commentary,null,null,p_id,p_new_version);
    else
      select row_version into l_version from chess_game
      where game_id=p_id and (import_owner is null or import_owner=chess_request_owner)
      for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_game set white_player=p_white_player, black_player=p_black_player, event_name=p_event_name, site=p_site, game_date=p_game_date, result_code=p_result_code, eco_code=p_eco_code, opening_id=p_opening_id, pgn=p_pgn, source_url=p_source_url, commentary=p_commentary, row_version=row_version+1
      where game_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  function import_provider_game(p_owner varchar2, p_key varchar2, p_pgn clob, p_source_url varchar2) return boolean is
    l_game_id number;
    l_version number;
    l_count number;
    l_headers chess_validation_api.game_headers;
    l_eco varchar2(3);
    l_opening_id number;
  begin
    savepoint chess_provider_import;
    chess_validation_api.lock_control;
    select count(*) into l_count
      from chess_game
     where (import_owner = p_owner and provider_key = p_key)
        or (import_owner is null and provider_key is null and
            (source_url = 'https://www.chess.com/game/' || p_key or source_url=p_source_url));
    if l_count <> 0 then return false; end if;

    l_headers := chess_validation_api.import_headers(p_pgn);
    if l_headers.result_code is null or l_headers.result_code not in ('1-0','0-1','1/2-1/2')
       or l_headers.white_player is null or l_headers.black_player is null then
      raise_application_error(-20167,'The game PGN lacks completed-game metadata.');
    end if;
    chess_validation_api.validate_url(p_source_url);
    select max(eco_code) into l_eco
      from chess_eco_code where eco_code=l_headers.eco_code;
    select case when count(*)=1 then min(opening_id) end into l_opening_id
      from chess_opening_eco where eco_code=l_eco;

    insert_game(l_headers.white_player,l_headers.black_player,l_headers.event_name,l_headers.site,
      l_headers.game_date,l_headers.result_code,l_eco,l_opening_id,p_pgn,p_source_url,null,
      p_owner,p_key,l_game_id,l_version);
    return true;
  exception
    when dup_val_on_index then
      rollback to chess_provider_import;
      return false;
    when others then
      rollback to chess_provider_import;
      raise;
  end;

  procedure delete_game(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_game
      where game_id=p_id and (import_owner is null or import_owner=chess_request_owner)
      for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    delete from chess_game where game_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_variation(p_id in out number, p_expected_version in number, p_opening_id in number, p_gambit_id in number, p_parent_variation_id in number, p_branch_ply in number, p_name in varchar2, p_line_kind in varchar2, p_pgn in clob, p_starting_fen in varchar2, p_annotation in clob, p_new_version out number) is
    l_is_insert boolean := p_id is null;
    l_version number;
    l_fen varchar2(200);
    l_parent clob;
    l_count number;
    l_opening_id number;
    l_gambit_id number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    if p_id is not null
    then
      select opening_id,gambit_id into l_opening_id,l_gambit_id
      from chess_variation where variation_id=p_id for update;
      if nvl(l_opening_id,-1)<>nvl(p_opening_id,-1)
         or nvl(l_gambit_id,-1)<>nvl(p_gambit_id,-1)
      then
        raise_application_error(-20022,'Ordinary maintenance cannot change variation ownership.');
      end if;
    end if;
    if (p_opening_id is null and p_gambit_id is null) or (p_opening_id is not null and p_gambit_id is not null)
    then
      raise_application_error(-20022,'Choose exactly one owner opening or gambit.');
    end if;
    if p_opening_id is not null
    then
      select row_version into l_version from chess_opening where opening_id=p_opening_id for update;
    else
      select row_version into l_version from chess_gambit where gambit_id=p_gambit_id for update;
    end if;
    if p_parent_variation_id is not null
    then
      if p_starting_fen is not null
      then
        raise_application_error(-20023,'Only a root variation may define a starting FEN.');
      end if;
      select count(*) into l_count from (
        select variation_id from chess_variation start with variation_id=p_parent_variation_id
        connect by nocycle prior parent_variation_id=variation_id
      ) where variation_id=p_id;
      if l_count>0
      then
        raise_application_error(-20024,'A variation cannot contain a hierarchy cycle.');
      end if;
      select pgn into l_parent from chess_variation where variation_id=p_parent_variation_id
        and (opening_id=p_opening_id or gambit_id=p_gambit_id) for update;
      select starting_fen into l_fen from chess_variation where parent_variation_id is null
        start with variation_id=p_parent_variation_id connect by nocycle prior parent_variation_id=variation_id;
      if p_line_kind = 'CONTINUATION'
      then
        chess_validation_api.validate_continuation(l_parent,p_pgn,p_branch_ply,l_fen);
      else
        chess_validation_api.validate_branch(l_parent,p_pgn,p_branch_ply,l_fen);
      end if;
    else
      l_fen := p_starting_fen;
    end if;
    chess_validation_api.validate_pgn(p_pgn,true,l_fen);
    if p_id is null
    then
      insert into chess_variation (opening_id, gambit_id, parent_variation_id, branch_ply, name, line_kind, pgn, starting_fen, annotation)
      values (p_opening_id, p_gambit_id, p_parent_variation_id, p_branch_ply, p_name, p_line_kind, p_pgn, p_starting_fen, p_annotation) returning variation_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_variation where variation_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_variation set opening_id=p_opening_id, gambit_id=p_gambit_id, parent_variation_id=p_parent_variation_id, branch_ply=p_branch_ply, name=p_name, line_kind=p_line_kind, pgn=p_pgn, starting_fen=p_starting_fen, annotation=p_annotation, row_version=row_version+1
      where variation_id=p_id returning row_version into p_new_version;
    end if;
    -- A newly allocated PK cannot already have descendants under immediate FKs.
    -- The control lock plus own PGN, parent edge/owner and inherited-root checks
    -- above preserve the valid-tree invariant without revisiting unchanged siblings.
    -- Existing-node updates can invalidate retained descendants and must validate all.
    if not l_is_insert
    then
      chess_validation_api.validate_variation_tree(p_id);
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_variation_with_eco(p_id in out number, p_expected_version in number, p_opening_id in number, p_gambit_id in number, p_parent_variation_id in number, p_branch_ply in number, p_name in varchar2, p_line_kind in varchar2, p_pgn in clob, p_starting_fen in varchar2, p_annotation in clob, p_eco_codes in varchar2, p_new_version out number) is
    l_code varchar2(3);
    l_count number;
    l_seen varchar2(32767) := ':';
    l_pos pls_integer := 1;
    l_end pls_integer;
  begin
    savepoint chess_variation_and_eco;
    -- Validate the complete set before changing the subject or its links.
    if p_eco_codes is not null then
      if not regexp_like(p_eco_codes, '^[A-E][0-9][0-9](:[A-E][0-9][0-9])*$', 'c') then
        raise_application_error(-20014, 'Invalid ECO code selection.');
      end if;
      loop
        l_end := instr(p_eco_codes, ':', l_pos);
        if l_end = 0 then l_end := length(p_eco_codes) + 1; end if;
        l_code := substr(p_eco_codes, l_pos, l_end - l_pos);
        if instr(l_seen, ':' || l_code || ':') > 0 then
          raise_application_error(-20009, 'Duplicate ECO code selection.');
        end if;
        select count(*) into l_count from chess_eco_code where eco_code = l_code;
        if l_count = 0 then
          raise_application_error(-20013, 'A selected ECO code does not exist.');
        end if;
        l_seen := l_seen || l_code || ':';
        exit when l_end > length(p_eco_codes);
        l_pos := l_end + 1;
      end loop;
    end if;
    save_variation(p_id,p_expected_version,p_opening_id,p_gambit_id,p_parent_variation_id,p_branch_ply,p_name,p_line_kind,p_pgn,p_starting_fen,p_annotation,p_new_version);
    delete from chess_variation_eco
     where variation_id = p_id and instr(l_seen, ':' || eco_code || ':') = 0;
    l_pos := 1;
    while l_pos < length(l_seen) loop
      l_end := instr(l_seen, ':', l_pos + 1);
      l_code := substr(l_seen, l_pos + 1, l_end - l_pos - 1);
      insert into chess_variation_eco (variation_id, eco_code)
      select p_id, l_code from dual
       where not exists (select 1 from chess_variation_eco where variation_id = p_id and eco_code = l_code);
      l_pos := l_end;
    end loop;
  exception
    when others then
      rollback to chess_variation_and_eco;
      raise;
  end;
  procedure delete_variation(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_variation where variation_id=p_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    delete from chess_variation where variation_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_image(p_id in out number, p_expected_version in number, p_filename in varchar2, p_mime_type in varchar2, p_description in varchar2, p_accessibility_text in varchar2, p_image_content in blob, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    if p_id is null or p_image_content is not null
    then
      chess_validation_api.validate_image(p_image_content,p_mime_type,p_accessibility_text);
    elsif trim(p_accessibility_text) is null
    then
      raise_application_error(-20005, 'Image alternative text is required.');
    end if;
    if p_id is null
    then
      insert into chess_image (filename, mime_type, description, accessibility_text, image_content)
      values (p_filename, p_mime_type, p_description, p_accessibility_text, p_image_content) returning image_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_image where image_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_image set filename=p_filename, mime_type=case when p_image_content is null then mime_type else p_mime_type end, description=p_description, accessibility_text=p_accessibility_text, image_content=case when p_image_content is null then image_content else p_image_content end, row_version=row_version+1
      where image_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure delete_image(p_id number, p_expected_version number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_image where image_id=p_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    update chess_opening set row_version=row_version+1 where opening_id in
      (select opening_id from chess_image_opening where image_id=p_id);
    update chess_gambit set row_version=row_version+1 where gambit_id in
      (select gambit_id from chess_image_gambit where image_id=p_id);
    update chess_variation set row_version=row_version+1 where variation_id in
      (select variation_id from chess_image_variation where image_id=p_id);
    delete from chess_image_opening where image_id=p_id;
    delete from chess_image_gambit where image_id=p_id;
    delete from chess_image_variation where image_id=p_id;
    delete from chess_image where image_id=p_id;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Record does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode=-2292
      then
        raise_application_error(-20010, 'This record is still referenced. Remove its links first.');
      end if;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_opening_gambit(p_opening_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_opening_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_gambit_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_opening where opening_id=p_opening_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    select row_version into l_version from chess_gambit where gambit_id=p_gambit_id for update;
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_opening_gambit (opening_id,gambit_id) values (p_opening_id,p_gambit_id);
    else
      delete from chess_opening_gambit where opening_id=p_opening_id and gambit_id=p_gambit_id;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_opening set row_version=row_version+1 where opening_id=p_opening_id returning row_version into p_new_version;
    update chess_gambit set row_version=row_version+1 where gambit_id=p_gambit_id;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_concept_opening(p_concept_id number, p_opening_id number, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_concept_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_opening_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_concept where concept_id=p_concept_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    select row_version into l_version from chess_opening where opening_id=p_opening_id for update;
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_concept_opening (concept_id,opening_id) values (p_concept_id,p_opening_id);
    else
      delete from chess_concept_opening where concept_id=p_concept_id and opening_id=p_opening_id;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_concept set row_version=row_version+1 where concept_id=p_concept_id returning row_version into p_new_version;
    update chess_opening set row_version=row_version+1 where opening_id=p_opening_id;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_concept_gambit(p_concept_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_concept_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_gambit_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_concept where concept_id=p_concept_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    select row_version into l_version from chess_gambit where gambit_id=p_gambit_id for update;
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_concept_gambit (concept_id,gambit_id) values (p_concept_id,p_gambit_id);
    else
      delete from chess_concept_gambit where concept_id=p_concept_id and gambit_id=p_gambit_id;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_concept set row_version=row_version+1 where concept_id=p_concept_id returning row_version into p_new_version;
    update chess_gambit set row_version=row_version+1 where gambit_id=p_gambit_id;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_concept_variation(p_concept_id number, p_variation_id number, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_concept_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_variation_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_concept where concept_id=p_concept_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    select row_version into l_version from chess_variation where variation_id=p_variation_id for update;
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_concept_variation (concept_id,variation_id) values (p_concept_id,p_variation_id);
    else
      delete from chess_concept_variation where concept_id=p_concept_id and variation_id=p_variation_id;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_concept set row_version=row_version+1 where concept_id=p_concept_id returning row_version into p_new_version;
    update chess_variation set row_version=row_version+1 where variation_id=p_variation_id;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  -- Table and key names come only from this fixed allowlist. Values are always bound.
  procedure change_video_link(
    p_subject_type varchar2, p_subject_id number, p_expected_subject_version number,
    p_video_id number, p_expected_video_version number, p_check_subject_version boolean,
    p_operation varchar2, p_start_offset_seconds number,
    p_new_subject_version out number, p_new_video_version out number) is
    l_subject_table varchar2(40);
    l_association_table varchar2(40);
    l_subject_key varchar2(40);
    l_subject_version number;
    l_video_version number;
    l_platform chess_video.platform%type;
    l_url chess_video.video_url%type;
    l_duration_seconds chess_video.duration_seconds%type;
    l_old_seconds number;
    l_pair_filter varchar2(100);

    procedure validate_link_start is
    begin
      chess_video_playback.validate_start(l_platform,l_url,p_start_offset_seconds);
      if p_start_offset_seconds is not null and l_duration_seconds is not null
          and p_start_offset_seconds >= l_duration_seconds then
        raise_application_error(-20017,'Start at must be earlier than the video duration.');
      end if;
    end validate_link_start;
  begin
    savepoint chess_video_pair;
    if p_subject_id is null or p_video_id is null then
      raise_application_error(-20015, 'Choose both records before changing the link.');
    end if;
    case p_subject_type
      when 'OPENING' then
        l_subject_table := 'chess_opening'; l_association_table := 'chess_video_opening'; l_subject_key := 'opening_id';
      when 'GAMBIT' then
        l_subject_table := 'chess_gambit'; l_association_table := 'chess_video_gambit'; l_subject_key := 'gambit_id';
      when 'CONCEPT' then
        l_subject_table := 'chess_concept'; l_association_table := 'chess_video_concept'; l_subject_key := 'concept_id';
      when 'VARIATION' then
        l_subject_table := 'chess_variation'; l_association_table := 'chess_video_variation'; l_subject_key := 'variation_id';
      else
        raise_application_error(-20014, 'Choose an opening, gambit, concept or variation.');
    end case;
    chess_validation_api.lock_control;
    select row_version,platform,video_url,duration_seconds
      into l_video_version,l_platform,l_url,l_duration_seconds
      from chess_video where video_id=p_video_id for update;
    chess_validation_api.require_version(l_video_version,p_expected_video_version);
    execute immediate 'select row_version from '||l_subject_table||' where '||l_subject_key||'=:id for update'
      into l_subject_version using p_subject_id;
    if p_check_subject_version then
      chess_validation_api.require_version(l_subject_version,p_expected_subject_version);
    end if;
    l_pair_filter := ' where video_id=:video and '||l_subject_key||'=:subject';
    case p_operation
      when 'LINK' then
        validate_link_start;
        execute immediate 'insert into '||l_association_table||' (video_id,'||l_subject_key||
          ',start_offset_seconds) values (:video,:subject,:seconds)'
          using p_video_id,p_subject_id,p_start_offset_seconds;
      when 'UNLINK' then
        if p_start_offset_seconds is not null then
          raise_application_error(-20017, 'Clear Start at before unlinking.');
        end if;
        execute immediate 'delete from '||l_association_table||l_pair_filter using p_video_id,p_subject_id;
        if sql%rowcount=0 then raise_application_error(-20012, 'The link does not exist.'); end if;
      when 'OFFSET' then
        begin
          execute immediate 'select start_offset_seconds from '||l_association_table||l_pair_filter
            into l_old_seconds using p_video_id,p_subject_id;
        exception
          when no_data_found then raise_application_error(-20012, 'The link does not exist.');
        end;
        validate_link_start;
        if l_old_seconds=p_start_offset_seconds or (l_old_seconds is null and p_start_offset_seconds is null) then
          p_new_subject_version := l_subject_version;
          p_new_video_version := l_video_version;
          return;
        end if;
        execute immediate 'update '||l_association_table||' set start_offset_seconds=:seconds'||l_pair_filter
          using p_start_offset_seconds,p_video_id,p_subject_id;
      else
        raise_application_error(-20011, 'Choose link or unlink.');
    end case;
    update chess_video set row_version=row_version+1, updated_on=systimestamp
      where video_id=p_video_id returning row_version into p_new_video_version;
    execute immediate 'update '||l_subject_table||' set row_version=row_version+1 where '||l_subject_key||'=:id'
      using p_subject_id;
    p_new_subject_version := l_subject_version+1;
  exception
    when no_data_found then
      rollback to chess_video_pair;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_video_pair;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_video_pair;
      raise;
  end change_video_link;

  function video_link_operation(p_link boolean) return varchar2 is
  begin
    if p_link then return 'LINK'; end if;
    if not p_link then return 'UNLINK'; end if;
    return null;
  end;

  procedure link_video_opening(p_video_id number, p_opening_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null) is
    l_subject_version number;
  begin
    change_video_link('OPENING',p_opening_id,null,p_video_id,p_expected_version,false,
      video_link_operation(p_link),p_start_offset_seconds,l_subject_version,p_new_version);
  end;
  procedure link_video_gambit(p_video_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null) is
    l_subject_version number;
  begin
    change_video_link('GAMBIT',p_gambit_id,null,p_video_id,p_expected_version,false,
      video_link_operation(p_link),p_start_offset_seconds,l_subject_version,p_new_version);
  end;
  -- Preserve the reciprocal concept version so open concept forms detect link edits.
  procedure link_video_concept(p_video_id number, p_concept_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null) is
    l_subject_version number;
  begin
    change_video_link('CONCEPT',p_concept_id,null,p_video_id,p_expected_version,false,
      video_link_operation(p_link),p_start_offset_seconds,l_subject_version,p_new_version);
  end;
  procedure link_video_variation(p_video_id number, p_variation_id number, p_expected_version number, p_link boolean, p_new_version out number, p_start_offset_seconds in number default null) is
    l_subject_version number;
  begin
    change_video_link('VARIATION',p_variation_id,null,p_video_id,p_expected_version,false,
      video_link_operation(p_link),p_start_offset_seconds,l_subject_version,p_new_version);
  end;
  procedure link_image_opening(p_image_id number, p_opening_id number, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_image_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_opening_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_image where image_id=p_image_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    select row_version into l_version from chess_opening where opening_id=p_opening_id for update;
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_image_opening (image_id,opening_id) values (p_image_id,p_opening_id);
    else
      delete from chess_image_opening where image_id=p_image_id and opening_id=p_opening_id;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_image set row_version=row_version+1 where image_id=p_image_id returning row_version into p_new_version;
    update chess_opening set row_version=row_version+1 where opening_id=p_opening_id;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_image_gambit(p_image_id number, p_gambit_id number, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_image_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_gambit_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_image where image_id=p_image_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    select row_version into l_version from chess_gambit where gambit_id=p_gambit_id for update;
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_image_gambit (image_id,gambit_id) values (p_image_id,p_gambit_id);
    else
      delete from chess_image_gambit where image_id=p_image_id and gambit_id=p_gambit_id;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_image set row_version=row_version+1 where image_id=p_image_id returning row_version into p_new_version;
    update chess_gambit set row_version=row_version+1 where gambit_id=p_gambit_id;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_image_variation(p_image_id number, p_variation_id number, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_image_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_variation_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_image where image_id=p_image_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    select row_version into l_version from chess_variation where variation_id=p_variation_id for update;
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_image_variation (image_id,variation_id) values (p_image_id,p_variation_id);
    else
      delete from chess_image_variation where image_id=p_image_id and variation_id=p_variation_id;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_image set row_version=row_version+1 where image_id=p_image_id returning row_version into p_new_version;
    update chess_variation set row_version=row_version+1 where variation_id=p_variation_id;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_opening_eco(p_opening_id number, p_eco_code varchar2, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_opening_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_eco_code is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_opening where opening_id=p_opening_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_opening_eco (opening_id,eco_code) values (p_opening_id,p_eco_code);
    else
      delete from chess_opening_eco where opening_id=p_opening_id and eco_code=p_eco_code;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_opening set row_version=row_version+1 where opening_id=p_opening_id returning row_version into p_new_version;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure link_opening_alias(p_opening_id number, p_alias_name varchar2, p_expected_version number, p_link boolean, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_opening_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_alias_name is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_opening where opening_id=p_opening_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    if p_link is null
    then
      raise_application_error(-20011, 'Choose link or unlink.');
    elsif p_link
    then
      insert into chess_opening_alias (opening_id,alias_name) values (p_opening_id,p_alias_name);
    else
      delete from chess_opening_alias where opening_id=p_opening_id and alias_name=p_alias_name;
      if sql%rowcount=0
      then
        raise_application_error(-20012, 'The link does not exist.');
      end if;
    end if;
    update chess_opening set row_version=row_version+1 where opening_id=p_opening_id returning row_version into p_new_version;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008, 'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009, 'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;

  procedure link_gambit_opening(p_gambit_id number,p_opening_id number,p_expected_version number,p_link boolean,p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_link;
    if p_gambit_id is null then raise_application_error(-20015, 'Save this record before changing its links.'); end if;
    if p_opening_id is null then raise_application_error(-20015, 'Choose a related record before confirming the link.'); end if;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_opening where opening_id=p_opening_id for update;
    select row_version into l_version from chess_gambit where gambit_id=p_gambit_id for update;
    chess_validation_api.require_version(l_version,p_expected_version);
    if p_link is null then
      raise_application_error(-20011,'Choose link or unlink.');
    elsif p_link then
      insert into chess_opening_gambit (opening_id,gambit_id) values (p_opening_id,p_gambit_id);
    else
      delete from chess_opening_gambit where opening_id=p_opening_id and gambit_id=p_gambit_id;
      if sql%rowcount=0 then raise_application_error(-20012,'The link does not exist.'); end if;
    end if;
    update chess_opening set row_version=row_version+1 where opening_id=p_opening_id;
    update chess_gambit set row_version=row_version+1 where gambit_id=p_gambit_id returning row_version into p_new_version;
  exception
    when no_data_found then
      rollback to chess_admin_link;
      raise_application_error(-20008,'A linked record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_link;
      raise_application_error(-20009,'This link already exists.');
    when others then
      rollback to chess_admin_link;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_content_source(
    p_original_creator in varchar2, p_expected_version in number,
    p_creator in varchar2, p_author in varchar2, p_notes in clob,
    p_new_version out number) is
    l_version number;
    l_references number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    if trim(p_creator) is null then
      raise_application_error(-20015, 'Creator or Publisher is required.');
    end if;
    if p_original_creator is null then
      insert into chess_content_source (creator, author, notes)
      values (p_creator, p_author, p_notes)
      returning row_version into p_new_version;
    else
      select row_version into l_version from chess_content_source
      where creator = p_original_creator for update;
      chess_validation_api.require_version(l_version, p_expected_version);
      if p_creator != p_original_creator then
        select count(*) into l_references from chess_video
        where creator = p_original_creator;
        if l_references > 0 then
          raise_application_error(-20010,
            'This creator is used by videos. Create a replacement and reassign the videos before renaming.');
        end if;
      end if;
      update chess_content_source
      set creator = p_creator, author = p_author, notes = p_notes,
          updated_on = systimestamp, row_version = row_version + 1
      where creator = p_original_creator
      returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Content source does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A content source with this creator already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode = -2292 then
        raise_application_error(-20010,
          'This creator is used by videos. Create a replacement and reassign the videos before renaming.');
      elsif sqlcode = -12899 then
        raise_application_error(-20016, 'Creator and Author must each be at most 300 characters.');
      elsif sqlcode = -1400 then
        raise_application_error(-20015, 'Creator or Publisher is required.');
      end if;
      raise;
  end save_content_source;

  procedure delete_content_source(p_creator in varchar2, p_expected_version in number) is
    l_version number;
  begin
    savepoint chess_admin_delete;
    chess_validation_api.lock_control;
    select row_version into l_version from chess_content_source
    where creator = p_creator for update;
    chess_validation_api.require_version(l_version, p_expected_version);
    delete from chess_content_source where creator = p_creator;
  exception
    when no_data_found then
      rollback to chess_admin_delete;
      raise_application_error(-20008, 'Content source does not exist.');
    when others then
      rollback to chess_admin_delete;
      if sqlcode = -2292 then
        raise_application_error(-20010,
          'This creator is used by videos. Reassign the videos before deleting the source.');
      end if;
      raise;
  end delete_content_source;
  -- Lock control serialises aggregate mutations before checking both observed versions.
  procedure save_opening(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_strategy in clob, p_parent_opening_id in number, p_new_version out number) is
    l_version number;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    chess_validation_api.validate_opening(p_id,p_parent_opening_id);
    if p_id is null
    then
      insert into chess_opening (name, opening_type, description, strategy, parent_opening_id)
      values (p_name, p_opening_type, p_description, p_strategy, p_parent_opening_id) returning opening_id,row_version into p_id,p_new_version;
    else
      select row_version into l_version from chess_opening where opening_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      update chess_opening set name=p_name, opening_type=p_opening_type, description=p_description, strategy=p_strategy, parent_opening_id=p_parent_opening_id, row_version=row_version+1
      where opening_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_gambit_internal(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_gambit_side in varchar2, p_side_submitted in boolean, p_new_version out number) is
    l_version number;
    l_target_side chess_gambit.gambit_side%type;
  begin
    savepoint chess_admin_save;
    chess_validation_api.lock_control;
    if p_id is null
    then
      insert into chess_gambit (name, description, strategy, gambit_side)
      values (p_name, p_description, p_strategy, p_gambit_side) returning gambit_id,row_version into p_id,p_new_version;
    else
      select row_version,gambit_side into l_version,l_target_side from chess_gambit where gambit_id=p_id for update;
      chess_validation_api.require_version(l_version,p_expected_version);
      if p_side_submitted then
        l_target_side := p_gambit_side;
      end if;
      update chess_gambit set name=p_name, description=p_description, strategy=p_strategy, gambit_side=l_target_side, row_version=row_version+1
      where gambit_id=p_id returning row_version into p_new_version;
    end if;
  exception
    when no_data_found then
      rollback to chess_admin_save;
      raise_application_error(-20008, 'Record does not exist.');
    when dup_val_on_index then
      rollback to chess_admin_save;
      raise_application_error(-20009, 'A record with these details already exists.');
    when others then
      rollback to chess_admin_save;
      if sqlcode=-2291 then
        raise_application_error(-20013,'A selected related record does not exist.');
      elsif sqlcode=-2290 then
        raise_application_error(-20014,'A value violates its allowed category, ownership or format.');
      elsif sqlcode=-12899 then
        raise_application_error(-20016,'A value is longer than the allowed field length.');
      elsif sqlcode=-1400 then
        raise_application_error(-20015,'A required value is missing.');
      end if;
      raise;
  end;
  procedure save_gambit(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_new_version out number) is
  begin
    save_gambit_internal(p_id,p_expected_version,p_name,p_description,p_strategy,null,false,p_new_version);
  end;
  procedure save_gambit(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_gambit_side in varchar2, p_new_version out number) is
  begin
    if p_gambit_side is not null and not regexp_like(p_gambit_side,'^[WB]$','c') then
      raise_application_error(-20014,'Invalid gambit offering side.');
    end if;
    save_gambit_internal(p_id,p_expected_version,p_name,p_description,p_strategy,p_gambit_side,true,p_new_version);
  end;
  procedure save_opening_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_opening_type in varchar2, p_description in clob, p_strategy in clob, p_parent_opening_id in number, p_eco_codes in varchar2, p_new_version out number) is
    l_code varchar2(3);
    l_count number;
    l_seen varchar2(32767) := ':';
    l_pos pls_integer := 1;
    l_end pls_integer;
  begin
    savepoint chess_opening_and_eco;
    -- Validate the complete set before changing the subject or its links.
    if p_eco_codes is not null then
      if not regexp_like(p_eco_codes, '^[A-E][0-9][0-9](:[A-E][0-9][0-9])*$', 'c') then
        raise_application_error(-20014, 'Invalid ECO code selection.');
      end if;
      loop
        l_end := instr(p_eco_codes, ':', l_pos);
        if l_end = 0 then l_end := length(p_eco_codes) + 1; end if;
        l_code := substr(p_eco_codes, l_pos, l_end - l_pos);
        if instr(l_seen, ':' || l_code || ':') > 0 then
          raise_application_error(-20009, 'Duplicate ECO code selection.');
        end if;
        select count(*) into l_count from chess_eco_code where eco_code = l_code;
        if l_count = 0 then
          raise_application_error(-20013, 'A selected ECO code does not exist.');
        end if;
        l_seen := l_seen || l_code || ':';
        exit when l_end > length(p_eco_codes);
        l_pos := l_end + 1;
      end loop;
    end if;
    save_opening(p_id,p_expected_version,p_name,p_opening_type,p_description,p_strategy,p_parent_opening_id,p_new_version);
    delete from chess_opening_eco
     where opening_id = p_id and instr(l_seen, ':' || eco_code || ':') = 0;
    l_pos := 1;
    while l_pos < length(l_seen) loop
      l_end := instr(l_seen, ':', l_pos + 1);
      l_code := substr(l_seen, l_pos + 1, l_end - l_pos - 1);
      insert into chess_opening_eco (opening_id, eco_code)
      select p_id, l_code from dual
       where not exists (select 1 from chess_opening_eco where opening_id = p_id and eco_code = l_code);
      l_pos := l_end;
    end loop;
  exception
    when others then
      rollback to chess_opening_and_eco;
      raise;
  end;
  procedure save_gambit_with_eco_internal(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_gambit_side in varchar2, p_side_submitted in boolean, p_eco_codes in varchar2, p_new_version out number) is
    l_code varchar2(3);
    l_count number;
    l_seen varchar2(32767) := ':';
    l_pos pls_integer := 1;
    l_end pls_integer;
  begin
    savepoint chess_gambit_and_eco;
    -- Validate the complete set before changing the subject or its links.
    if p_eco_codes is not null then
      if not regexp_like(p_eco_codes, '^[A-E][0-9][0-9](:[A-E][0-9][0-9])*$', 'c') then
        raise_application_error(-20014, 'Invalid ECO code selection.');
      end if;
      loop
        l_end := instr(p_eco_codes, ':', l_pos);
        if l_end = 0 then l_end := length(p_eco_codes) + 1; end if;
        l_code := substr(p_eco_codes, l_pos, l_end - l_pos);
        if instr(l_seen, ':' || l_code || ':') > 0 then
          raise_application_error(-20009, 'Duplicate ECO code selection.');
        end if;
        select count(*) into l_count from chess_eco_code where eco_code = l_code;
        if l_count = 0 then
          raise_application_error(-20013, 'A selected ECO code does not exist.');
        end if;
        l_seen := l_seen || l_code || ':';
        exit when l_end > length(p_eco_codes);
        l_pos := l_end + 1;
      end loop;
    end if;
    save_gambit_internal(p_id,p_expected_version,p_name,p_description,p_strategy,p_gambit_side,p_side_submitted,p_new_version);
    delete from chess_gambit_eco
     where gambit_id = p_id and instr(l_seen, ':' || eco_code || ':') = 0;
    l_pos := 1;
    while l_pos < length(l_seen) loop
      l_end := instr(l_seen, ':', l_pos + 1);
      l_code := substr(l_seen, l_pos + 1, l_end - l_pos - 1);
      insert into chess_gambit_eco (gambit_id, eco_code)
      select p_id, l_code from dual
       where not exists (select 1 from chess_gambit_eco where gambit_id = p_id and eco_code = l_code);
      l_pos := l_end;
    end loop;
  exception
    when others then
      rollback to chess_gambit_and_eco;
      raise;
  end;
  procedure save_gambit_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_eco_codes in varchar2, p_new_version out number) is
  begin
    save_gambit_with_eco_internal(p_id,p_expected_version,p_name,p_description,p_strategy,null,false,p_eco_codes,p_new_version);
  end;
  procedure save_gambit_with_eco(p_id in out number, p_expected_version in number, p_name in varchar2, p_description in clob, p_strategy in clob, p_gambit_side in varchar2, p_eco_codes in varchar2, p_new_version out number) is
  begin
    if p_gambit_side is not null and not regexp_like(p_gambit_side,'^[WB]$','c') then
      raise_application_error(-20014,'Invalid gambit offering side.');
    end if;
    save_gambit_with_eco_internal(p_id,p_expected_version,p_name,p_description,p_strategy,p_gambit_side,true,p_eco_codes,p_new_version);
  end;
  procedure set_subject_video_link(p_subject_type in varchar2, p_subject_id in number, p_expected_subject_version in number, p_video_id in number, p_expected_video_version in number, p_link in boolean, p_new_subject_version out number, p_new_video_version out number, p_start_offset_seconds in number default null) is
  begin
    if p_subject_type is null or p_subject_type not in ('OPENING','GAMBIT','CONCEPT') then
      raise_application_error(-20014, 'Choose an opening, gambit or concept.');
    end if;
    change_video_link(p_subject_type,p_subject_id,p_expected_subject_version,p_video_id,p_expected_video_version,true,
      video_link_operation(p_link),p_start_offset_seconds,p_new_subject_version,p_new_video_version);
  end set_subject_video_link;

  procedure set_video_link_offset(
    p_subject_type in varchar2, p_subject_id in number, p_expected_subject_version in number,
    p_video_id in number, p_expected_video_version in number, p_start_offset_seconds in number,
    p_new_subject_version out number, p_new_video_version out number) is
  begin
    change_video_link(p_subject_type,p_subject_id,p_expected_subject_version,p_video_id,p_expected_video_version,true,
      'OFFSET',p_start_offset_seconds,p_new_subject_version,p_new_video_version);
  end set_video_link_offset;

  procedure create_video_for_subject(p_platform in varchar2, p_external_video_id in varchar2, p_video_url in varchar2, p_title in varchar2, p_creator in varchar2, p_description in clob, p_duration_seconds in number, p_published_on in date, p_subject_type in varchar2, p_subject_id in number, p_expected_subject_version in number, p_video_id out number, p_new_subject_version out number, p_new_video_version out number, p_start_offset_seconds in number default null) is
    l_video_id number;
    l_video_version number;
  begin
    savepoint chess_subject_video_create;
    if p_subject_id is null then raise_application_error(-20015, 'Save this record before creating a linked video.'); end if;
    chess_validation_api.lock_control;
    save_video(l_video_id,null,p_platform,p_external_video_id,p_video_url,p_title,p_creator,p_description,p_duration_seconds,p_published_on,l_video_version);
    set_subject_video_link(p_subject_type,p_subject_id,p_expected_subject_version,l_video_id,l_video_version,true,p_new_subject_version,p_new_video_version,p_start_offset_seconds);
    p_video_id := l_video_id;
  exception
    when others then
      rollback to chess_subject_video_create;
      raise;
  end create_video_for_subject;
end chess_admin_tapi;
/
--rollback select 1/0 from dual;
