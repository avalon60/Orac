/** Browser replay contract tests. Author: Clive Bostock. Date: 14-Nov-2026.
 * Purpose: Verify legal snapshots, strict rejection and complete child line semantics.
 * Usage: node --test plugins/orac_chess/browser/model.test.mjs
 */
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {Chess} from '../vendor/chess.js-1.4.0/chess.mjs';
import {parsePgn,relationship} from './model.mjs';
const lion='1. e4 d6 2. d4 Nf6 3. Nc3 Nbd7 4. Nf3 e5 *';
const claw='1. e4 d6 2. d4 Nf6 3. Nc3 Nbd7 4. Nf3 e5 5. Bc4 Be7 6. O-O O-O 7. Re1 c6 *';
const fenPgn=(fen,line)=>`[SetUp "1"]\n[FEN "${fen}"]\n\n${line}`;
const examples=[lion,claw,'1. e4 {hello} e5 $1 2. Nf3!? Nc6 *',
 '1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. Ng5 d5 5. exd5 Na5 6. Nxf7 *',
 '1. e4 a6 2. e5 d5 3. exd6 *',
 '1. f3 e5 2. g4 Qh4# 0-1'];
for(const [index,pgn] of examples.entries()) test(`Full six-field snapshots ${index}`,()=>{
 const parsed=parsePgn(pgn), replay=new Chess();
 assert.equal(parsed.positions.length,parsed.moves.length+1);
 for(const [i,move] of parsed.moves.entries()) {
  const legal=replay.move(move.san,{strict:true});assert.equal(move.uci,legal.from+legal.to+(legal.promotion||''));
  assert.equal(parsed.positions[i+1],replay.fen({forceEnpassantSquare:true}));assert.equal(parsed.positions[i+1].split(' ').length,6);
 }
});
for(const [fen,line,last] of [
 ['4k3/8/8/8/8/8/8/4K2R b K - 0 12','12... Kd7 *','Kd7'],
 ['4k3/P7/8/8/8/8/8/4K3 w - - 0 1','1. a8=N *','a8=N'],
 ['4k3/P7/8/8/8/8/8/4K3 w - - 0 1','1. a8=Q+ *','a8=Q+'],
 ['r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1','1. O-O-O O-O *','O-O']]) test(`Custom FEN ${last}`,()=>{
 const model=parsePgn(fenPgn(fen,line),fen);assert.equal(model.initialFen,fen);assert.equal(model.moves.at(-1).san,last);
 const game=new Chess(fen);for(const move of model.moves)game.move(move.san,{strict:true});
 assert.equal(model.positions.at(-1),game.fen({forceEnpassantSquare:true}));
});
for(const value of ['', '   ','1. e5 *','1. e4','1. e4 * rubbish','1. e4 * 1. d4 *','1. e4 (1. d4) *','1. e4 {unclosed *','1. e4 *\n[Event "next"]'])test(`Reject ${JSON.stringify(value)}`,()=>assert.throws(()=>parsePgn(value)));
test('Alternative and continuation are independent complete PGNs',()=>{
 assert.equal(relationship(lion,claw,'CONTINUATION',8),null);
 assert.equal(relationship(lion,'1. e4 d6 2. d4 Nf6 3. Nc3 Nbd7 4. Nf3 c6 *','ALTERNATIVE',7),null);
 assert.ok(relationship(lion,claw,'CONTINUATION',7));
 assert.ok(relationship(lion,'1. d4 d5 *','ALTERNATIVE',1));
 assert.ok(relationship(lion,claw,'ALTERNATIVE',7));
 assert.ok(relationship(lion,claw,'UNKNOWN',8));
});
test('Corrected defining lines replay with their named continuations',()=>{
 const snapshot=JSON.parse(readFileSync(new URL('../seed/current.json',import.meta.url),'utf8'));
 const byKey=new Map(snapshot.catalogue.entries.map(entry=>[entry.key,entry.desired]));
 const cases=[
  ['gambit_2aae0f2ba4612849b25c8ca8f65b26bc','1. e4 d5 2. Nf3 *','A06','__briggs_trap',3,
   "Brigg's Trap",'1. e4 d5 2. Nf3 dxe4 3. Ng5 Nf6 4. Nc3 Bf5 5. Qe2 Qd4 *','A06'],
  ['gambit_3d77a6e3309734662e476d5991961fc5','1. e4 e6 2. d4 d5 3. c4 *','C00','__accepted',5,
   'Diemer-Duhm Gambit Accepted','1. e4 e6 2. d4 d5 3. c4 dxe4 *','C00'],
  ['gambit_87a0e5708807b5aa70080acd4ffcaa06','1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4 exd4 5. Nd5 *','C47','__modern_defense',9,
   'Modern Defense','1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4 exd4 5. Nd5 Nxe4 6. Qe2 f5 *','C47'],
  ['opening_f039ebfa9b8196ef0967194c52d92fa8','1. e4 e5 2. Nf3 *','C40','__konstantinopolsky',3,
   'Konstantinopolsky','1. e4 e5 2. Nf3 Nc6 3. g3 *','C44'],
 ];
 for(const [owner,mainPgn,mainEco,suffix,ply,name,pgn,eco] of cases) {
  const mainKey=owner+'__main';
  const main=byKey.get(mainKey);
  const child=byKey.get(owner+suffix);
  assert.equal(main.fields.owner_key,owner);
  assert.equal(main.fields.line_kind,'MAIN');
  assert.equal(main.fields.parent_key,null);
  assert.equal(main.fields.branch_ply,null);
  assert.equal(main.fields.pgn,mainPgn);
  assert.deepEqual(main.relationships.eco_codes,[mainEco]);
  assert.equal(child.fields.name,name);
  assert.equal(child.fields.owner_key,owner);
  assert.equal(child.fields.parent_key,mainKey);
  assert.equal(child.fields.line_kind,'CONTINUATION');
  assert.equal(child.fields.branch_ply,ply);
  assert.equal(child.fields.pgn,pgn);
  assert.deepEqual(child.relationships.eco_codes,[eco]);
  assert.equal(relationship(mainPgn,pgn,'CONTINUATION',ply),null);
 }
 const owner=cases[0][0];
 const main=byKey.get(owner+'__main');
 const alternative=byKey.get(owner+'__alternative_move_order');
 assert.equal(alternative.fields.owner_key,owner);
 assert.equal(alternative.fields.parent_key,owner+'__main');
 assert.equal(alternative.fields.line_kind,'ALTERNATIVE');
 assert.equal(alternative.fields.branch_ply,0);
 assert.equal(alternative.fields.pgn,'1. Nf3 d5 2. e4 *');
 assert.deepEqual(alternative.relationships.eco_codes,['A06']);
 assert.equal(relationship(main.fields.pgn,alternative.fields.pgn,'ALTERNATIVE',0),null);
 const positionFields=pgn=>parsePgn(pgn).positions.at(-1).split(' ').slice(0,3);
 assert.deepEqual(positionFields(main.fields.pgn),positionFields(alternative.fields.pgn));
 const retained=[...byKey.values()].filter(entry=>entry.fields.name?.startsWith('Zukertort Opening: Tennison Gambit'));
 const trap=byKey.get(owner+'__briggs_trap');
 assert.deepEqual(retained.map(entry=>entry.fields.pgn).sort(),[main.fields.pgn,trap.fields.pgn].sort());
});
test('ICBM Trap continues the Tennison alternative and ends with the queen capture',()=>{
 const snapshot=JSON.parse(readFileSync(new URL('../seed/current.json',import.meta.url),'utf8'));
 const key='gambit_2aae0f2ba4612849b25c8ca8f65b26bc';
 const byKey=new Map(snapshot.catalogue.entries.map(entry=>[entry.key,entry.desired]));
 const trap=byKey.get(key+'__icbm_trap');
 const parent=byKey.get(key+'__alternative_move_order');
 const main=byKey.get(key+'__main');
 assert.equal(trap.fields.name,'Intercontinental Ballistic Missile (ICBM) Trap');
 assert.equal(trap.fields.owner_key,key);
 assert.equal(trap.fields.parent_key,key+'__alternative_move_order');
 assert.equal(trap.fields.line_kind,'CONTINUATION');
 assert.equal(trap.fields.branch_ply,3);
 assert.deepEqual(trap.relationships.eco_codes,['A06']);
 assert.equal(trap.fields.pgn,'1. Nf3 d5 2. e4 dxe4 3. Ng5 Nf6 4. d3 exd3 5. Bxd3 h6 6. Nxf7 Kxf7 7. Bg6+ Kxg6 8. Qxd8 *');
 assert.equal(relationship(parent.fields.pgn,trap.fields.pgn,'CONTINUATION',3),null);
 assert.ok(relationship(main.fields.pgn,trap.fields.pgn,'CONTINUATION',3));
 const replay=parsePgn(trap.fields.pgn);
 assert.equal(replay.moves.length,15);
 assert.deepEqual(replay.moves.slice(-6).map(move=>move.san),['h6','Nxf7','Kxf7','Bg6+','Kxg6','Qxd8']);
 const board=new Chess(replay.positions.at(-1));
 assert.deepEqual(board.get('d8'),{type:'q',color:'w'});
 assert.deepEqual(board.get('g6'),{type:'k',color:'b'});
 assert.match(trap.fields.annotation,/ICBM Trap.*ICBM Gambit.*Colour: White/);
});
test('Tags remain data, never markup',()=>assert.equal(parsePgn('[Event "<img src=x onerror=alert(1)>"]\n1. e4 *').tags.Event,'<img src=x onerror=alert(1)>'));
