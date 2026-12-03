-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Exercise the private definition writer with rollback fixtures.
-- Purpose: Verify atomic writes, identity preservation, nested replay and repeat runs.
-- Usage: In an authorised DEV Chess owner session, @plugins/orac_chess/db/acceptance/verify_definition_migration.sql
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.

whenever sqlerror exit failure rollback
set serveroutput on
set define off

declare
  c_owner constant varchar2(100) := 'definition_accept_opening';
  c_root constant varchar2(100) := c_owner || '__main';
  c_archive constant varchar2(100) := c_owner || '__archive';
  c_early constant varchar2(100) := c_owner || '__early';
  c_late constant varchar2(100) := c_owner || '__late';
  c_cont constant varchar2(100) := c_owner || '__continuation';
  c_nested constant varchar2(100) := c_owner || '__nested';
  c_old constant varchar2(100) := '1. e4 e5 2. Nf3 Nc6 *';
  c_new constant varchar2(100) := '1. e4 e5 *';
  c_old_annotation constant varchar2(100) := 'Prior seed explanation';
  c_new_annotation constant varchar2(100) := 'Revised explanation';
  l_entries json_array_t := json_array_t();
  l_payload clob;
  l_report clob;
  l_root_id number;
  l_archive_id number;
  l_early_id number;
  l_late_id number;
  l_cont_id number;
  l_nested_id number;
  l_commentary_id number;
  l_commentary_version number;
  l_count number;

  procedure require(p_condition boolean,p_message varchar2) is
  begin
    if p_condition is null or not p_condition then
      raise_application_error(-20014,'Definition migration acceptance: ' || p_message);
    end if;
  end;

  function source_entry(p_key varchar2,p_kind varchar2,p_fields json_object_t,p_codes json_array_t)
    return json_object_t is
    l_entry json_object_t := json_object_t();
    l_desired json_object_t := json_object_t();
    l_sets json_object_t := json_object_t();
  begin
    l_sets.put('eco_codes',p_codes);
    if p_kind='OPENING' then l_sets.put('aliases',json_array_t()); end if;
    l_desired.put('fields',p_fields);
    l_desired.put('relationships',l_sets);
    l_entry.put('key',p_key);
    l_entry.put('kind',p_kind);
    l_entry.put('source_hash',rpad('0',64,'0'));
    l_entry.put('desired',l_desired);
    return l_entry;
  end;

  function line_entry(
    p_key varchar2,p_name varchar2,p_pgn varchar2,p_kind varchar2,p_parent varchar2,p_ply number,
    p_codes json_array_t,p_annotation varchar2 default null
  ) return json_object_t is
    l_fields json_object_t := json_object_t();
  begin
    l_fields.put('name',p_name);
    l_fields.put('pgn',p_pgn);
    l_fields.put('line_kind',p_kind);
    l_fields.put('owner_kind','OPENING');
    l_fields.put('owner_key',c_owner);
    l_fields.put('parent_key',p_parent);
    l_fields.put('branch_ply',p_ply);
    l_fields.put('annotation',p_annotation);
    l_fields.put_null('starting_fen');
    return source_entry(p_key,'VARIATION',l_fields,p_codes);
  end;

  function payload(p_entries json_array_t) return clob is
    l_result json_object_t := json_object_t();
  begin
    l_result.put('source_revision','definition-acceptance-v1');
    l_result.put('entries',p_entries);
    return l_result.to_clob;
  end;

  function replacement(p_archive_code varchar2) return clob is
    l_changes json_array_t := json_array_t();
    l_archive_codes json_array_t := json_array_t();
  begin
    l_archive_codes.append(p_archive_code);
    l_changes.append(line_entry(c_root,'Fixture root',c_new,'MAIN',null,null,
      json_array_t.parse('["C20"]'),c_new_annotation));
    l_changes.append(line_entry(c_archive,'Fixture old line',c_old,'CONTINUATION',c_root,2,l_archive_codes));
    return payload(l_changes);
  end;

  function promotion return clob is
    l_changes json_array_t := json_array_t();
  begin
    l_changes.append(line_entry(c_late,'Fixture promoted','1. e4 e5 2. Bc4 *',
      'MAIN',null,null,json_array_t(),'Defining line'));
    l_changes.append(line_entry(c_root,'Fixture retired',c_old,
      'ALTERNATIVE',c_late,2,json_array_t.parse('["C44"]'),'Former principal line'));
    return payload(l_changes);
  end;

  function variation(p_key varchar2) return number is
    l_id number;
  begin
    select variation_id into l_id from orac_chess.chess_catalogue_entry where catalogue_key=p_key;
    return l_id;
  end;

  procedure expect_line(p_id number,p_parent number,p_version number,p_pgn varchar2) is
  begin
    select count(*) into l_count from orac_chess.chess_variation
    where variation_id=p_id and nvl(parent_variation_id,-1)=nvl(p_parent,-1)
      and row_version=p_version and dbms_lob.compare(pgn,to_clob(p_pgn))=0;
    require(l_count=1,'Unexpected parent, version or PGN for ' || p_id);
  end;

  procedure verify_tree is
    l_codes varchar2(30);
  begin
    require(variation(c_root)=l_root_id,'Root ID changed');
    require(variation(c_archive)=l_archive_id,'Archive ID changed');
    expect_line(l_root_id,null,2,c_new);
    expect_line(l_archive_id,l_root_id,1,c_old);
    expect_line(l_early_id,l_root_id,1,'1. e4 c5 *');
    expect_line(l_late_id,l_archive_id,2,'1. e4 e5 2. Bc4 *');
    expect_line(l_cont_id,l_archive_id,2,'1. e4 e5 2. Nf3 Nc6 3. Bb5 *');
    expect_line(l_nested_id,l_cont_id,1,'1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 *');
    select listagg(eco_code,':') within group(order by eco_code) into l_codes
    from orac_chess.chess_variation_eco where variation_id=l_root_id;
    require(l_codes='A00:C20','Extra ECO was lost or superseded ECO remained');
    select count(*) into l_count from orac_chess.chess_variation
    where variation_id=l_root_id and dbms_lob.compare(annotation,to_clob(c_new_annotation))=0;
    require(l_count=1,'Exact old annotation was not revised');
    select count(*) into l_count from orac_chess.chess_commentary
    where commentary_id=l_commentary_id and variation_id=l_late_id;
    require(l_count=1,'Existing commentary association changed');
  end;

  procedure verify_promotion is
    l_parent_key varchar2(100);
  begin
    require(variation(c_root)=l_root_id,'Demoted key changed ID');
    require(variation(c_late)=l_late_id,'Promoted key changed ID');
    expect_line(l_late_id,null,2,'1. e4 e5 2. Bc4 *');
    expect_line(l_root_id,l_late_id,2,c_old);
    expect_line(l_early_id,l_late_id,2,'1. e4 c5 *');
    expect_line(l_cont_id,l_root_id,1,'1. e4 e5 2. Nf3 Nc6 3. Bb5 *');
    expect_line(l_nested_id,l_cont_id,1,'1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 *');
    select json_value(baseline_json,'$.applied.fields.parent_key') into l_parent_key
    from orac_chess.chess_catalogue_entry where catalogue_key=c_early;
    require(l_parent_key=c_late,'Moved child baseline points to the previous root');
    select count(*) into l_count from orac_chess.chess_commentary
    where commentary_id=l_commentary_id and variation_id=l_late_id;
    require(l_count=1,'Promotion changed the commentary association');
  end;

