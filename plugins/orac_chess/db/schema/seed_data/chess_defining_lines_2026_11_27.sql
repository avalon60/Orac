--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Restore four defining chess lines and keep their named continuations.
-- Purpose: Preserve live identities and associations when correcting the exact previous seed PGNs.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_defining_lines_2026_11_27 context:plugin,prod labels:plugin stripComments:false endDelimiter:/
declare
  procedure correct_definition(
    p_payload varchar2, p_old_pgn varchar2, p_old_eco varchar2,
    p_old_annotation varchar2, p_old_strategy varchar2, p_old_description varchar2 default null
  ) is
    l_entries json_array_t := json_object_t.parse(p_payload).get_array('entries');
    l_owner_entry json_object_t := treat(l_entries.get(0) as json_object_t);
    l_main_entry json_object_t := treat(l_entries.get(1) as json_object_t);
    l_owner_fields json_object_t := l_owner_entry.get_object('desired').get_object('fields');
    l_main_fields json_object_t := l_main_entry.get_object('desired').get_object('fields');
    l_owner_key varchar2(100) := l_owner_entry.get_string('key');
    l_main_key varchar2(100) := l_main_entry.get_string('key');
    l_owner_name varchar2(200) := l_owner_fields.get_string('name');
    l_main_name varchar2(200) := l_main_fields.get_string('name');
    l_main_pgn clob := l_main_fields.get_clob('pgn');
    l_main_eco varchar2(3) := l_main_entry.get_object('desired').get_object('relationships').get_array('eco_codes').get_string(0);
    l_owner_ownership varchar2(7);
    l_main_ownership varchar2(7);
    l_owner_version number;
    l_owner_opening_type orac_chess.chess_opening.opening_type%type;
    l_owner_parent orac_chess.chess_opening.parent_opening_id%type;
    l_owner_description clob;
    l_owner_strategy clob;
    l_main orac_chess.chess_variation%rowtype;
    l_id number;
    l_version number;
    l_opening_id number;
    l_gambit_id number;
    l_tracked_id number;
    l_count number;
    l_annotation clob;
    l_report clob;
    l_change_strategy boolean;
    l_change_description boolean;
  begin
    select count(*),max(opening_id),max(gambit_id),max(ownership)
    into l_count,l_opening_id,l_gambit_id,l_owner_ownership
    from orac_chess.chess_catalogue_entry where catalogue_key=l_owner_key;
    if l_count=1 and l_opening_id is null and l_gambit_id is null then
      return; -- Respect a recorded deletion.
    end if;
    begin
      if l_owner_entry.get_string('kind')='OPENING' then
        select opening_id,row_version,name,opening_type,parent_opening_id,description,strategy
        into l_opening_id,l_owner_version,l_owner_name,l_owner_opening_type,l_owner_parent,l_owner_description,l_owner_strategy
        from orac_chess.chess_opening
        where (l_count=1 and opening_id=l_opening_id) or (l_count=0 and name=l_owner_name);
      else
        select gambit_id,row_version,name,description,strategy
        into l_gambit_id,l_owner_version,l_owner_name,l_owner_description,l_owner_strategy
        from orac_chess.chess_gambit
        where (l_count=1 and gambit_id=l_gambit_id) or (l_count=0 and name=l_owner_name);
      end if;
    exception when no_data_found then
      return; -- The current seed creates the complete tree on a clean install.
    end;

    select count(*),max(variation_id),max(ownership) into l_count,l_tracked_id,l_main_ownership
    from orac_chess.chess_catalogue_entry where catalogue_key=l_main_key;
    if l_count=1 and l_tracked_id is null then
      return; -- Respect a recorded deletion.
    end if;
    begin
      select * into l_main from orac_chess.chess_variation
      where (gambit_id=l_gambit_id or opening_id=l_opening_id)
        and ((l_count=1 and variation_id=l_tracked_id) or (l_count=0 and name=l_main_name));
    exception when no_data_found then
      raise_application_error(-20014,'Definition correction stopped: expected main-line identity is missing for ' || l_owner_name);
    end;
    if l_main.line_kind<>'MAIN' or l_main.parent_variation_id is not null
      or l_main.branch_ply is not null or l_main.starting_fen is not null then
      raise_application_error(-20014,'Definition correction stopped: main-line topology has changed for ' || l_owner_name);
    end if;

    if dbms_lob.compare(l_main.pgn,l_main_pgn)<>0
      and dbms_lob.compare(l_main.pgn,to_clob(p_old_pgn))<>0 then
      raise_application_error(-20014,'Definition correction stopped: unexpected main-line PGN for ' || l_owner_name);
    end if;

    -- CREATED records use the normal source merge to avoid marking source edits as local overrides.
    if nvl(l_main_ownership,'ADOPTED')='ADOPTED'
      and dbms_lob.compare(l_main.pgn,to_clob(p_old_pgn))=0 then
      l_annotation := l_main.annotation;
      if dbms_lob.compare(l_annotation,to_clob(p_old_annotation))=0 then
        l_annotation := l_main_fields.get_clob('annotation');
      end if;
      l_id := l_main.variation_id;
      -- The save API validates retained descendants against the shortened parent.
      if p_old_eco=l_main_eco then
        orac_chess.chess_variation_api.save_variation(
          l_id,l_main.row_version,l_main.opening_id,l_main.gambit_id,
          l_main.parent_variation_id,l_main.branch_ply,l_main.name,l_main.line_kind,
          l_main_pgn,l_main.starting_fen,l_annotation,l_version);
      else
        select count(*) into l_count from orac_chess.chess_variation_eco
        where variation_id=l_id and eco_code=p_old_eco;
        if l_count<>1 then
          raise_application_error(-20014,'Definition correction stopped: expected former ECO is missing for ' || l_owner_name);
        end if;
        declare
          l_ecos varchar2(2000);
        begin
          select listagg(eco_code,':') within group (order by eco_code) into l_ecos
          from (
            select eco_code from orac_chess.chess_variation_eco
            where variation_id=l_id and eco_code<>p_old_eco
            union select l_main_eco from dual
          );
          orac_chess.chess_variation_api.save_variation_with_eco(
            l_id,l_main.row_version,l_main.opening_id,l_main.gambit_id,
            l_main.parent_variation_id,l_main.branch_ply,l_main.name,l_main.line_kind,
            l_main_pgn,l_main.starting_fen,l_annotation,l_ecos,l_version);
        end;
      end if;
    end if;

    l_change_strategy := dbms_lob.compare(replace(l_owner_strategy,chr(13)),to_clob(p_old_strategy))=0;
    l_change_description := dbms_lob.compare(l_owner_description,to_clob(p_old_description))=0;
    if l_change_strategy then
      l_owner_strategy := l_owner_fields.get_clob('strategy');
    end if;
    if l_change_description then
      l_owner_description := l_owner_fields.get_clob('description');
    end if;
    if nvl(l_owner_ownership,'ADOPTED')='ADOPTED' and (l_change_strategy or l_change_description) then
      if l_opening_id is not null then
        l_id := l_opening_id;
        orac_chess.chess_admin_tapi.save_opening(
          l_id,l_owner_version,l_owner_name,l_owner_opening_type,l_owner_description,
          l_owner_strategy,l_owner_parent,l_version);
      else
        l_id := l_gambit_id;
        orac_chess.chess_admin_tapi.save_gambit(
          l_id,l_owner_version,l_owner_name,l_owner_description,l_owner_strategy,l_version);
      end if;
    end if;

    -- Apply only this owner and its corrected lines, keeping the ledger identities.
    orac_chess.chess_catalogue_api.apply_catalogue(to_clob(p_payload),l_report);
    select count(*) into l_count
    from orac_chess.chess_catalogue_entry e
    join orac_chess.chess_variation v on v.variation_id=e.variation_id
    where e.catalogue_key=l_main_key and v.variation_id=l_main.variation_id
      and dbms_lob.compare(v.pgn,l_main_pgn)=0
      and exists (select 1 from orac_chess.chess_variation_eco eco
                  where eco.variation_id=v.variation_id and eco.eco_code=l_main_eco);
    if l_count<>1 then
      raise_application_error(-20014,'Definition correction stopped: the expected main line was not established for ' || l_owner_name);
    end if;
    for i in 2..l_entries.get_size-1 loop
      declare
        l_entry json_object_t := treat(l_entries.get(i) as json_object_t);
        l_fields json_object_t := l_entry.get_object('desired').get_object('fields');
        l_key varchar2(100) := l_entry.get_string('key');
        l_kind varchar2(12) := l_fields.get_string('line_kind');
        l_ply number := l_fields.get_number('branch_ply');
        l_pgn clob := l_fields.get_clob('pgn');
        l_eco varchar2(3) := l_entry.get_object('desired').get_object('relationships').get_array('eco_codes').get_string(0);
      begin
        select count(*) into l_count
        from orac_chess.chess_catalogue_entry e
        join orac_chess.chess_variation v on v.variation_id=e.variation_id
        where e.catalogue_key=l_key
          and (v.gambit_id=l_gambit_id or v.opening_id=l_opening_id)
          and v.parent_variation_id=l_main.variation_id
          and v.line_kind=l_kind and v.branch_ply=l_ply
          and dbms_lob.compare(v.pgn,l_pgn)=0
          and exists (select 1 from orac_chess.chess_variation_eco eco
                      where eco.variation_id=v.variation_id and eco.eco_code=l_eco);
        if l_count<>1 then
          raise_application_error(-20014,'Definition correction stopped: expected child was not established: ' || l_key);
        end if;
      end;
    end loop;
    if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
  exception when others then
    if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
    raise;
  end;
