--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Add the Intercontinental Ballistic Missile Trap to the Tennison Gambit.
-- Purpose: Establish a stable continuation without modifying other Tennison lines.
-- Usage: Managed deployment through db/liquibase/pluginController.xml.

--changeset clive:orac_chess_icbm_trap_2026_11_27 context:plugin,prod labels:plugin stripComments:false endDelimiter:/
declare
  c_owner_key constant varchar2(100) := 'gambit_2aae0f2ba4612849b25c8ca8f65b26bc';
  c_parent_key constant varchar2(100) := c_owner_key || '__alternative_move_order';
  c_trap_key constant varchar2(100) := c_owner_key || '__icbm_trap';
  c_name constant varchar2(200) := 'Intercontinental Ballistic Missile Trap';
  c_pgn constant varchar2(200) := '1. Nf3 d5 2. e4 dxe4 3. Ng5 Nf6 4. d3 exd3 5. Bxd3 h6 6. Nxf7 Kxf7 7. Bg6+ Kxg6 8. Qxd8 *';
  l_owner_id number;
  l_parent_id number;
  l_trap_id number;
  l_count number;
  l_report clob;
begin
  savepoint chess_icbm_trap;
  orac_chess.chess_validation_api.lock_control;

  select count(*),max(variation_id) into l_count,l_trap_id
  from orac_chess.chess_catalogue_entry where catalogue_key=c_trap_key;
  if l_count=1 and l_trap_id is null then
    return; -- Respect a recorded deletion.
  end if;

  select count(*),max(gambit_id) into l_count,l_owner_id
  from orac_chess.chess_catalogue_entry where catalogue_key=c_owner_key;
  if l_count=0 and l_trap_id is null then
    select count(*) into l_count from orac_chess.chess_gambit where name='Tennison Gambit';
    if l_count=0 then
      return; -- The current seed builds the complete tree on a clean install.
    end if;
    raise_application_error(-20014,'ICBM Trap seed stopped: Tennison Gambit is missing its catalogue key.');
  end if;
  if l_owner_id is null then
    return; -- Respect a recorded owner deletion.
  end if;

  select count(*),max(variation_id) into l_count,l_parent_id
  from orac_chess.chess_catalogue_entry where catalogue_key=c_parent_key;
  if l_count=1 and l_parent_id is null then
    return; -- Respect a recorded parent deletion.
  end if;
  select count(*) into l_count
  from orac_chess.chess_variation v
  join orac_chess.chess_catalogue_entry e on e.variation_id=v.parent_variation_id
  where v.variation_id=l_parent_id and v.gambit_id=l_owner_id
    and v.line_kind='ALTERNATIVE' and v.branch_ply=0
    and dbms_lob.compare(v.pgn,to_clob('1. Nf3 d5 2. e4 *'))=0
    and e.catalogue_key=c_owner_key || '__main';
  if l_count<>1 then
    raise_application_error(-20014,'ICBM Trap seed stopped: the Tennison alternative move order is missing or has changed.');
  end if;

  select count(*) into l_count
  from orac_chess.chess_variation
  where gambit_id=l_owner_id and (l_trap_id is null or variation_id<>l_trap_id)
    and (
      lower(trim(name)) in ('intercontinental ballistic missile trap','icbm trap',
                            'intercontinental ballistic missile gambit','icbm gambit')
      or dbms_lob.compare(trim(regexp_replace(pgn,'[[:space:]]+',' ')),to_clob(c_pgn))=0
    );
  if l_count>0 then
    raise_application_error(-20009,'ICBM Trap seed stopped: resolve the duplicate name or PGN under Tennison Gambit.');
  end if;

  if l_trap_id is null then
    orac_chess.chess_catalogue_api.apply_catalogue(to_clob(q'~{
  "source_revision": "7bff96a6730f1ef5e3f5ec341b61648d7de3dd329ff56b4f22f9032f55b7e44c",
  "entries": [
    {
      "desired": {
        "fields": {
          "annotation": "Short name: ICBM Trap. Also called the Intercontinental Ballistic Missile Gambit or ICBM Gambit. Colour: White. Themes: deflection, knight sacrifice, bishop sacrifice, clearance, and queen capture.\n\nAfter Black plays 5...h6 prematurely, 6.Nxf7 offers the knight and 6...Kxf7 draws the king off e8. Then 7.Bg6+ offers the bishop and clears the d-file. After 7...Kxg6, White captures the queen with 8.Qxd8.",
          "branch_ply": 3,
          "line_kind": "CONTINUATION",
          "name": "Intercontinental Ballistic Missile Trap",
          "owner_key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc",
          "owner_kind": "GAMBIT",
          "parent_key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc__alternative_move_order",
          "pgn": "1. Nf3 d5 2. e4 dxe4 3. Ng5 Nf6 4. d3 exd3 5. Bxd3 h6 6. Nxf7 Kxf7 7. Bg6+ Kxg6 8. Qxd8 *",
          "starting_fen": null
        },
        "relationships": {
          "eco_codes": [
            "A06"
          ]
        }
      },
      "key": "gambit_2aae0f2ba4612849b25c8ca8f65b26bc__icbm_trap",
      "kind": "VARIATION",
      "source_hash": "61e02f5f1cc9715c33728090cb556c0cf0698970176847e186f3103cf53e5bfb"
    }
  ]
}~'),l_report);
  end if;
  select count(*) into l_count
  from orac_chess.chess_catalogue_entry e
  join orac_chess.chess_variation v on v.variation_id=e.variation_id
  join orac_chess.chess_variation_eco eco on eco.variation_id=v.variation_id
  where e.catalogue_key=c_trap_key and v.gambit_id=l_owner_id
    and v.parent_variation_id=l_parent_id and v.line_kind='CONTINUATION'
    and v.branch_ply=3 and v.name=c_name
    and dbms_lob.compare(v.pgn,to_clob(c_pgn))=0 and eco.eco_code='A06';
  if l_count<>1 then
    raise_application_error(-20014,'ICBM Trap seed stopped: the expected continuation was not established.');
  end if;
  if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
exception when others then
  if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
  rollback to chess_icbm_trap;
  raise;
end;
/
-- Keep the variation and any subsequent associations or edits.
--rollback select 1 from dual;
