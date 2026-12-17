-- Author: Clive Bostock
-- Date: 15-Nov-2026
-- Purpose: Verify concept three-way updates, compatibility and many-to-many video links.
-- Usage: In an authorised isolated installed ORAC_CHESS session, set client identifier
-- ORAC_CHESS_CONCEPT_ACCEPTANCE then @plugins/orac_chess/db/acceptance/verify_concept_catalogue.sql
-- Fixture URLs use reserved example.invalid; no external requests are made.
-- This harness never commits and must not be included in installation controllers.
whenever sqlerror exit failure rollback
set serveroutput on
set define off

declare
  l_payload json_object_t;
  l_entries json_array_t;
  l_entry json_object_t;
  l_fields json_object_t;
  l_report clob;
  l_before clob;
  l_id number;
  l_second number;
  l_adopted number;
  l_video_version number;
  l_other_video_version number;
  l_video number;
  l_other_video number;
  l_version number;
  l_next number;
  l_count number;
  l_order number;
  l_difficulty varchar2(20);
  l_description clob;
  l_failed boolean;
  l_started boolean := false;

  procedure require(p_ok boolean,p_message varchar2) is
  begin
    if p_ok is null or not p_ok then raise_application_error(-20000,p_message); end if;
  end;

  function fixture return json_object_t is
  begin
    return json_object_t.parse(q'~{"source_revision":"concept-acceptance-v1","entries":[{"key":"concept_accept_first","kind":"CONCEPT","source_hash":"0000000000000000000000000000000000000000000000000000000000000000","desired":{"fields":{"concept_code":"CONCEPT_ACCEPT_FIRST","name":"__CONCEPT_ACCEPT_FIRST","category_code":"TACTIC","description":"Source definition","learning_order":1,"difficulty_code":"BEGINNER"},"relationships":{"opening_keys":[],"gambit_keys":[],"variation_keys":[]}}},{"key":"concept_accept_second","kind":"CONCEPT","source_hash":"0000000000000000000000000000000000000000000000000000000000000000","desired":{"fields":{"concept_code":"CONCEPT_ACCEPT_SECOND","name":"__CONCEPT_ACCEPT_SECOND","category_code":"STRATEGY","description":"Second definition","learning_order":1,"difficulty_code":"INTERMEDIATE"},"relationships":{"opening_keys":[],"gambit_keys":[],"variation_keys":[]}}},{"key":"concept_accept_adopted","kind":"CONCEPT","source_hash":"0000000000000000000000000000000000000000000000000000000000000000","desired":{"fields":{"concept_code":"CONCEPT_ACCEPT_ADOPTED","name":"__CONCEPT_ACCEPT_ADOPTED","category_code":"TACTIC","description":"Proposed replacement","learning_order":2,"difficulty_code":"BEGINNER"},"relationships":{"opening_keys":[],"gambit_keys":[],"variation_keys":[]}}}]}~');
  end;

  procedure apply is
  begin
    orac_chess.chess_catalogue_api.apply_catalogue(l_payload.to_clob,l_report);
  end;

  procedure first_fields(p_description varchar2,p_order number,p_hash varchar2) is
  begin
    l_entries:=l_payload.get_array('entries');
    l_entry:=treat(l_entries.get(0) as json_object_t);
    l_fields:=l_entry.get_object('desired').get_object('fields');
    l_fields.put('description',p_description); l_fields.put('learning_order',p_order);
    l_entry.put('source_hash',rpad(p_hash,64,p_hash));
  end;