begin
  savepoint chess_defining_lines;
  orac_chess.chess_validation_api.lock_control;
  correct_definition(
    q'~{"source_revision": "31c82ba7e118058458e5881b34814727ca49497cc58ed62eb3a6da91e68ace31", "entries": [
    {"desired": {"fields": {"description": "White develops Nf3 and challenges the centre with e4, offering a pawn for quick piece activity.", "name": "Tennison Gambit", "strategy": "White offers the e4-pawn for quick development. After 2...dxe4, 3.Ng5 attacks the pawn. If Black holds the extra pawn, White needs piece activity to compensate. Black can also decline the offer."}, "relationships": {"eco_codes": ["A06"], "opening_keys": ["opening_f4ccabe0e88f34ae20e5098249c7a95a"]}}, "key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc", "kind": "GAMBIT", "source_hash": "e65b915f0366a603ed41fe5487347b7048cc3535469a71f459f12f4e46b61b2b"},
    {"desired": {"fields": {"annotation": "The gambit starts after 2.Nf3, when the e4-pawn is offered to Black. The same position can arise from 1.Nf3 d5 2.e4.", "branch_ply": null, "line_kind": "MAIN", "name": "Tennison Gambit Main Line", "owner_key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc", "owner_kind": "GAMBIT", "parent_key": null, "pgn": "1. e4 d5 2. Nf3 *", "starting_fen": null}, "relationships": {"eco_codes": ["A06"]}}, "key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc__main", "kind": "VARIATION", "source_hash": "3b2899275332a7794c9213a569ef02a2f159bfa2d5eb723061926807ce363fac"},
    {"desired": {"fields": {"annotation": "This move order reaches the same position as 1.e4 d5 2.Nf3.", "branch_ply": 0, "line_kind": "ALTERNATIVE", "name": "Tennison Gambit via 1.Nf3", "owner_key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc", "owner_kind": "GAMBIT", "parent_key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc__main", "pgn": "1. Nf3 d5 2. e4 *", "starting_fen": null}, "relationships": {"eco_codes": ["A06"]}}, "key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc__alternative_move_order", "kind": "VARIATION", "source_hash": "ceae0c6a5e7a2c9ea35987944cf250d0bf35cb47ca83f29d8b75dd67e841425f"},
    {"desired": {"fields": {"annotation": "After 2...dxe4, the accepted gambit can lead to the line known as Brigg's Trap.", "branch_ply": 3, "line_kind": "CONTINUATION", "name": "Brigg's Trap", "owner_key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc", "owner_kind": "GAMBIT", "parent_key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc__main", "pgn": "1. e4 d5 2. Nf3 dxe4 3. Ng5 Nf6 4. Nc3 Bf5 5. Qe2 Qd4 *", "starting_fen": null}, "relationships": {"eco_codes": ["A06"]}}, "key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc__briggs_trap", "kind": "VARIATION", "source_hash": "d1ff1a5204e2d528f9a42752fcda6077155ef5f47ab86471bd4251501547077e"}
  ]}~',
    q'~1. e4 d5 2. Nf3 dxe4 3. Ng5 Nf6 4. Nc3 Bf5 5. Qe2 Qd4 *~',
    q'~A06~',
    q'~Reference move order: Zukertort Opening: Tennison Gambit, Brigg's Trap. Alternative move orders may transpose.~',
    q'~For the supplied reference position: White needs rapid development and threats to justify the material deficit; allowing quiet exchanges without gaining activity lets the opponent consolidate and makes the sacrifice harder to sustain. Black should use the space around e4 to develop minor pieces behind the centre; another unsupported advance can leave weak squares for the opponent’s knights.

