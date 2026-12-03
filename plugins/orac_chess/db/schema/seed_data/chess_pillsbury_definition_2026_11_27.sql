--liquibase formatted sql
-- Author: Clive Bostock
-- Date: 27-Nov-2026
-- Description: Fill the missing Pillsbury Attack definition and direct ECO association.
-- Purpose: Preserve the existing opening identity and establish its sourced position.
-- Usage: Managed Chess plugin deployment.

--changeset clive:orac_chess_pillsbury_definition_2026_11_27 context:plugin,prod labels:plugin stripComments:false endDelimiter:/
declare
  l_opening orac_chess.chess_opening%rowtype;
  l_parent number;
  l_version number;
  l_count number;
  l_report clob;
  l_pgn constant varchar2(200) := '1. d4 Nf6 2. c4 e6 3. Nf3 b6 4. Nc3 d5 5. cxd5 exd5 6. Bg5 Be7 7. e3 O-O 8. Bd3 Bb7 9. Ne5 *';
  l_description clob;
begin
  savepoint chess_pillsbury_definition;
  orac_chess.chess_validation_api.lock_control;
  begin
    select * into l_opening from orac_chess.chess_opening where name='Pillsbury Attack';
  exception when no_data_found then
    return; -- The current seed creates the full definition on a clean install.
  end;
  select count(*) into l_count from orac_chess.chess_catalogue_entry
  where catalogue_key='opening_b9b8a4211706a2f7d1bd964db7492992__main' and variation_id is null;
  if l_count=1 then return; end if; -- Respect a recorded deletion.
  select count(*) into l_count from orac_chess.chess_variation
  where opening_id=l_opening.opening_id and line_kind='MAIN'
    and (name<>'Pillsbury Attack Main Line' or dbms_lob.compare(pgn,to_clob(l_pgn))<>0);
  if l_count<>0 then
    raise_application_error(-20014,'Pillsbury Attack already has a different principal line.');
  end if;
  l_parent := l_opening.parent_opening_id;
  select count(*) into l_count from orac_chess.chess_opening
  where opening_id=l_parent and name='Queen''s Gambit';
  if l_count=1 then
    select opening_id into l_parent from orac_chess.chess_catalogue_entry
    where catalogue_key='opening_64732cd4694073f852264b88a3edb610' and opening_id is not null;
  end if;
  l_description := l_opening.description;
  if l_description is null then
    l_description := to_clob('A Queen''s Gambit Declined line in which White establishes a knight on e5 after developing the bishop to d3.');
  end if;
  l_version := l_opening.row_version;
  if nvl(l_parent,-1)<>nvl(l_opening.parent_opening_id,-1) or l_opening.description is null then
    orac_chess.chess_admin_tapi.save_opening(l_opening.opening_id,l_version,l_opening.name,
      l_opening.opening_type,l_description,l_opening.strategy,l_parent,l_version);
  end if;
  select count(*) into l_count from orac_chess.chess_opening_eco
  where opening_id=l_opening.opening_id and eco_code='D55';
  if l_count=0 then
    orac_chess.chess_admin_tapi.link_opening_eco(l_opening.opening_id,'D55',l_version,true,l_version);
  end if;
  orac_chess.chess_catalogue_api.apply_catalogue(to_clob(q'~{"source_revision":"79124e22d671f2a0ce3b94beb96905af0c8e053a6a958437f8cf42cb83fd32f2","entries":[{"desired":{"fields":{"description":"A Queen's Gambit Declined line in which White establishes a knight on e5 after developing the bishop to d3.","name":"Pillsbury Attack","opening_type":"OPENING","parent_key":"opening_64732cd4694073f852264b88a3edb610","strategy":null},"relationships":{"aliases":[],"eco_codes":["D55"]}},"key":"opening_b9b8a4211706a2f7d1bd964db7492992","kind":"OPENING","source_hash":"05228d4e37735278401d8eb797a445bee575146331973f5fe711fa2136b42bf0"},{"key":"opening_b9b8a4211706a2f7d1bd964db7492992__main","kind":"VARIATION","desired":{"fields":{"annotation":"Defining reference: Queen's Gambit Declined: Pillsbury Attack (d.tsv:512).","branch_ply":null,"line_kind":"MAIN","name":"Pillsbury Attack Main Line","owner_key":"opening_b9b8a4211706a2f7d1bd964db7492992","owner_kind":"OPENING","parent_key":null,"pgn":"1. d4 Nf6 2. c4 e6 3. Nf3 b6 4. Nc3 d5 5. cxd5 exd5 6. Bg5 Be7 7. e3 O-O 8. Bd3 Bb7 9. Ne5 *","starting_fen":null},"relationships":{"eco_codes":["D55"]}},"source_hash":"d12d769767bd9d4654a82159ad23d7e8911be7f4c06635b854bff86a7d8548ab"}]}~'),l_report);
  select count(*) into l_count
  from orac_chess.chess_catalogue_entry e join orac_chess.chess_variation v on v.variation_id=e.variation_id
  join orac_chess.chess_variation_eco eco on eco.variation_id=v.variation_id
  where e.catalogue_key='opening_b9b8a4211706a2f7d1bd964db7492992__main' and v.opening_id=l_opening.opening_id and v.line_kind='MAIN'
    and dbms_lob.compare(v.pgn,to_clob(l_pgn))=0 and eco.eco_code='D55';
  if l_count<>1 then raise_application_error(-20014,'Pillsbury Attack definition could not be established.'); end if;
  if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
exception when others then
  if dbms_lob.istemporary(l_report)=1 then dbms_lob.freetemporary(l_report); end if;
  rollback to chess_pillsbury_definition;
  raise;
end;
/
-- Preserve the opening and its associations.
--rollback select 1 from dual;
