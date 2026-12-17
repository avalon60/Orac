/** Adapter late-response tests. Author: Clive Bostock. Date: 14-Nov-2026.
 * Purpose: Exercise real adapter control flow with isolated DOM, viewer and AJAX boundaries.
 * Usage: node plugins/orac_chess/browser/apex.test.mjs
 */
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
class Node {
 constructor(tag){this.tagName=tag;this.children=[];this.events={};this.dataset={};this.isConnected=true;}
 append(...values){this.children.push(...values);}
 prepend(...values){this.children.unshift(...values);}
 replaceChildren(...values){this.children=values;}
 setAttribute(name,value){(this.attributes ??= {})[name]=value;}
 addEventListener(name,fn){this.events[name]=fn;}
 get options(){return this.children.flatMap(value=>value.tagName==='option'?[value]:value.options||[]);}
}
const viewers=[];
globalThis.TestViewer=class {
 constructor(){this.loaded=[];this.destroyed=false;viewers.push(this);}
 clear(){this.cleared=(this.cleared||0)+1;}
 loadPgn(pgn,fen,orientation){this.loaded.push(pgn);(this.fens ??= []).push(fen);(this.orientations ??= []).push(orientation);return true;}
 goToMove(ply){(this.positions ??= []).push(ply);}
 destroy(){this.destroyed=true;}
};
globalThis.document={createElement:tag=>new Node(tag)};
const descendants=node=>node.children.flatMap(child=>[child,...descendants(child)]);
const byTag=(root,tag)=>descendants(root).filter(node=>node.tagName===tag);
const lineSelect=root=>descendants(root).find(node=>node.attributes?.['aria-label']==='Variation line');
const status=root=>descendants(root).find(node=>node.attributes?.role==='status');
const button=(root,text)=>byTag(root,'button').find(node=>node.textContent===text);
const values={};
const pending=[];
globalThis.apex={item:name=>({getValue:()=>values[name]}),server:{process(name,args,callbacks){const request={args,callbacks,aborted:false,always(){},abort(){this.aborted=true;}};pending.push(request);return request;}}};
// Substitute only the renderer import, leaving the adapter implementation intact.
let source=readFileSync(new URL('./apex.mjs',import.meta.url),'utf8');
source=source.replace("import {PgnViewer} from './viewer.mjs';",'const PgnViewer=globalThis.TestViewer;')
 .replace("'./model.mjs'",JSON.stringify(new URL('./model.mjs',import.meta.url).href));
const {mount,destroyDetached}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
const settle=async()=>{await Promise.resolve();await Promise.resolve();await Promise.resolve();};
test('Late selected-line replies cannot replace a newer choice; disposal aborts and ignores pending work',async()=>{
 const container=new Node('div');container.dataset.page='11';const handle=mount(container);
 pending[0].callbacks.success({lines:[{id:1,name:'First'},{id:2,name:'Second'}],more:false});await settle();
 const select=lineSelect(container),viewer=viewers[0];
 assert.equal(pending[1].args.x02,1);
 select.value='2';select.events.change();assert.equal(pending[2].args.x02,'2');
 pending[2].callbacks.success({id:2,name:'Second',rootId:2,pgn:'1. d4 *'});await settle();
 pending[1].callbacks.success({id:1,name:'First',rootId:1,pgn:'1. e4 *'});await settle();
 assert.deepEqual(viewer.loaded,['1. d4 *']);
 select.value='1';select.events.change();const late=pending.at(-1);
 handle.destroy();handle.destroy();assert.equal(late.aborted,true);assert.equal(viewer.destroyed,true);
 late.callbacks.success({id:1,name:'First',rootId:1,pgn:'1. e4 *'});await settle();
 assert.deepEqual(viewer.loaded,['1. d4 *']);assert.equal(container.children.length,0);
});
test('Removed dialog containers dispose their viewer',()=>{
 const container=new Node('div');container.dataset.page='11';mount(container);
 container.isConnected=false;destroyDetached();assert.equal(viewers.at(-1).destroyed,true);
});