Black can consider preparing e4–e3 to challenge d2, if king safety and the tactical position permit; check legality and calculate exchanges before opening files that either side’s rooks may use.

Black uses the knight on f6 and the bishop on f5 to support e4; exchanging this support changes the central tension. Other branches need a fresh assessment.~'
  );
  correct_definition(
    q'~{"source_revision": "31c82ba7e118058458e5881b34814727ca49497cc58ed62eb3a6da91e68ace31", "entries": [
    {"desired": {"fields": {"description": "White challenges the French centre with c4, offering a pawn for rapid development.", "name": "Diemer-Duhm Gambit", "strategy": "White challenges Black’s d5-pawn with 3.c4. After 3...dxe4 White can develop rapidly, but needs active pieces to compensate for the pawn."}, "relationships": {"eco_codes": ["C00"], "opening_keys": ["opening_32f5ca443c535f05234678bbad6edbd9"]}}, "key": "gambit_3d77a6e3309734662e476d5991961fc5", "kind": "GAMBIT", "source_hash": "401839a613cf6628446b3b6b8a4d027e1f6f70786a5c3f55e953243394eda96c"},
    {"desired": {"fields": {"annotation": "White offers a central pawn with 3.c4.", "branch_ply": null, "line_kind": "MAIN", "name": "Diemer-Duhm Gambit Main Line", "owner_key": "gambit_3d77a6e3309734662e476d5991961fc5", "owner_kind": "GAMBIT", "parent_key": null, "pgn": "1. e4 e6 2. d4 d5 3. c4 *", "starting_fen": null}, "relationships": {"eco_codes": ["C00"]}}, "key": "gambit_3d77a6e3309734662e476d5991961fc5__main", "kind": "VARIATION", "source_hash": "2e717fd400eebb83937c090758e91eb3ecd45cce6082373da1df538cedaf0c21"},
    {"desired": {"fields": {"annotation": "Black accepts the pawn offer with 3...dxe4.", "branch_ply": 5, "line_kind": "CONTINUATION", "name": "Diemer-Duhm Gambit Accepted", "owner_key": "gambit_3d77a6e3309734662e476d5991961fc5", "owner_kind": "GAMBIT", "parent_key": "gambit_3d77a6e3309734662e476d5991961fc5__main", "pgn": "1. e4 e6 2. d4 d5 3. c4 dxe4 *", "starting_fen": null}, "relationships": {"eco_codes": ["C00"]}}, "key": "gambit_3d77a6e3309734662e476d5991961fc5__accepted", "kind": "VARIATION", "source_hash": "dae0e25b477346579eaa5b725408130f346724efd718fbf489ba14970a7d54d8"}
  ]}~',
    q'~1. e4 e6 2. d4 d5 3. c4 dxe4 *~',
    q'~C00~',
    q'~Reference move order: French Defense: Diemer-Duhm Gambit Accepted. Alternative move orders may transpose.~',
    q'~For the supplied reference position: White needs rapid development and threats to justify the material deficit; allowing quiet exchanges without gaining activity lets the opponent consolidate and makes the sacrifice harder to sustain. Black should use the space around e6 and e4 to develop minor pieces behind the centre; another unsupported advance can leave weak squares for the opponent’s knights.