begin
  require(sys_context('USERENV','CURRENT_SCHEMA')='ORAC_CHESS','Use the installed isolated Chess owner schema');
  require(sys_context('USERENV','CLIENT_IDENTIFIER')='ORAC_CHESS_CONCEPT_ACCEPTANCE','Explicit isolated acceptance identifier is required');
  select count(*) into l_count from orac_chess.chess_concept_v where concept_code in ('CONCEPT_ACCEPT_FIRST','CONCEPT_ACCEPT_SECOND','CONCEPT_ACCEPT_ADOPTED');
  require(l_count=0,'Acceptance fixture names already exist');
  select count(*) into l_count from orac_chess.chess_catalogue_entry where catalogue_key like 'concept_accept_%';
  require(l_count=0,'Acceptance fixture ledger keys already exist');
  savepoint concept_acceptance;
  l_started:=true;
  orac_chess.chess_admin_api.save_concept(l_adopted,null,'CONCEPT_ACCEPT_ADOPTED','__CONCEPT_ACCEPT_ADOPTED','TACTIC',to_clob('Pre-existing manual definition'),7,'ADVANCED',l_version);
  l_payload:=fixture;
  -- The real planner uses the same adoption and creation rules without writes.
  orac_chess.chess_catalogue_api.plan_catalogue(l_payload.to_clob,l_report);
  require(json_object_t.parse(l_report).get_number('created')=2,'Planner must recognise both concept creations');
  apply;
  select count(*) into l_count from orac_chess.chess_concept_v where concept_id=l_adopted and learning_order=7 and difficulty_code='ADVANCED' and dbms_lob.compare(description,to_clob('Pre-existing manual definition'))=0;
  require(l_count=1,'Adoption must preserve all pre-existing manual concept fields');
  require(json_object_t.parse(l_report).get_number('adopted')=1,'Existing code must be adopted rather than duplicated');
  select concept_id,row_version into l_id,l_version from orac_chess.chess_concept_v where concept_code='CONCEPT_ACCEPT_FIRST';
  select concept_id into l_second from orac_chess.chess_concept_v where concept_code='CONCEPT_ACCEPT_SECOND';
  select baseline_json into l_before from orac_chess.chess_catalogue_entry where catalogue_key='concept_accept_first';
  apply;
  require(json_object_t.parse(l_report).get_number('ledger_changes')=0,'Repeated source must not rewrite the ledger');
  select count(*) into l_count from orac_chess.chess_concept_v where concept_id=l_id and row_version=l_version;
  require(l_count=1,'Repeated source must retain identity and row version');
  select count(*) into l_count from orac_chess.chess_catalogue_entry where catalogue_key='concept_accept_first' and dbms_lob.compare(baseline_json,l_before)=0;
  require(l_count=1,'Repeated source must retain the baseline bytes');

  first_fields('Corrected source definition',2,'1'); apply;
  select row_version,description,learning_order into l_version,l_description,l_order from orac_chess.chess_concept_v where concept_id=l_id;
  require(l_order=2 and dbms_lob.compare(l_description,to_clob('Corrected source definition'))=0,'Source corrections must update the existing concept');
  -- Existing callers can save the original signature without erasing new metadata.
  orac_chess.chess_admin_api.save_concept(l_id,l_version,'CONCEPT_ACCEPT_FIRST','__CONCEPT_ACCEPT_FIRST','TACTIC',to_clob('Manual definition'),l_next);
  select learning_order,difficulty_code into l_order,l_difficulty from orac_chess.chess_concept_v where concept_id=l_id;
  require(l_order=2 and l_difficulty='BEGINNER','Legacy saves must preserve learning metadata');
  first_fields('Later source definition',3,'2'); apply;
  select row_version,description,learning_order into l_version,l_description,l_order from orac_chess.chess_concept_v where concept_id=l_id;
  require(l_order=3 and dbms_lob.compare(l_description,to_clob('Manual definition'))=0,'Manual prose must survive while untouched order advances');
  require(json_object_t.parse(l_report).get_number('conflicting_record_count')=1,'Manual override must be reported');

  -- Two videos can link both concepts; no foreign ID is assumed or fabricated.
  orac_chess.chess_admin_api.save_video(l_video,null,'Acceptance','concept-accept-videok','https://example.invalid/concept-accept-video','__CONCEPT_ACCEPT_VIDEO_CURATED',null,null,null,null,l_version);
  orac_chess.chess_admin_api.link_video_concept(l_video,l_id,l_version,true,l_next); l_version:=l_next;
  orac_chess.chess_admin_api.link_video_concept(l_video,l_second,l_version,true,l_next);
  orac_chess.chess_admin_api.save_video(l_other_video,null,'Acceptance','concept-accept-other','https://example.invalid/concept-accept-other-curated','__CONCEPT_ACCEPT_OTHER_CURATED',null,null,null,null,l_version);
  orac_chess.chess_admin_api.link_video_concept(l_other_video,l_id,l_version,true,l_next); l_version:=l_next;
  orac_chess.chess_admin_api.link_video_concept(l_other_video,l_second,l_version,true,l_next);
  select count(*) into l_count from orac_chess.chess_video_concept_v where video_id in (l_video,l_other_video) and concept_id in (l_id,l_second);
  require(l_count=4,'Video/concept associations must be many-to-many');
  apply;
  select count(*) into l_count from orac_chess.chess_video_concept_v where video_id in (l_video,l_other_video) and concept_id in (l_id,l_second);
  require(l_count=4,'Catalogue replay must preserve manually maintained video links');

  select row_version into l_video_version from orac_chess.chess_video_v where video_id=l_video;
  select row_version into l_other_video_version from orac_chess.chess_video_v where video_id=l_other_video;
  -- GENERATED_VIDEO_REPLAY_BEGIN: generated by refresh_seeds.videos_sql for fixture identities.