begin
  savepoint definition_fixture;
  declare
    l_fields json_object_t := json_object_t();
  begin
    l_fields.put('name','__DEFINITION_ACCEPT_FIXTURE');
    l_fields.put('opening_type','OPENING');
    l_fields.put_null('parent_key');
    l_entries.append(source_entry(c_owner,'OPENING',l_fields,json_array_t()));
  end;
  l_entries.append(line_entry(c_root,'Fixture root',c_old,'MAIN',null,null,
    json_array_t.parse('["A00","C44"]'),c_old_annotation));
  l_entries.append(line_entry(c_early,'Fixture early','1. e4 c5 *','ALTERNATIVE',c_root,1,json_array_t()));
  l_entries.append(line_entry(c_late,'Fixture late','1. e4 e5 2. Bc4 *','ALTERNATIVE',c_root,2,json_array_t()));
  l_entries.append(line_entry(c_cont,'Fixture continuation','1. e4 e5 2. Nf3 Nc6 3. Bb5 *',
    'CONTINUATION',c_root,4,json_array_t()));
  l_entries.append(line_entry(c_nested,'Fixture nested','1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 *',
    'CONTINUATION',c_cont,5,json_array_t()));
  l_payload := payload(l_entries);
  orac_chess.chess_catalogue_api.apply_catalogue(l_payload,l_report);
  if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
  l_root_id := variation(c_root);
  l_early_id := variation(c_early);
  l_late_id := variation(c_late);
  l_cont_id := variation(c_cont);
  l_nested_id := variation(c_nested);
  orac_chess.chess_admin_tapi.save_commentary(l_commentary_id,null,null,null,l_late_id,
    'INSTRUCTION','Definition fixture commentary',to_clob('Retain this link.'),l_commentary_version);
  savepoint definition_initial_tree;

  -- A valid PGN paired with a bad archive ECO fails after staging the new root.
  begin
    orac_chess.chess_definition_migration_api.revise_root(
      to_clob(c_old),to_clob(c_old_annotation),'C44',replacement('Z99'));
    require(false,'Invalid archive ECO was accepted');
  exception when others then
    if sqlcode<>-20013 and sqlcode<>-20014 then raise; end if;
  end;
  expect_line(l_root_id,null,1,c_old);
  expect_line(l_late_id,l_root_id,1,'1. e4 e5 2. Bc4 *');
  select count(*) into l_count from orac_chess.chess_catalogue_entry where catalogue_key=c_archive;
  require(l_count=0,'Failed correction retained an archive identity');

  l_payload := replacement('C44');
  orac_chess.chess_definition_migration_api.revise_root(to_clob(c_old),to_clob(c_old_annotation),'C44',l_payload);
  l_archive_id := variation(c_archive);
  verify_tree;
  orac_chess.chess_definition_migration_api.revise_root(to_clob(c_old),to_clob(c_old_annotation),'C44',l_payload);
  verify_tree;
  rollback to definition_initial_tree;

  l_payload := promotion;
  orac_chess.chess_definition_migration_api.promote_root(
    l_payload,'Fixture root',to_clob(c_old_annotation),'Fixture late',null);
  verify_promotion;
  orac_chess.chess_definition_migration_api.promote_root(
    l_payload,'Fixture root',to_clob(c_old_annotation),'Fixture late',null);
  verify_promotion;
  rollback to definition_fixture;
  dbms_output.put_line('CHESS_DEFINITION_MIGRATION_ACCEPTANCE_OK');
exception when others then
  if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
  rollback to definition_fixture;
  raise;
end;
/