Black can consider preparing e6–e5 to challenge d4, if king safety and the tactical position permit; check legality and calculate exchanges before opening files that either side’s rooks may use.

Black's doubled e-pawns restrict one another; exchanges may free them, but the resulting open file can help either side. White uses the queen on d1 to support d4; exchanging this support changes the central tension. Other branches need a fresh assessment.~'
  );
  correct_definition(
    q'~{"source_revision": "31c82ba7e118058458e5881b34814727ca49497cc58ed62eb3a6da91e68ace31", "entries": [
    {"desired": {"fields": {"description": "In the Four Knights Game, White plays 5.Nd5 after 4...exd4, seeking active play for the pawn.", "name": "Belgrade Gambit", "strategy": "White plays 5.Nd5 to seek active play in the centre after Black has captured on d4. White must develop quickly if Black keeps the extra pawn."}, "relationships": {"eco_codes": ["C47"], "opening_keys": ["opening_63b65c5488d54b0305d050e2103a6e6e"]}}, "key": "gambit_87a0e5708807b5aa70080acd4ffcaa06", "kind": "GAMBIT", "source_hash": "4e43c30e7248264640879f0a58f4c7cbcc379d293c12a4877e91fd4cf5a2eaae"},
    {"desired": {"fields": {"annotation": "White enters the Belgrade Gambit with 5.Nd5.", "branch_ply": null, "line_kind": "MAIN", "name": "Belgrade Gambit Main Line", "owner_key": "gambit_87a0e5708807b5aa70080acd4ffcaa06", "owner_kind": "GAMBIT", "parent_key": null, "pgn": "1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4 exd4 5. Nd5 *", "starting_fen": null}, "relationships": {"eco_codes": ["C47"]}}, "key": "gambit_87a0e5708807b5aa70080acd4ffcaa06__main", "kind": "VARIATION", "source_hash": "44f3c653efec4a2a583faa58bc0cd63359061f9c52b5306f030c5c2e693154ea"},
    {"desired": {"fields": {"annotation": "Black takes on e4 with 5...Nxe4 and answers 6.Qe2 with 6...f5.", "branch_ply": 9, "line_kind": "CONTINUATION", "name": "Modern Defense", "owner_key": "gambit_87a0e5708807b5aa70080acd4ffcaa06", "owner_kind": "GAMBIT", "parent_key": "gambit_87a0e5708807b5aa70080acd4ffcaa06__main", "pgn": "1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4 exd4 5. Nd5 Nxe4 6. Qe2 f5 *", "starting_fen": null}, "relationships": {"eco_codes": ["C47"]}}, "key": "gambit_87a0e5708807b5aa70080acd4ffcaa06__modern_defense", "kind": "VARIATION", "source_hash": "f7599cb7e6542fb5e401e7d1789c33a98b8aa185fd11c01f783eb7e0d02f1b36"}
  ]}~',
    q'~1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4 exd4 5. Nd5 Nxe4 6. Qe2 f5 *~',
    q'~C47~',
    q'~Reference move order: Four Knights Game: Scotch Variation, Belgrade Gambit, Modern Defense. Alternative move orders may transpose.~',
    q'~For the supplied reference position: White needs rapid development and threats to justify the material deficit; allowing quiet exchanges without gaining activity lets the opponent consolidate and makes the sacrifice harder to sustain. Black should complete development and secure the king: the f-pawn has advanced or been exchanged, so assess the resulting lines near the king before collecting another pawn.