test('Variation preview reads unsaved editor values without explorer actions or save requests',async()=>{
 Object.assign(values,{P31_PGN:'1. e4 *',P31_STARTING_FEN:'first fen',P31_PARENT_VARIATION_ID:''});
 const start=pending.length,container=new Node('div');container.dataset.page='31';const handle=mount(container),viewer=viewers.at(-1);
 await settle();
 assert.equal(byTag(container,'select').length,0);
 assert.deepEqual(byTag(container,'button').map(node=>node.textContent),['Update preview']);
 assert.deepEqual(viewer.loaded,['1. e4 *']);assert.deepEqual(viewer.fens,['first fen']);
 values.P31_PGN='1. d4 *';values.P31_STARTING_FEN='changed fen';
 await button(container,'Update preview').events.click();
 assert.deepEqual(viewer.loaded,['1. e4 *','1. d4 *']);assert.deepEqual(viewer.fens,['first fen','changed fen']);
 assert.equal(pending.length,start);handle.destroy();
});
test('Variation parent FEN respects newer previews and disposal',async()=>{
 Object.assign(values,{P31_PGN:'1. e4 *',P31_STARTING_FEN:'ignored',P31_PARENT_VARIATION_ID:'8'});
 const container=new Node('div');container.dataset.page='31';const handle=mount(container),viewer=viewers.at(-1),old=pending.at(-1);
 assert.equal(old.args.x01,'PARENT');assert.equal(old.args.x02,'8');
 values.P31_PGN='1. d4 *';button(container,'Update preview').events.click();const current=pending.at(-1);
 current.callbacks.success({startingFen:'parent root fen'});await settle();
 old.callbacks.success({startingFen:'stale fen'});await settle();
 assert.deepEqual(viewer.loaded,['1. d4 *']);assert.deepEqual(viewer.fens,['parent root fen']);
 button(container,'Update preview').events.click();const late=pending.at(-1);handle.destroy();
 assert.equal(late.aborted,true);late.callbacks.success({startingFen:'disposed fen'});await settle();
 assert.deepEqual(viewer.loaded,['1. d4 *']);
});
test('Explorer pages group principal and children and validate complete selected child lines',async()=>{
 for(const page of ['11','21','22']) {
  const container=new Node('div');container.dataset.page=page;const handle=mount(container),viewer=viewers.at(-1);
  assert.equal(pending.at(-1).args.x01,'LIST');
  pending.at(-1).callbacks.success({lines:[{id:1,name:'Root'},{id:2,name:'Child',parentId:1,parentName:'Root',kind:'ALTERNATIVE',branchPly:1}],more:false});await settle();
  const select=lineSelect(container);
  assert.deepEqual(byTag(select,'optgroup').map(node=>node.label),['Principal lines','Children of Root']);
  assert.deepEqual(select.options.map(node=>node.value),[1,2]);
  pending.at(-1).callbacks.success({id:1,name:'Root',rootId:1,pgn:'1. e4 e5 *'});await settle();
  select.value='2';select.events.change();
  pending.at(-1).callbacks.success({id:2,name:'Child',parentId:1,rootId:1,kind:'ALTERNATIVE',branchPly:1,pgn:'1. e4 c5 *'});await settle();
  assert.equal(pending.at(-1).args.x02,1);
  pending.at(-1).callbacks.success({id:1,pgn:'1. e4 e5 *'});await settle();
  assert.deepEqual(viewer.loaded,['1. e4 e5 *','1. e4 c5 *']);
  assert.equal(viewer.positions.at(-1),1);
  select.events.change();pending.at(-1).callbacks.success({id:2,name:'Invalid',parentId:1,rootId:1,kind:'ALTERNATIVE',branchPly:1,pgn:'1. d4 d5 *'});await settle();
  pending.at(-1).callbacks.success({id:1,pgn:'1. e4 e5 *'});await settle();
  assert.equal(viewer.loaded.length,2);
  assert.match(status(container).textContent,/inconsistent with its parent/);
  handle.destroy();
 }
});

