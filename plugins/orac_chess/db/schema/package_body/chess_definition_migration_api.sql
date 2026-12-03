--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Private writer for reviewed opening definition corrections.
-- Purpose: Preserve a variation tree while atomically revising its definition.
-- Usage: Owner-only seed changesets through db/liquibase/pluginController.xml.
-- Codex-assisted generated/modified.
-- Codex SDK reviewability guardrails followed.

--changeset clive:orac_chess_definition_migration_api_body context:plugin,prod labels:plugin stripComments:false runOnChange:true endDelimiter:/
create or replace package body orac_chess.chess_definition_migration_api as
  function same_text(p_left clob,p_right clob) return boolean is
  begin
    if p_left is null or p_right is null then
      return p_left is null and p_right is null;
    end if;
    return dbms_lob.compare(p_left,p_right)=0;
  end;

  procedure revise_root(
    p_old_pgn clob, p_old_annotation clob, p_old_eco varchar2, p_payload clob
  ) is
    l_payload json_object_t;
    l_entries json_array_t;
    l_root_entry json_object_t;
    l_archive_entry json_object_t;
    l_root_desired json_object_t;
    l_root_fields json_object_t;
    l_archive_fields json_object_t;
    l_root_eco json_array_t;
    l_archive_eco json_array_t;
    l_root_key varchar2(100);
    l_archive_key varchar2(100);
    l_owner_key varchar2(100);
    l_new_pgn clob;
    l_new_annotation clob;
    l_annotation_to_save clob;
    l_name varchar2(200);
    l_kind varchar2(12);
    l_split number;
    l_root chess_variation%rowtype;
    l_opening_id number;
    l_gambit_id number;
    l_root_id number;
    l_archive_id number;
    l_count number;
    l_report clob;

    function has_code(p_codes json_array_t,p_code varchar2) return boolean is
    begin
      for i in 0..p_codes.get_size-1 loop
        if p_codes.get_string(i)=p_code then return true; end if;
      end loop;
      return false;
    end;

    procedure fail(p_message varchar2) is
    begin
      raise_application_error(-20014,'Definition correction ' || l_root_key || ': ' || p_message);
    end;

    procedure verify_archive is
      l_code varchar2(3);
    begin
      select count(*) into l_count
      from chess_variation v
      where v.variation_id=l_archive_id and v.parent_variation_id=l_root_id
        and (v.opening_id=l_opening_id or v.gambit_id=l_gambit_id)
        and v.branch_ply=l_split and v.line_kind=l_kind and v.name=l_name
        and dbms_lob.compare(v.pgn,p_old_pgn)=0;
      if l_count<>1 then fail('Expected old-line branch is missing or has changed.'); end if;
      for i in 0..l_archive_eco.get_size-1 loop
        l_code := l_archive_eco.get_string(i);
        select count(*) into l_count from chess_variation_eco
        where variation_id=l_archive_id and eco_code=l_code;
        if l_count<>1 then fail('Expected old-line branch ECO is missing: ' || l_code); end if;
      end loop;
    end;

    procedure align_root_baseline(p_new_version number) is
      l_text clob;
      l_baseline json_object_t;
      l_applied json_object_t;
      l_fields json_object_t;
      l_sets json_object_t;
      l_codes json_array_t;
      l_stored_codes json_array_t;
      l_code varchar2(3);
    begin
      select baseline_json into l_text from chess_catalogue_entry where catalogue_key=l_root_key;
      l_baseline := json_object_t.parse(l_text);
      l_applied := l_baseline.get_object('applied');
      l_fields := l_applied.get_object('fields');
      l_sets := l_applied.get_object('relationships');
      -- Move the applied baseline for exact values changed by this migration.
      -- Keep the prior source and override keys for the ordinary three-way merge.
      if same_text(l_fields.get_clob('pgn'),p_old_pgn) then
        l_fields.put('pgn',l_new_pgn);
      end if;
      if p_old_annotation is not null and same_text(l_root.annotation,p_old_annotation)
        and same_text(l_fields.get_clob('annotation'),p_old_annotation) then
        l_fields.put('annotation',l_new_annotation);
      end if;
      l_stored_codes := l_sets.get_array('eco_codes');
      l_codes := json_array_t();
      for i in 0..l_stored_codes.get_size-1 loop
        l_code := l_stored_codes.get_string(i);
        if p_old_eco is null or l_code<>p_old_eco or has_code(l_root_eco,l_code) then
          l_codes.append(l_code);
        end if;
      end loop;
      for i in 0..l_root_eco.get_size-1 loop
        l_code := l_root_eco.get_string(i);
        if not has_code(l_codes,l_code) then l_codes.append(l_code); end if;
      end loop;
      l_sets.put('eco_codes',l_codes);
      l_applied.put('fields',l_fields);
      l_applied.put('relationships',l_sets);
      l_baseline.put('applied',l_applied);
      l_baseline.put('row_version',p_new_version);
      l_text := l_baseline.to_clob;
      update chess_catalogue_entry set baseline_json=l_text
      where catalogue_key=l_root_key;
    end;

    procedure align_child_baseline(p_variation_id number,p_new_version number) is
      l_text clob;
      l_baseline json_object_t;
      l_applied json_object_t;
      l_fields json_object_t;
    begin
      select baseline_json into l_text from chess_catalogue_entry where variation_id=p_variation_id;
      l_baseline := json_object_t.parse(l_text);
      l_applied := l_baseline.get_object('applied');
      l_fields := l_applied.get_object('fields');
      if l_fields.get_string('parent_key')=l_root_key then
        l_fields.put('parent_key',l_archive_key);
        l_applied.put('fields',l_fields);
        l_baseline.put('applied',l_applied);
        l_baseline.put('row_version',p_new_version);
        l_text := l_baseline.to_clob;
        update chess_catalogue_entry set baseline_json=l_text where variation_id=p_variation_id;
      end if;
    exception when no_data_found then
      null; -- The child can be locally maintained outside the catalogue.
    end;

    procedure set_root_ecos is
      l_code varchar2(3);
    begin
      if p_old_eco is not null and not has_code(l_root_eco,p_old_eco) then
        delete from chess_variation_eco where variation_id=l_root_id and eco_code=p_old_eco;
      end if;
      for i in 0..l_root_eco.get_size-1 loop
        l_code := l_root_eco.get_string(i);
        insert into chess_variation_eco(variation_id,eco_code)
        select l_root_id,l_code from dual
        where not exists (
          select 1 from chess_variation_eco where variation_id=l_root_id and eco_code=l_code
        );
      end loop;
    end;
  begin
    savepoint chess_revise_definition;
    chess_validation_api.lock_control;
    l_payload := json_object_t.parse(p_payload);
    l_entries := l_payload.get_array('entries');
    if l_entries.get_size<>2 then fail('Expected exactly the root and old-line branch.'); end if;
    l_root_entry := treat(l_entries.get(0) as json_object_t);
    l_archive_entry := treat(l_entries.get(1) as json_object_t);
    l_root_key := l_root_entry.get_string('key');
    l_archive_key := l_archive_entry.get_string('key');
    l_root_desired := l_root_entry.get_object('desired');
    l_root_fields := l_root_desired.get_object('fields');
    l_root_eco := l_root_desired.get_object('relationships').get_array('eco_codes');
    l_archive_eco := l_archive_entry.get_object('desired').get_object('relationships').get_array('eco_codes');
    l_archive_fields := l_archive_entry.get_object('desired').get_object('fields');
    l_owner_key := l_root_fields.get_string('owner_key');
    l_new_pgn := l_root_fields.get_clob('pgn');
    l_new_annotation := l_root_fields.get_clob('annotation');
    l_name := l_archive_fields.get_string('name');
    l_kind := l_archive_fields.get_string('line_kind');
    l_split := l_archive_fields.get_number('branch_ply');
    if nvl(l_root_entry.get_string('kind'),'MISSING')<>'VARIATION'
      or nvl(l_archive_entry.get_string('kind'),'MISSING')<>'VARIATION'
      or l_root_key is null or l_archive_key is null or l_root_key=l_archive_key
      or l_owner_key is null or l_root_eco is null or l_archive_eco is null
      or nvl(l_root_fields.get_string('line_kind'),'MISSING')<>'MAIN'
      or nvl(l_archive_fields.get_string('owner_key'),'!')<>l_owner_key
      or nvl(l_archive_fields.get_string('parent_key'),'!')<>l_root_key
      or l_kind is null or l_kind not in ('ALTERNATIVE','CONTINUATION')
      or l_split is null or l_split<0 or l_split<>trunc(l_split)
      or p_old_pgn is null or l_new_pgn is null or not same_text(l_archive_fields.get_clob('pgn'),p_old_pgn) then
      fail('Invalid reviewed root and branch payload.');
    end if;

    select count(*),max(opening_id),max(gambit_id) into l_count,l_opening_id,l_gambit_id
    from chess_catalogue_entry where catalogue_key=l_owner_key;
    if l_count=0 or (l_opening_id is null and l_gambit_id is null) then
      return; -- Fresh installs use the current seed, and recorded deletions stay deleted.
    end if;
    select count(*),max(variation_id) into l_count,l_root_id
    from chess_catalogue_entry where catalogue_key=l_root_key;
    if l_count=0 then fail('The existing owner has no tracked root.'); end if;
    if l_root_id is null then return; end if;

    select * into l_root from chess_variation where variation_id=l_root_id;
    if l_root.parent_variation_id is not null or l_root.line_kind<>'MAIN'
      or nvl(l_root.opening_id,-1)<>nvl(l_opening_id,-1)
      or nvl(l_root.gambit_id,-1)<>nvl(l_gambit_id,-1) then
      fail('Stored root owner or topology changed.');
    end if;
    select count(*),max(variation_id) into l_count,l_archive_id
    from chess_catalogue_entry where catalogue_key=l_archive_key;
    if same_text(l_root.pgn,l_new_pgn) then
      if l_count=1 and l_archive_id is null then return; end if;
      verify_archive;
      return;
    end if;
    if not same_text(l_root.pgn,p_old_pgn) then fail('Stored root PGN differs from the reviewed seed.'); end if;
    if l_count<>0 then fail('Old-line branch identity already exists.'); end if;

    select count(*) into l_count from chess_variation
    where (opening_id=l_opening_id or gambit_id=l_gambit_id) and variation_id<>l_root_id
      and (lower(trim(name))=lower(trim(l_name)) or dbms_lob.compare(pgn,p_old_pgn)=0);
    if l_count<>0 then fail('An old-line branch name or PGN already exists under this owner.'); end if;
    select count(*) into l_count from chess_variation
    where (opening_id=l_opening_id or gambit_id=l_gambit_id) and variation_id<>l_root_id
      and dbms_lob.compare(pgn,l_new_pgn)=0;
    if l_count<>0 then fail('The reviewed root PGN already exists under this owner.'); end if;
    if l_kind='CONTINUATION' then
      chess_validation_api.validate_continuation(l_new_pgn,p_old_pgn,l_split,l_root.starting_fen);
    else
      chess_validation_api.validate_branch(l_new_pgn,p_old_pgn,l_split,l_root.starting_fen);
    end if;

    -- Root and child writes need one savepoint because the intermediate graph is invalid.
    -- The singleton lock excludes other chess writers throughout the change.
    l_annotation_to_save := l_root.annotation;
    if p_old_annotation is not null and same_text(l_root.annotation,p_old_annotation) then
      l_annotation_to_save := l_new_annotation;
    end if;
    update chess_variation
    set pgn=l_new_pgn,annotation=l_annotation_to_save,row_version=row_version+1
    where variation_id=l_root_id;
    set_root_ecos;
    align_root_baseline(l_root.row_version+1);

    l_entries := json_array_t();
    l_entries.append(l_archive_entry);
    l_payload.put('entries',l_entries);
    chess_catalogue_api.apply_catalogue(l_payload.to_clob,l_report);
    if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
    select variation_id into l_archive_id from chess_catalogue_entry where catalogue_key=l_archive_key;
    verify_archive;

    for child in (
      select variation_id,row_version
      from chess_variation
      where parent_variation_id=l_root_id and variation_id<>l_archive_id
        and (line_kind='CONTINUATION' or branch_ply>=l_split)
      order by variation_id
    ) loop
      update chess_variation set parent_variation_id=l_archive_id,row_version=row_version+1
      where variation_id=child.variation_id;
      align_child_baseline(child.variation_id,child.row_version+1);
    end loop;
    chess_validation_api.validate_variation_tree(l_root_id);
  exception when others then
    if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
    rollback to chess_revise_definition;
    raise;
  end;

  procedure promote_root(
    p_payload clob, p_old_name varchar2, p_old_annotation clob,
    p_promoted_name varchar2, p_promoted_annotation clob
  ) is
    l_payload json_object_t;
    l_entries json_array_t;
    l_new_entry json_object_t;
    l_old_entry json_object_t;
    l_new_fields json_object_t;
    l_old_fields json_object_t;
    l_new_key varchar2(100);
    l_old_key varchar2(100);
    l_owner_key varchar2(100);
    l_new chess_variation%rowtype;
    l_old chess_variation%rowtype;
    l_opening_id number;
    l_gambit_id number;
    l_new_id number;
    l_old_id number;
    l_split number;
    l_archive_kind varchar2(12);
    l_count number;
    l_old_final_name varchar2(200);
    l_new_final_name varchar2(200);
    l_old_final_annotation clob;
    l_new_final_annotation clob;

    procedure fail(p_message varchar2) is
    begin
      raise_application_error(-20014,'Definition promotion ' || l_old_key || ': ' || p_message);
    end;

    procedure align_baseline(
      p_id number,p_previous_parent varchar2,p_next_parent varchar2,p_next_kind varchar2,
      p_next_ply number,p_next_fen varchar2,p_next_name varchar2,p_next_annotation clob
    ) is
      l_text clob;
      l_baseline json_object_t;
      l_applied json_object_t;
      l_fields json_object_t;
      l_row chess_variation%rowtype;
    begin
      select baseline_json into l_text from chess_catalogue_entry where variation_id=p_id;
      select * into l_row from chess_variation where variation_id=p_id;
      l_baseline := json_object_t.parse(l_text);
      l_applied := l_baseline.get_object('applied');
      l_fields := l_applied.get_object('fields');
      if nvl(l_fields.get_string('parent_key'),'!')=nvl(p_previous_parent,'!') then
        l_fields.put('parent_key',p_next_parent);
        l_fields.put('line_kind',p_next_kind);
        l_fields.put('branch_ply',p_next_ply);
        l_fields.put('starting_fen',p_next_fen);
        if l_fields.get_string('name')=l_row.name then
          l_fields.put('name',p_next_name);
        end if;
        if same_text(l_fields.get_clob('annotation'),l_row.annotation) then
          l_fields.put('annotation',p_next_annotation);
        end if;
        l_applied.put('fields',l_fields);
        l_baseline.put('applied',l_applied);
        l_baseline.put('row_version',l_row.row_version+1);
        l_text := l_baseline.to_clob;
        update chess_catalogue_entry set baseline_json=l_text where variation_id=p_id;
      end if;
    exception when no_data_found then
      null; -- A locally maintained dependent branch may be outside the catalogue.
    end;

    procedure require_ecos(p_id number,p_entry json_object_t) is
      l_codes json_array_t := p_entry.get_object('desired').get_object('relationships').get_array('eco_codes');
      l_code varchar2(3);
    begin
      for i in 0..l_codes.get_size-1 loop
        l_code := l_codes.get_string(i);
        select count(*) into l_count from chess_variation_eco
        where variation_id=p_id and eco_code=l_code;
        if l_count<>1 then fail('Reviewed existing line ECO is missing: ' || l_code); end if;
      end loop;
    end;
  begin
    savepoint chess_promote_definition;
    chess_validation_api.lock_control;
    l_payload := json_object_t.parse(p_payload);
    l_entries := l_payload.get_array('entries');
    if l_entries.get_size<>2 then fail('Expected the promoted and demoted lines.'); end if;
    l_new_entry := treat(l_entries.get(0) as json_object_t);
    l_old_entry := treat(l_entries.get(1) as json_object_t);
    l_new_fields := l_new_entry.get_object('desired').get_object('fields');
    l_old_fields := l_old_entry.get_object('desired').get_object('fields');
    l_new_key := l_new_entry.get_string('key');
    l_old_key := l_old_entry.get_string('key');
    l_owner_key := l_new_fields.get_string('owner_key');
    l_split := l_old_fields.get_number('branch_ply');
    l_archive_kind := l_old_fields.get_string('line_kind');
    if l_new_key is null or l_old_key is null or l_new_key=l_old_key or l_owner_key is null
      or nvl(l_new_entry.get_string('kind'),'!')<>'VARIATION'
      or nvl(l_old_entry.get_string('kind'),'!')<>'VARIATION'
      or nvl(l_new_fields.get_string('line_kind'),'!')<>'MAIN'
      or nvl(l_old_fields.get_string('owner_key'),'!')<>l_owner_key
      or nvl(l_old_fields.get_string('parent_key'),'!')<>l_new_key
      or l_archive_kind is null or l_archive_kind not in ('ALTERNATIVE','CONTINUATION')
      or l_split is null or l_split<0 or l_split<>trunc(l_split) then
      fail('Invalid promotion payload.');
    end if;

    select max(opening_id),max(gambit_id) into l_opening_id,l_gambit_id
    from chess_catalogue_entry where catalogue_key=l_owner_key;
    if l_opening_id is null and l_gambit_id is null then
      return; -- Clean installs use the current seed. Recorded deletions stay deleted.
    end if;
    select count(*),max(variation_id) into l_count,l_old_id
    from chess_catalogue_entry where catalogue_key=l_old_key;
    if l_count=0 then fail('The existing owner has no tracked former root.'); end if;
    if l_old_id is null then return; end if;
    select count(*),max(variation_id) into l_count,l_new_id
    from chess_catalogue_entry where catalogue_key=l_new_key;
    if l_count=0 then fail('The existing owner has no tracked promotion candidate.'); end if;
    if l_new_id is null then return; end if;

    select * into l_old from chess_variation where variation_id=l_old_id;
    select * into l_new from chess_variation where variation_id=l_new_id;
    if nvl(l_old.opening_id,-1)<>nvl(l_opening_id,-1)
      or nvl(l_new.opening_id,-1)<>nvl(l_opening_id,-1)
      or nvl(l_old.gambit_id,-1)<>nvl(l_gambit_id,-1)
      or nvl(l_new.gambit_id,-1)<>nvl(l_gambit_id,-1)
      or not same_text(l_old.pgn,l_old_fields.get_clob('pgn'))
      or not same_text(l_new.pgn,l_new_fields.get_clob('pgn')) then
      fail('Stored owners or PGNs differ from the reviewed lines.');
    end if;
    require_ecos(l_old_id,l_old_entry);
    require_ecos(l_new_id,l_new_entry);
    if l_new.parent_variation_id is null and l_new.line_kind='MAIN'
      and l_old.parent_variation_id=l_new_id and l_old.line_kind=l_archive_kind
      and l_old.branch_ply=l_split then
      return;
    end if;
    if l_old.parent_variation_id is not null or l_old.line_kind<>'MAIN'
      or nvl(l_new.parent_variation_id,-1)<>l_old_id
      or nvl(l_old.starting_fen,'!')<>nvl(l_new_fields.get_string('starting_fen'),'!') then
      fail('Stored lines no longer have the reviewed root and direct child topology.');
    end if;
    select count(*) into l_count from chess_variation
    where (opening_id=l_opening_id or gambit_id=l_gambit_id)
      and variation_id not in (l_old_id,l_new_id)
      and (dbms_lob.compare(pgn,l_old.pgn)=0 or dbms_lob.compare(pgn,l_new.pgn)=0);
    if l_count<>0 then fail('An additional duplicate PGN exists under the owner.'); end if;
    if l_archive_kind='CONTINUATION' then
      chess_validation_api.validate_continuation(l_new.pgn,l_old.pgn,l_split,l_old.starting_fen);
    else
      chess_validation_api.validate_branch(l_new.pgn,l_old.pgn,l_split,l_old.starting_fen);
    end if;

    l_old_final_name := l_old.name;
    l_new_final_name := l_new.name;
    l_old_final_annotation := l_old.annotation;
    l_new_final_annotation := l_new.annotation;
    if l_old.name=p_old_name then l_old_final_name := l_old_fields.get_string('name'); end if;
    if l_new.name=p_promoted_name then l_new_final_name := l_new_fields.get_string('name'); end if;
    if same_text(l_old.annotation,p_old_annotation) then
      l_old_final_annotation := l_old_fields.get_clob('annotation');
    end if;
    if same_text(l_new.annotation,p_promoted_annotation) then
      l_new_final_annotation := l_new_fields.get_clob('annotation');
    end if;

    align_baseline(l_old_id,null,l_new_key,l_archive_kind,l_split,null,l_old_final_name,l_old_final_annotation);
    align_baseline(l_new_id,l_old_key,null,'MAIN',null,l_old.starting_fen,l_new_final_name,l_new_final_annotation);

    -- Demote first to release the unique MAIN slot. The temporary cycle remains
    -- private to this transaction and is removed by promoting the direct child.
    update chess_variation
    set parent_variation_id=l_new_id,branch_ply=l_split,line_kind=l_archive_kind,
      starting_fen=null,name=l_old_final_name,annotation=l_old_final_annotation,
      row_version=row_version+1
    where variation_id=l_old_id;
    update chess_variation
    set parent_variation_id=null,branch_ply=null,line_kind='MAIN',starting_fen=l_old.starting_fen,
      name=l_new_final_name,annotation=l_new_final_annotation,row_version=row_version+1
    where variation_id=l_new_id;

    for child in (
      select variation_id,line_kind,branch_ply,name,annotation
      from chess_variation
      where parent_variation_id=l_old_id and line_kind='ALTERNATIVE' and branch_ply<l_split
      order by variation_id
    ) loop
      align_baseline(child.variation_id,l_old_key,l_new_key,child.line_kind,child.branch_ply,
        null,child.name,child.annotation);
      update chess_variation set parent_variation_id=l_new_id,row_version=row_version+1
      where variation_id=child.variation_id;
    end loop;
    chess_validation_api.validate_variation_tree(l_new_id);
  exception when others then
    rollback to chess_promote_definition;
    raise;
  end;
end chess_definition_migration_api;
/
--rollback drop package body orac_chess.chess_definition_migration_api;