declare
  l_payload clob;
  l_rows json_array_t;
  l_row json_object_t;
  l_links json_array_t;
  l_offsets json_object_t;
  l_seconds number;
  l_id number;
  l_version number;
  l_new_version number;
  l_target number;
  l_description clob;
  l_platform varchar2(50);
  l_external varchar2(2048);
  l_url varchar2(2048 char);
  l_key varchar2(100);
  function text_value(p_name varchar2) return varchar2 is
  begin
    return l_row.get_string(p_name);
  end;

  procedure append_payload(p_hex varchar2) is
    l_text varchar2(32767);
  begin
    l_text := utl_i18n.raw_to_char(hextoraw(p_hex),'AL32UTF8');
    dbms_lob.writeappend(l_payload,length2(l_text),l_text);
  end;
begin
  dbms_lob.createtemporary(l_payload,true);
  append_payload('5b7b22636f6e636570745f6b657973223a5b22636f6e636570745f6163636570745f6669727374222c22636f6e636570745f6163636570745f7365636f6e64225d2c2263726561746f72223a6e756c6c2c226465736372697074696f6e223a6e756c6c2c226475726174696f6e5f7365636f6e6473223a6e756c6c2c2265787465726e616c5f766964656f5f6964223a22636f6e636570742d6163636570742d766964656f222c2267616d6269745f6b657973223a5b5d2c226f70656e696e675f6b657973223a5b5d2c22706c6174666f726d223a22416363657074616e6365222c227075626c69736865645f6f6e223a6e756c6c2c227469746c65223a225f5f434f4e434550545f4143434550545f564944454f222c22766172696174696f6e5f6b657973223a5b5d2c22766964656f5f75726c223a2268747470733a2f2f6578616d706c652e696e76616c69642f636f6e636570742d6163636570742d766964656f227d2c7b22636f6e636570745f6b657973223a5b22636f6e636570745f6163636570745f6669727374222c22636f6e636570745f6163636570745f7365636f6e64225d2c2263726561746f72223a6e756c6c2c226465736372697074696f6e223a6e756c6c2c226475726174696f6e5f7365636f6e6473223a6e756c6c2c2265787465726e616c5f766964656f5f6964223a22636f6e636570742d6163636570742d6f74686572222c2267616d6269745f6b657973223a5b5d2c226f70656e696e675f6b657973223a5b5d2c22706c6174666f726d223a22416363657074616e6365222c227075626c69736865645f6f6e223a6e756c6c2c227469746c65223a225f5f434f4e434550545f4143434550545f4f54484552222c22766172696174696f6e5f6b657973223a5b5d2c22766964656f5f75726c223a2268747470733a2f2f6578616d706c652e696e76616c69642f636f6e636570742d6163636570742d6f74686572227d5d');
  l_rows := json_array_t.parse(l_payload);
  for i in 0..l_rows.get_size-1 loop
    l_row := treat(l_rows.get(i) as json_object_t);
    l_platform := text_value('platform');
    l_external := text_value('external_video_id');
    l_url := text_value('video_url');
    begin
      select video_id,row_version into l_id,l_version from orac_chess.chess_video_v
      where platform=l_platform and external_video_id=l_external;
    exception when no_data_found then
      -- Reuse legacy rows whose stored identity differs from the canonical seed.
      begin
        select video_id,row_version into l_id,l_version from orac_chess.chess_video_v
        where platform=l_platform and video_url=l_url;
      exception
        when no_data_found then
          l_id := null;
        when too_many_rows then
          raise_application_error(-20026,'Video seed found multiple URL matches for '||
            l_platform||' external ID '||l_external);
      end;
    end;
    if l_id is null then
      l_description := l_row.get_clob('description');
      orac_chess.chess_admin_api.save_video(l_id,null,l_platform,
        l_external,l_url,text_value('title'),
        text_value('creator'),l_description,l_row.get_number('duration_seconds'),
        to_date(text_value('published_on'),'YYYY-MM-DD"T"HH24:MI:SS'),l_version);
      if dbms_lob.istemporary(l_description)=1 then dbms_lob.freetemporary(l_description); end if;
    end if;
    l_links := l_row.get_array('opening_keys');
    l_offsets := l_row.get_object('opening_start_offsets');
    for j in 0..l_links.get_size-1 loop
      l_key := l_links.get_string(j);
      select max(opening_id) into l_target from orac_chess.chess_catalogue_entry
      where catalogue_key=l_key and entity_kind='OPENING';
      if l_target is not null then
        declare l_count number;
        begin
          select count(*) into l_count from orac_chess.chess_video_opening_v
          where video_id=l_id and opening_id=l_target;
          if l_count=0 then
            l_seconds := null;
            if l_offsets is not null then l_seconds := l_offsets.get_number(l_key); end if;
            begin
              orac_chess.chess_admin_api.link_video_opening(l_id,l_target,l_version,true,l_new_version,l_seconds);
            exception
              when others then
                if sqlcode=-20017 then
                  raise_application_error(-20017,'Video seed could not add a start to video '||
                    l_id||' and opening key '||l_key||'. Check the saved platform and URL against the snapshot.');
                end if;
                raise;
            end;
            l_version := l_new_version;
          end if;
        end;
      end if;
    end loop;
    l_links := l_row.get_array('gambit_keys');
    l_offsets := l_row.get_object('gambit_start_offsets');
    for j in 0..l_links.get_size-1 loop
      l_key := l_links.get_string(j);
      select max(gambit_id) into l_target from orac_chess.chess_catalogue_entry
      where catalogue_key=l_key and entity_kind='GAMBIT';
      if l_target is not null then
        declare l_count number;
        begin
          select count(*) into l_count from orac_chess.chess_video_gambit_v
          where video_id=l_id and gambit_id=l_target;
          if l_count=0 then
            l_seconds := null;
            if l_offsets is not null then l_seconds := l_offsets.get_number(l_key); end if;
            begin
              orac_chess.chess_admin_api.link_video_gambit(l_id,l_target,l_version,true,l_new_version,l_seconds);
            exception
              when others then
                if sqlcode=-20017 then
                  raise_application_error(-20017,'Video seed could not add a start to video '||
                    l_id||' and gambit key '||l_key||'. Check the saved platform and URL against the snapshot.');
                end if;
                raise;
            end;
            l_version := l_new_version;
          end if;
        end;
      end if;
    end loop;
    l_links := l_row.get_array('variation_keys');
    l_offsets := l_row.get_object('variation_start_offsets');
    for j in 0..l_links.get_size-1 loop
      l_key := l_links.get_string(j);
      select max(variation_id) into l_target from orac_chess.chess_catalogue_entry
      where catalogue_key=l_key and entity_kind='VARIATION';
      if l_target is not null then
        declare l_count number;
        begin
          select count(*) into l_count from orac_chess.chess_video_variation_v
          where video_id=l_id and variation_id=l_target;
          if l_count=0 then
            l_seconds := null;
            if l_offsets is not null then l_seconds := l_offsets.get_number(l_key); end if;
            begin
              orac_chess.chess_admin_api.link_video_variation(l_id,l_target,l_version,true,l_new_version,l_seconds);
            exception
              when others then
                if sqlcode=-20017 then
                  raise_application_error(-20017,'Video seed could not add a start to video '||
                    l_id||' and variation key '||l_key||'. Check the saved platform and URL against the snapshot.');
                end if;
                raise;
            end;
            l_version := l_new_version;
          end if;
        end;
      end if;
    end loop;
    l_links := l_row.get_array('concept_keys');
    l_offsets := l_row.get_object('concept_start_offsets');
    for j in 0..l_links.get_size-1 loop
      l_key := l_links.get_string(j);
      select max(concept_id) into l_target from orac_chess.chess_catalogue_entry
      where catalogue_key=l_key and entity_kind='CONCEPT';
      if l_target is not null then
        declare l_count number;
        begin
          select count(*) into l_count from orac_chess.chess_video_concept_v
          where video_id=l_id and concept_id=l_target;
          if l_count=0 then
            l_seconds := null;
            if l_offsets is not null then l_seconds := l_offsets.get_number(l_key); end if;
            begin
              orac_chess.chess_admin_api.link_video_concept(l_id,l_target,l_version,true,l_new_version,l_seconds);
            exception
              when others then
                if sqlcode=-20017 then
                  raise_application_error(-20017,'Video seed could not add a start to video '||
                    l_id||' and concept key '||l_key||'. Check the saved platform and URL against the snapshot.');
                end if;
                raise;
            end;
            l_version := l_new_version;
          end if;
        end;
      end if;
    end loop;
  end loop;
  dbms_lob.freetemporary(l_payload);