test('Gambit drawer submits its persisted page item and passes the selected orientation',async()=>{
 const container=new Node('div');container.dataset.page='221';
 const handle=mount(container),viewer=viewers.at(-1);
 const list=pending.at(-1);
 assert.equal(list.args.pageItems,'#P221_GAMBIT_ID');
 list.callbacks.success({lines:[{id:42,name:'Root'}],more:false});await settle();
 const line=pending.at(-1);
 assert.equal(line.args.pageItems,'#P221_GAMBIT_ID');
 assert.equal(line.args.x01,'LINE');
 assert.equal(line.args.x02,42);
 line.callbacks.success({id:42,rootId:42,name:'Root',pgn:'1. e4 e5 *',initialOrientation:'b'});
 await settle();
 assert.deepEqual(viewer.orientations,['b']);
 lineSelect(container).events.change();
 pending.at(-1).callbacks.success({id:42,rootId:42,name:'Root',pgn:'1. e4 e5 *',initialOrientation:null});
 await settle();
 assert.deepEqual(viewer.orientations,['b',null]);
 handle.destroy();
});

test('Tennison explorer switches between the defining line, transposition and trap',async()=>{
 const snapshot=JSON.parse(readFileSync(new URL('../seed/current.json',import.meta.url),'utf8'));
 const owner='gambit_2aae0f2ba4612849b25c8ca8f65b26bc';
 const byKey=new Map(snapshot.catalogue.entries.map(entry=>[entry.key,entry.desired.fields]));
 const main=byKey.get(owner+'__main');
 const keys=[owner+'__main',owner+'__alternative_move_order',owner+'__briggs_trap',
  owner+'__icbm_trap'];
 const lines=keys.map((key,index)=>{
  const line=byKey.get(key);
  return {
   id:index+1,name:line.name,pgn:line.pgn,kind:line.line_kind,branchPly:line.branch_ply,
   parentId:line.parent_key ? keys.indexOf(line.parent_key)+1 : null,
   parentName:line.parent_key ? byKey.get(line.parent_key)?.name : null,rootId:1,
  };
 });
 const container=new Node('div');container.dataset.page='21';const handle=mount(container),viewer=viewers.at(-1);
 pending.at(-1).callbacks.success({lines,more:false});await settle();
 pending.at(-1).callbacks.success(lines[0]);await settle();
 assert.match(status(container).textContent,/ — principal line$/);
 const select=lineSelect(container);
 assert.deepEqual(byTag(select,'optgroup').map(group=>group.label),[
  'Principal lines',`Children of ${main.name}`,'Children of Tennison Gambit via 1.Nf3',
 ]);
 for(const line of lines.slice(1)) {
  select.value=String(line.id);select.events.change();
  pending.at(-1).callbacks.success(line);await settle();
  assert.equal(pending.at(-1).args.x02,line.parentId);
  pending.at(-1).callbacks.success(lines[line.parentId-1]);await settle();
  const role=line.kind.toLowerCase();
  assert.equal(status(container).textContent,`${line.name} — ${role} at half-move ${line.branchPly}`);
  assert.equal(viewer.loaded.at(-1),line.pgn);
  assert.equal(viewer.positions.at(-1),line.branchPly);
  button(container,'Return to principal line').events.click();
  assert.equal(pending.at(-1).args.x02,1);
  pending.at(-1).callbacks.success(lines[0]);await settle();
  assert.equal(viewer.loaded.at(-1),'1. e4 d5 2. Nf3 *');
 }
 handle.destroy();
});

