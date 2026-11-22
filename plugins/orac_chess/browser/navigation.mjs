/** Entity view return navigation.
 * Author: Clive Bostock. Date: 21-Nov-2026.
 * Purpose: Return through nested entity views within a browser tab.
 * Usage: installNavigation({appId, pageId, fallback}) from APEX page bootstrap.
 */
const pages = new Set([1,10,11,20,21,30,31,40,41,50,51,60,61,70,71,80,81]);
const aliases={home:1,openings:10,opening:11,gambits:20,gambit:21,variations:30,variation:31,
  videos:40,video:41,concepts:50,concept:51,games:60,game:61,commentaries:70,commentary:71,images:80,image:81};
export function routePage(value,base,appId) {
  try {
    const url=new URL(value,base), origin=new URL(base);
    if(url.origin!==origin.origin)return null;
    const match=url.searchParams.get('p')?.split(':');
    if(match)return match[0]===String(appId)&&pages.has(Number(match[1]))?Number(match[1]):null;
    const path=url.pathname.toLowerCase().split('/').filter(Boolean);
    const r=path.lastIndexOf('r');
    if(r<0||path[r+1]!=='orac'||!['orac_chess_admin','orac-chess-admin',String(appId)].includes(path[r+2]))return null;
    if(path.length!==r+4)return null;
    const endpoint=path[r+3];
    if(/^\d+$/.test(endpoint))return pages.has(Number(endpoint))?Number(endpoint):null;
    return aliases[endpoint]??null;
  }catch{return null;}
}
export function localUrl(value, base, appId) {
  return routePage(value,base,appId)===null?null:new URL(value,base).href;
}
export function pushFrame(frames, frame) {
  return [...frames.slice(-19), frame];
}
export function popFrame(frames) {
  return {frame: frames.at(-1) ?? null, frames: frames.slice(0,-1)};
}
export function installNavigation({appId,pageId,fallback}) {
  const storage = window.sessionStorage;
  const key = `orac-entity:${appId}:${window.apex.env.APP_SESSION}`;
  const read = () => {try {return JSON.parse(storage.getItem(key) || '[]');} catch {return [];}};
  const write = frames => storage.setItem(key,JSON.stringify(frames));
  const resumeKey=key+':resume';
  window.oracEntityClose = () => {
    if (window.frameElement && window.apex.navigation.dialog) {
      window.apex.navigation.dialog.cancel(true); return;
    }
    const result=popFrame(read());write(result.frames);
    const target=result.frame && localUrl(result.frame.url,location.href,appId);
    if (target && result.frame.destination === Number(pageId)) {
      storage.setItem(resumeKey,JSON.stringify(result.frame));
      history.back();return;
    }
    const returnUrl=localUrl(fallback,location.href,appId);
    if(returnUrl){window.apex.navigation.redirect(returnUrl);return;}
    window.apex.message.alert('The return page is unavailable. Use the application navigation to return to the report.');
  };
  document.addEventListener('click', event => {
    const link=event.target.closest('a[data-orac-entity-view]');
    if (!link || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const target=localUrl(link.href,location.href,appId);
    if (!target) return;
    const destination=routePage(target,location.href,appId);
    // APEX retains modal origin DOM. Normal navigation uses its unsaved-change warning.
    if (window.frameElement && destination !== 31) {
      event.preventDefault();
      if(window.apex.page?.isChanged() && !window.confirm('Discard unsaved changes and open this record?'))return;
      window.apex.navigation.dialog.close(true,{entityViewUrl:target,entityOriginUrl:location.href});
      return;
    }
    if(destination!==31)write(pushFrame(read(),{url:location.href,destination,scroll:scrollY}));
  });
  window.apex.jQuery('body').on('apexafterclosedialog.oracEntity',(_event,data)=>{
    const target=data?.entityViewUrl && localUrl(data.entityViewUrl,location.href,appId);
    if (target) {
      const modal=localUrl(data.entityOriginUrl,location.href,appId);
      write(pushFrame(read(),{url:location.href,destination:routePage(target,location.href,appId),modalUrl:modal,scroll:scrollY}));
      window.apex.navigation.redirect(target);
    }
  });
  const restore=()=>{
    const stored=storage.getItem(resumeKey);
    if(!stored)return;
    let frame;try{frame=JSON.parse(stored);}catch{storage.removeItem(resumeKey);return;}
    if(frame.url!==location.href)return;
    storage.removeItem(resumeKey);
    window.scrollTo(0,frame.scroll || 0);
    const modal=frame.modalUrl && localUrl(frame.modalUrl,location.href,appId);
    if(modal)window.apex.navigation.dialog(modal,{modal:true});
  };
  window.addEventListener('pageshow',restore);
  restore();
}
