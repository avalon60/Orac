/** Author: Clive Bostock. Date: 21-Nov-2026.
 * Purpose: Verify bounded tab return frames and safe local entity URLs.
 * Usage: node --test plugins/orac_chess/browser/tests/navigation.test.mjs
 */
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {localUrl,pushFrame,popFrame,installNavigation} from '../navigation.mjs';
const base='https://example.test/ords/f?p=10030:10:123';
test('return frames unwind nested views and are bounded',()=>{
  let stack=pushFrame([], {url:'A',destination:11});
  stack=pushFrame(stack,{url:'B',destination:21});
  let result=popFrame(stack);assert.equal(result.frame.url,'B');
  result=popFrame(result.frames);assert.equal(result.frame.url,'A');
  assert.equal(popFrame(result.frames).frame,null);
  for(let i=0;i<100;i++)stack=pushFrame(stack,{url:String(i)});
  assert.equal(stack.length,20);
});
test('return targets reject other origins, apps and non-entity pages',()=>{
  assert.equal(localUrl('https://evil.test/ords/f?p=10030:11:123',base,10030),null);
  assert.equal(localUrl('f?p=42:11:123',base,10030),null);
  assert.equal(localUrl('f?p=10030:999:123',base,10030),null);
  assert.equal(localUrl('javascript:alert(1)',base,10030),null);
  assert.equal(localUrl('f?p=10030:11:123',base,10030),'https://example.test/ords/f?p=10030:11:123');
});
test('normal close uses the tab frame; direct close uses safe fallback',()=>{
  const data=new Map(), redirects=[];let backs=0;
  globalThis.location={href:base};globalThis.history={back:()=>backs++};
  globalThis.document={addEventListener:()=>{}};
  globalThis.window={sessionStorage:{getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v)},
    apex:{env:{APP_SESSION:'123'},jQuery:()=>({on:()=>{}}),navigation:{redirect:url=>redirects.push(url)}},addEventListener:()=>{}};
  installNavigation({appId:10030,pageId:11,fallback:'f?p=10030:10:123'});
  window.oracEntityClose();assert.equal(redirects.length,1);assert.equal(backs,0);
  data.set('orac-entity:10030:123',JSON.stringify([{url:base,destination:11}]));
  window.oracEntityClose();assert.equal(backs,1);
  window.apex.env.APP_SESSION='456';
  installNavigation({appId:10030,pageId:11,fallback:'f?p=10030:10:456'});
  window.oracEntityClose();assert.equal(backs,1);
});
test('native modal handoff creates one parent return frame and reopens origin',()=>{
  const data=new Map(), handlers={},redirects=[],closes=[],dialogs=[];
  const storage={getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)};
  let click,show,backs=0;
  globalThis.location={href:base};globalThis.scrollY=130;
  globalThis.history={back:()=>backs++};
  globalThis.document={addEventListener:(_name,fn)=>{click=fn;}};
  globalThis.window={sessionStorage:storage,frameElement:null,
    apex:{env:{APP_SESSION:'123'},jQuery:()=>({on:(name,fn)=>{handlers[name]=fn;}}),
      navigation:{redirect:url=>redirects.push(url),dialog:Object.assign((url)=>dialogs.push(url),{close:(...args)=>closes.push(args)})}},
    addEventListener:(_name,fn)=>{show=fn;},scrollTo:()=>{}};
  installNavigation({appId:10030,pageId:10,fallback:base});
  const parent=handlers['apexafterclosedialog.oracEntity'];
  const modal='https://example.test/ords/f?p=10030:31:123';
  location.href=modal;window.frameElement={};
  installNavigation({appId:10030,pageId:31,fallback:base});
  const target='https://example.test/ords/f?p=10030:11:123';
  click({target:{closest:()=>({href:target})},button:0,preventDefault:()=>{}});
  assert.equal(closes.length,1);assert.equal(data.get('orac-entity:10030:123'),undefined);
  location.href=base;window.frameElement=null;parent(null,closes[0][1]);
  assert.equal(JSON.parse(data.get('orac-entity:10030:123')).length,1);
  assert.equal(redirects[0],target);
  location.href=target;installNavigation({appId:10030,pageId:11,fallback:base});
  window.oracEntityClose();assert.equal(backs,1);
  location.href=base;installNavigation({appId:10030,pageId:10,fallback:base});
  assert.deepEqual(dialogs,[modal]);show();assert.equal(dialogs.length,1);
});
test('friendly routes validate the same application and allowlisted page aliases',()=>{
  const friendly='https://example.test/ords/r/orac/orac_chess_admin/opening?session=123';
  assert.equal(localUrl(friendly,base,10030),friendly);
  assert.equal(localUrl(friendly.replace('/opening','/anything'),base,10030),null);
  assert.equal(localUrl(friendly.replace('orac_chess_admin','other'),base,10030),null);
});
test('actual numeric APEX friendly report/detail routes return from stored origin and fallback',()=>{
  const report='https://example.test/ords/r/orac/orac_chess_admin/10?session=123';
  const detail='https://example.test/ords/r/orac/orac_chess_admin/11?session=123';
  assert.equal(localUrl(report,detail,10030),report);
  assert.equal(localUrl(detail,report,10030),detail);
  assert.equal(localUrl(detail.replace('/11?','/999?'),report,10030),null);
  const data=new Map(),redirects=[],alerts=[];let click,backs=0;
  globalThis.location={href:report};globalThis.scrollY=200;
  globalThis.history={back:()=>backs++};globalThis.document={addEventListener:(_name,fn)=>{click=fn;}};
  globalThis.window={sessionStorage:{getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)},
    apex:{env:{APP_SESSION:'123'},jQuery:()=>({on:()=>{}}),navigation:{redirect:url=>{assert.equal(typeof url,'string');redirects.push(url);}},message:{alert:text=>alerts.push(text)}},
    addEventListener:()=>{},scrollTo:()=>{}};
  installNavigation({appId:'10030',pageId:10,fallback:'/ords/r/orac/orac_chess_admin/1?session=123'});
  click({target:{closest:()=>({href:detail})},button:0});
  location.href=detail;
  installNavigation({appId:'10030',pageId:11,fallback:'/ords/r/orac/orac_chess_admin/10?session=123'});
  window.oracEntityClose();assert.equal(backs,1);assert.equal(redirects.length,0);
  window.oracEntityClose();assert.deepEqual(redirects,[report]);
  installNavigation({appId:'10030',pageId:11,fallback:'https://evil.test/'});
  window.oracEntityClose();assert.equal(redirects.length,1);assert.equal(alerts.length,1);
});