test('Game preview reads unsaved text, validates setup headers and never requests server data',async()=>{
 const container=new Node('div');container.dataset.page='61';
 values.P61_PGN='1. e4 e5 *';const count=pending.length;
 const handle=mount(container),viewer=viewers.at(-1);await settle();
 assert.deepEqual(viewer.loaded,['1. e4 e5 *']);assert.equal(lineSelect(container),undefined);
 assert.deepEqual(byTag(container,'button').map(node=>node.textContent),['Update preview']);
 values.P61_PGN='[SetUp "1"]\n[FEN "8/8/8/8/8/8/4K3/7k w - - 0 1"]\n1. Kf3 *';
 button(container,'Update preview').events.click();await settle();
 assert.equal(viewer.fens.at(-1),'8/8/8/8/8/8/4K3/7k w - - 0 1');
 assert.equal(viewer.loaded.at(-1),values.P61_PGN);
 for(const invalid of ['', '1. e5 *', '[SetUp "1"]\n1. e4 *']) {
  values.P61_PGN=invalid;const loaded=viewer.loaded.length,cleared=viewer.cleared;
  button(container,'Update preview').events.click();await settle();
  assert.equal(viewer.loaded.length,loaded);assert.ok(viewer.cleared>cleared);
  assert.match(status(container).textContent,/could not be previewed/);
 }
 values.P61_PGN='1. d4 *';viewer.loadPgn=()=>false;
 button(container,'Update preview').events.click();await settle();
 assert.match(status(container).textContent,/could not be previewed/);
 assert.equal(pending.length,count);handle.destroy();assert.equal(viewer.destroyed,true);
});

test('Playback start hides the field and retains the draft across stale capability replies', async () => {
 const {installPlaybackStart} = await import('./relationships.mjs');
 const fields = {P241_PLATFORM:'YouTube', P241_VIDEO_URL:'https://youtu.be/abcdefghijk', P241_START_AT:''};
 const requests = [];
 const handlers = {};
 const field = new Node('input');
 const container = new Node('div');
 container.after = (...children) => container.children.push(...children);
 container.toggleAttribute = (name, value) => { container[name] = value; };
 const root = {
  createElement: tag => new Node(tag),
  getElementById: name => ({P241_START_AT:field, P241_START_AT_CONTAINER:container})[name]
 };
 globalThis.window = {apex:{
  item: name => ({getValue: () => fields[name], setValue: value => {fields[name] = value;}}),
  jQuery: () => ({on: (name, listener) => {handlers[name] = listener;}}),
  server: {process: (name, args, options) => {requests.push({name,args,options});}},
  message: {alert: () => {}}
 }};
 installPlaybackStart({page:241}, root);
 const change = handlers['input.chessPlaybackStart change.chessPlaybackStart'];
 const submit = handlers['apexbeforepagesubmit.chessPlaybackStart'];
 assert.equal(container['data-start-visible'], false);
 requests[0].options.success({supported:true});
 assert.equal(container['data-start-visible'], true);
 fields.P241_START_AT = '1:02';
 fields.P241_VIDEO_URL = 'https://example.com/';
 change();
 fields.P241_VIDEO_URL = 'https://youtu.be/abcdefghijk?si=123';
 change();
 requests[1].options.success({supported:false});
 assert.equal(container['data-start-visible'], false);
 assert.equal(submit(), false);
 requests[2].options.success({supported:false});
 assert.equal(fields.P241_START_AT, '1:02');
 fields.P241_VIDEO_URL = 'https://youtu.be/abcdefghijk';
 change();
 requests[3].options.success({supported:true});
 assert.equal(container['data-start-visible'], true);
 assert.equal(submit(), false);
 container.children.find(child => child.textContent === 'Clear start time').events.click();
 assert.equal(fields.P241_START_AT, '');
 assert.equal(submit(), undefined);
 delete globalThis.window;
});