exception when others then
  if dbms_lob.istemporary(l_description)=1 then dbms_lob.freetemporary(l_description); end if;
  if dbms_lob.istemporary(l_payload)=1 then dbms_lob.freetemporary(l_payload); end if;
  raise;
end;
  -- GENERATED_VIDEO_REPLAY_END
  select count(*) into l_count from orac_chess.chess_video_v where (video_id=l_video and row_version=l_video_version) or (video_id=l_other_video and row_version=l_other_video_version);
  require(l_count=2,'Actual video seed replay must leave duplicate links and video versions unchanged');
  select count(*) into l_count from orac_chess.chess_video_v
  where platform='Acceptance' and external_video_id='concept-accept-video';
  require(l_count=0,'Legacy URL fallback must reuse the original video without inserting a duplicate');
  select count(*) into l_count from orac_chess.chess_video_v
  where (video_id=l_video and external_video_id='concept-accept-videok' and title='__CONCEPT_ACCEPT_VIDEO_CURATED')
    or (video_id=l_other_video and external_video_id='concept-accept-other'
        and video_url='https://example.invalid/concept-accept-other-curated' and title='__CONCEPT_ACCEPT_OTHER_CURATED');
  require(l_count=2,'Legacy and canonical matches must preserve existing video fields');
  select count(*) into l_count from orac_chess.chess_video_concept_v
  where video_id in (l_video,l_other_video) and concept_id in (l_id,l_second);
  require(l_count=4,'Legacy and canonical video matches must preserve existing concept links');

  -- Bad learning metadata and immutable-code changes fail atomically.
  first_fields('Invalid source',0,'3');
  l_failed:=false;
  begin apply; exception when others then if sqlcode=-20014 then l_failed:=true; else raise; end if; end;
  require(l_failed,'Zero learning order must fail');
  first_fields('Later source definition',3,'4');
  l_fields.put('concept_code','CONCEPT_ACCEPT_CHANGED');
  l_failed:=false;
  begin apply; exception when others then if sqlcode=-20014 then l_failed:=true; else raise; end if; end;
  require(l_failed,'Tracked concept codes must be immutable');
  select count(*) into l_count from orac_chess.chess_concept_v where concept_id=l_id and concept_code='CONCEPT_ACCEPT_FIRST' and learning_order=3;
  require(l_count=1,'Rejected source must leave the current concept intact');
  -- A late missing subject must roll back earlier source changes atomically.
  l_payload:=fixture;
  first_fields('Late atomic source',4,'5');
  l_entries:=l_payload.get_array('entries');
  l_entry:=treat(l_entries.get(1) as json_object_t);
  declare
    l_desired json_object_t:=l_entry.get_object('desired');
    l_sets json_object_t:=l_desired.get_object('relationships');
    l_values json_array_t:=json_array_t();
  begin
    l_values.append('concept_accept_missing_opening'); l_sets.put('opening_keys',l_values);
  end;
  l_failed:=false;
  begin apply; exception when others then if sqlcode=-20013 then l_failed:=true; else raise; end if; end;
  require(l_failed,'A missing late subject must fail the complete catalogue application');
  select count(*) into l_count from orac_chess.chess_concept_v where concept_id=l_id and learning_order=3 and dbms_lob.compare(description,to_clob('Manual definition'))=0;
  require(l_count=1,'Late failure must roll back earlier concept field changes');

  -- Deleting a tracked, now unlinked concept creates a retained tombstone.
  select row_version into l_version from orac_chess.chess_video_v where video_id=l_video;
  orac_chess.chess_admin_api.link_video_concept(l_video,l_second,l_version,false,l_next);
  select row_version into l_version from orac_chess.chess_video_v where video_id=l_other_video;
  orac_chess.chess_admin_api.link_video_concept(l_other_video,l_second,l_version,false,l_next);
  select row_version into l_version from orac_chess.chess_concept_v where concept_id=l_second;
  orac_chess.chess_admin_api.delete_concept(l_second,l_version);
  l_payload:=fixture; apply;
  require(json_object_t.parse(l_report).get_number('tombstones')=1,'Deleted concept must be reported as a tombstone');
  select count(*) into l_count from orac_chess.chess_concept_v where concept_code='CONCEPT_ACCEPT_SECOND';
  require(l_count=0,'Replay must not recreate the deleted tracked concept');
  select count(*) into l_count from orac_chess.chess_catalogue_entry where catalogue_key='concept_accept_second' and concept_id is null;
  require(l_count=1,'Tombstone must retain its stable ledger key');

  rollback to concept_acceptance;
  dbms_output.put_line('Concept catalogue acceptance passed; all fixtures rolled back.');
exception when others then
  if l_started then rollback to concept_acceptance; end if;
  raise;
end;
/
rollback;