Black can consider preparing d4–d3 to challenge c2, if king safety and the tactical position permit; check legality and calculate exchanges before opening files that either side’s rooks may use.

White's knight on d5 influences f4; keeping that central influence can matter more than a premature pawn raid. Other branches need a fresh assessment.~',
    q'~White offers a central pawn with d4 in the Four Knights structure to accelerate active play.~'
  );
  correct_definition(
    q'~{"source_revision": "31c82ba7e118058458e5881b34814727ca49497cc58ed62eb3a6da91e68ace31", "entries": [
    {"desired": {"fields": {"description": "White plays Nf3 after e4 e5, attacking the e5 pawn while developing a piece.", "name": "King's Knight Opening", "opening_type": "OPENING", "parent_key": null, "strategy": "White develops the king’s knight and attacks the e5-pawn. Black can defend it with 2...Nc6, counterattack with 2...Nf6, or choose another response."}, "relationships": {"aliases": [], "eco_codes": ["C40", "C44"]}}, "key": "opening_f039ebfa9b8196ef0967194c52d92fa8", "kind": "OPENING", "source_hash": "58e492ec3db159933f90d90505a6f73a73c0e220b40bb78c914bedaaafbe8d12"},
    {"desired": {"fields": {"annotation": "White develops the king’s knight with 2.Nf3 and attacks e5.", "branch_ply": null, "line_kind": "MAIN", "name": "King's Knight Opening Main Line", "owner_key": "opening_f039ebfa9b8196ef0967194c52d92fa8", "owner_kind": "OPENING", "parent_key": null, "pgn": "1. e4 e5 2. Nf3 *", "starting_fen": null}, "relationships": {"eco_codes": ["C40"]}}, "key": "opening_f039ebfa9b8196ef0967194c52d92fa8__main", "kind": "VARIATION", "source_hash": "245a53c59c0f139fbf7df9f972e8924bece0d863d0a66be6a5ec62d7ee86c18d"},
    {"desired": {"fields": {"annotation": "Black defends e5 with 2...Nc6 and White prepares a kingside fianchetto with 3.g3.", "branch_ply": 3, "line_kind": "CONTINUATION", "name": "Konstantinopolsky", "owner_key": "opening_f039ebfa9b8196ef0967194c52d92fa8", "owner_kind": "OPENING", "parent_key": "opening_f039ebfa9b8196ef0967194c52d92fa8__main", "pgn": "1. e4 e5 2. Nf3 Nc6 3. g3 *", "starting_fen": null}, "relationships": {"eco_codes": ["C44"]}}, "key": "opening_f039ebfa9b8196ef0967194c52d92fa8__konstantinopolsky", "kind": "VARIATION", "source_hash": "af713aa41bfeb534b7ae218d8d9b772a4ee7ac593a267dabf9c090a002708113"}
  ]}~',
    q'~1. e4 e5 2. Nf3 Nc6 3. g3 *~',
    q'~C44~',
    q'~Reference move order: King's Knight Opening: Konstantinopolsky. Alternative move orders may transpose.~',
    q'~For the supplied reference position: White should use the space around e4 to develop minor pieces behind the centre; another unsupported advance can leave weak squares for the opponent’s knights. Black should use the space around e5 to develop minor pieces behind the centre; another unsupported advance can leave weak squares for the opponent’s knights.

Neither side should force an unsupported central break: establish piece support, then calculate which files open and whose king becomes exposed.

White's pawn on g3 controls f4 and h4; this can support flank play, but further advances spend time needed for central development. Black uses the knight on c6 to support e5; exchanging this support changes the central tension. Other branches need a fresh assessment.~'
  );
exception when others then
  rollback to chess_defining_lines;
  raise;
end;
/
-- Preserve corrected identities and any subsequent edits.
--rollback select 1 from dual;