test('Playback start keeps a pair draft on cancelled selection changes and clears it on confirmation', async () => {
 const {installPlaybackStart} = await import('./relationships.mjs');
 const fields = {P121_RD_INITIAL_SUPPORTED:'Y', P121_TARGET:'7', P121_START_AT:'0:42'};
 const labels = {'7':'First video', '9':'Second video'};
 const requests = [];
 const handlers = {};
 const confirmations = [];
 const field = new Node('input');
 const container = new Node('div');
 const target = new Node('input');
 container.after = () => {};
 container.toggleAttribute = (name, value) => { container[name] = value; };
 const root = {
  createElement: tag => new Node(tag),
  getElementById: name => ({P121_START_AT:field, P121_START_AT_CONTAINER:container, P121_TARGET:target})[name]
 };
 globalThis.window = {apex:{
  item: name => ({
   getValue: () => fields[name],
   displayValueFor: value => labels[value],
   setValue: (value, label) => {
    if (name === 'P121_TARGET') assert.equal(label, labels[value]);
    fields[name] = value;
   }
  }),
  jQuery: () => ({on: (name, listener) => {handlers[name] = listener;}}),
  server: {process: (name, args, options) => {requests.push({name,args,options});}},
  message: {confirm: (_text, callback) => {confirmations.push(callback);}}
 }};
 installPlaybackStart({page:121}, root);
 assert.equal(container['data-start-visible'], true);
 const change = handlers['change.chessPlaybackStart'];
 fields.P121_TARGET = '9';
 change();
 assert.equal(fields.P121_TARGET, '7');
 confirmations[0](false);
 assert.equal(fields.P121_START_AT, '0:42');
 assert.equal(requests.length, 0);
 fields.P121_TARGET = '9';
 change();
 confirmations[1](true);
 assert.equal(fields.P121_TARGET, '9');
 assert.equal(fields.P121_START_AT, '');
 assert.equal(requests[0].args.x01, '9');
 delete globalThis.window;
});

test('existing Video form selects signed pairs and keeps explicit zero and clear distinct from the default', async () => {
 const {installPlaybackStart} = await import('./relationships.mjs');
 const values = {
  P41_VIDEO_ID:'19', P41_ROW_VERSION:'6', P41_VIEW_CONTEXT:'edit-signature', P41_VIEW_NONCE:'nonce',
  P41_PLATFORM:'YouTube', P41_VIDEO_URL:'https://youtu.be/abcdefghijk', P41_START_ASSOCIATION:''
 };
 const handlers = {};
 const requests = [];
 const confirms = [];
 const box = new Node('div');
 const field = new Node('input');
 const selector = new Node('select');
 box.after = (...elements) => {box.children.push(...elements);};
 box.toggleAttribute = (name, value) => {box[name] = value;};
 const root = {
  createElement: tag => new Node(tag),
  getElementById: id => ({P41_START_AT:field,P41_START_AT_CONTAINER:box,P41_START_ASSOCIATION:selector})[id]
 };
 globalThis.window = {apex:{
  item: name => ({getValue: () => values[name],setValue: value => {values[name]=value;}}),
  jQuery: () => ({on: (name,listener) => {handlers[name]=listener;}}),
  server:{process: (name,args,options) => {requests.push({name,args,options});}},
  message:{confirm: (_text,accept) => {confirms.push(accept);},alert(){}}
 }};
 installPlaybackStart({page:41},root);
 assert.equal(box['data-start-visible'],false);
 assert.equal(requests.length,0);
 const select = handlers['change.chessPlaybackStart'];
 const proposed = handlers['input.chessPlaybackStart change.chessPlaybackStart'];
 const submit = () => handlers['apexbeforepagesubmit.chessPlaybackStart'](null,'SAVE');
 values.P41_START_ASSOCIATION = 'OPENING:12';
 select();
 assert.equal(requests[0].name,'READ_VIDEO_ASSOCIATION_START');
 assert.equal(requests[0].args.x05,'edit-signature');
 const pair = {kind:'OPENING',subject:'12',subjectVersion:'4',token:'pair-sig',hasOffset:false,clock:'0:00:00'};
 requests[0].options.success(pair);
 requests[1].options.success({supported:true});
 assert.equal(box['data-start-visible'],true);
 assert.equal(values.P41_START_AT,'0:00:00');
 assert.equal(values.P41_START_DIRTY,'N');
 assert.equal(submit(),undefined);
 field.events.input(); // User explicitly enters a zero that matches the displayed default.
 assert.equal(values.P41_START_DIRTY,'Y');
 assert.equal(JSON.parse(values.P41_START_CONTEXT).subject,'12');
 values.P41_START_ASSOCIATION = 'VARIATION:18';
 select();
 assert.equal(values.P41_START_ASSOCIATION,'OPENING:12');
 confirms[0](false);
 assert.equal(values.P41_START_DIRTY,'Y');
 values.P41_START_ASSOCIATION = 'VARIATION:18';
 select();
 confirms[1](true);
 assert.equal(values.P41_START_ASSOCIATION,'VARIATION:18');
 assert.equal(values.P41_START_DIRTY,'N');
 requests[2].options.success({...pair,kind:'VARIATION',subject:'18',hasOffset:true,clock:'0:00:33'});
 requests[3].options.success({supported:true});
 values.P41_PLATFORM = 'Other';
 proposed();
 requests[4].options.success({supported:false});
 assert.equal(box['data-start-visible'],false);
 box.children.find(node => node.textContent==='Clear start time').events.click();
 assert.equal(values.P41_START_AT,'');
 assert.equal(values.P41_START_DIRTY,'Y');
 assert.equal(submit(),undefined);
 values.P41_START_ASSOCIATION = 'GAMBIT:31';
 select();
 confirms[2](true);
 requests[5].options.success({...pair,kind:'GAMBIT',subject:'31'});
 requests[6].options.success({supported:false});
 assert.equal(values.P41_START_AT,'0:00:00');
 assert.equal(values.P41_START_DIRTY,'N');
 assert.equal(box['data-start-visible'],false);
 assert.equal(box.children.find(node => node.textContent==='Clear start time').hidden,true);
 delete globalThis.window;
});

