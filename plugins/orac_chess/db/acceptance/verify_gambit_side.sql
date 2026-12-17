-- Author: Clive Bostock
-- Date: 04-Dec-2026
-- Purpose: Verify nullable gambit maintenance and catalogue adoption/merge.
-- Usage: In an authorised development Chess owner session, run
--        @plugins/orac_chess/db/acceptance/verify_gambit_side.sql
whenever sqlerror exit failure rollback
set serveroutput on
set define off

declare
  l_id number;
  l_version number;
  l_next number;
  l_side varchar2(1);
  l_name varchar2(150) := '__GAMBIT_SIDE_TEST_' || rawtohex(sys_guid());
  l_key varchar2(100) := 'gambit_side_test_' || lower(rawtohex(sys_guid()));

  procedure require(p_assertion boolean, p_message varchar2) is
  begin
    if p_assertion is null or not p_assertion then
      raise_application_error(-20999,p_message);
    end if;
  end;

  procedure apply_seed(p_description varchar2, p_side varchar2 default null, p_explicit_null boolean default false) is
    l_fields json_object_t := json_object_t();
    l_desired json_object_t := json_object_t();
    l_entry json_object_t := json_object_t();
    l_entries json_array_t := json_array_t();
    l_source json_object_t := json_object_t();
    l_report clob;
    l_hash varchar2(64);
    l_serialized varchar2(32767);
  begin
    l_fields.put('name',l_name);
    l_fields.put('description',p_description);
    if p_explicit_null then
      l_fields.put_null('gambit_side');
    elsif p_side is not null then
      l_fields.put('gambit_side',p_side);
    end if;
    l_desired.put('fields',l_fields);
    l_desired.put('relationships',json_object_t.parse('{"eco_codes":[],"opening_keys":[]}'));
    l_serialized := l_desired.to_string;
    select lower(rawtohex(standard_hash(l_serialized,'SHA256'))) into l_hash from dual;
    l_entry.put('key',l_key);
    l_entry.put('kind','GAMBIT');
    l_entry.put('source_hash',l_hash);
    l_entry.put('desired',l_desired);
    l_entries.append(l_entry);
    l_source.put('entries',l_entries);
    l_source.put('source_revision','gambit-side-acceptance');
    orac_chess.chess_catalogue_api.apply_catalogue(l_source.to_clob,l_report);
    if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
  end;

  procedure expect_side(p_expected varchar2) is
  begin
    select gambit_side,row_version into l_side,l_version
      from orac_chess.chess_gambit_v where gambit_id=l_id;
    require(nvl(l_side,'-')=nvl(p_expected,'-'),'Gambit offering side differed from expected value');
  end;

begin
  require(user in ('ORAC_CHESS','SYSTEM')
    and sys_context('USERENV','CURRENT_SCHEMA')='ORAC_CHESS'
    and sys_context('USERENV','CON_NAME')='FREEPDB1',
    'Requires an authorised DEV Chess owner session');
  require(dbms_transaction.local_transaction_id(false) is null,'Start with a clean transaction');
  savepoint gambit_side_acceptance;

  -- Unknown explicit maintenance and sparse adoption can initialise a side.
  orac_chess.chess_admin_api.save_gambit(l_id,null,l_name,null,null,null,l_version);
  expect_side(null);
  apply_seed('Sparse adoption');

  -- Simulate an applied baseline saved before gambit_side existed.
  savepoint legacy_gambit_baseline;
  update orac_chess.chess_catalogue_entry
    set baseline_json=json_transform(baseline_json, remove '$.applied.fields.gambit_side')
    where catalogue_key=l_key;
  require(sql%rowcount=1,'Missing catalogue entry for legacy baseline fixture');
  apply_seed('First reviewed side on upgrade','B');
  expect_side('B');
  rollback to legacy_gambit_baseline;

  apply_seed('First reviewed side','B');
  expect_side('B');
  apply_seed('Updated reviewed side','W');
  expect_side('W');

  orac_chess.chess_admin_api.save_gambit(l_id,l_version,l_name,null,null,l_next);
  expect_side('W');
  orac_chess.chess_admin_api.save_gambit(l_id,l_version,l_name,null,null,null,l_next);
  expect_side(null);
  apply_seed('Updated reviewed side after local clear','B');
  expect_side(null);
  select count(*) into l_next from orac_chess.chess_catalogue_entry
    where catalogue_key=l_key and json_exists(baseline_json,'$.overrides."fields.gambit_side"');
  require(l_next=1,'Explicit Unknown was not protected from catalogue replay');
  begin
    orac_chess.chess_admin_api.save_gambit(l_id,l_version,l_name,null,null,'X',l_next);
    raise_application_error(-20999,'Invalid maintenance assignment was accepted');
  exception
    when others then require(sqlcode=-20014,'Invalid assignment must fail with domain validation');
  end;

  -- A tracked sparse row gains a local side before its first classified payload.
  l_name := l_name || '_LOCAL';
  l_key := l_key || '_local';
  apply_seed('Sparse create');
  select gambit_id,row_version into l_id,l_version
    from orac_chess.chess_gambit_v where name=l_name;
  orac_chess.chess_admin_api.save_gambit(l_id,l_version,l_name,to_clob('Sparse create'),null,'B',l_next);
  apply_seed('Sparse upstream description correction');
  apply_seed('First classified source value','W');
  expect_side('B');
  select count(*) into l_next from orac_chess.chess_catalogue_entry
    where catalogue_key=l_key and json_exists(baseline_json,'$.overrides."fields.gambit_side"');
  require(l_next=1,'Sparse replay failed to record the local override');

  begin
    apply_seed('Invalid explicit JSON null',p_explicit_null=>true);
    raise_application_error(-20999,'Explicit JSON null seed was accepted');
  exception
    when others then require(sqlcode=-20014,'Explicit JSON null seed must fail');
  end;
  expect_side('B');

  rollback to gambit_side_acceptance;
  dbms_output.put_line('Gambit side acceptance passed.');
end;
/