test('subject-side Video drawer preselects its signed pair without a selector', async () => {
 const {installPlaybackStart} = await import('./relationships.mjs');
 const values = {
  P241_VIDEO_ID:'19', P241_ROW_VERSION:'6', P241_VIEW_NONCE:'view-nonce', P241_VIEW_CONTEXT:'view-signature',
  P241_RD_REL:'opening_video', P241_RD_ID:'12', P241_RD_EXPECTED:'4', P241_RD_NONCE:'drawer-nonce',
  P241_RD_TOKEN:'drawer-token', P241_PLATFORM:'YouTube', P241_VIDEO_URL:'https://youtu.be/abcdefghijk'
 };
 const requests = [];
 const field = new Node('input');
 const box = new Node('div');
 box.after = () => {};
 box.toggleAttribute = (name, value) => {box[name] = value;};
 const root = {createElement:tag => new Node(tag),
  getElementById:id => ({P241_START_AT:field,P241_START_AT_CONTAINER:box})[id]};
 globalThis.window = {apex:{
  item:name => ({getValue:() => values[name],setValue:value => {values[name]=value;}}),
  jQuery:() => ({on(){}}),
  server:{process:(name,args,options) => {requests.push({name,args,options});}}
 }};
 installPlaybackStart({page:241},root);
 assert.equal(requests[0].name,'READ_VIDEO_ASSOCIATION_START');
 assert.deepEqual(requests[0].args,{
  x01:'',x02:'19',x03:'6',x04:'view-nonce',x05:'view-signature',
  x06:'opening_video',x07:'12',x08:'4',x09:'drawer-nonce',x10:'drawer-token'
 });
 requests[0].options.success({
  kind:'OPENING',subject:'12',subjectVersion:'4',token:'pair-token',hasOffset:true,clock:'0:01:02'
 });
 requests[1].options.success({supported:true});
 assert.equal(box['data-start-visible'],true);
 assert.equal(values.P241_START_AT,'0:01:02');
 assert.equal(values.P241_START_DIRTY,'N');
 assert.deepEqual(requests.map(request => request.name),['READ_VIDEO_ASSOCIATION_START','VIDEO_START_CAPABILITY']);
 delete globalThis.window;
});
