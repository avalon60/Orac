/** Author: Clive Bostock; Date: 21-Nov-2026
 * Purpose: Exercise exact drawer returns and asynchronous association-only mutations.
 * Usage: node --test plugins/orac_chess/browser/tests/relationships.test.mjs */
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {installRelationships} from '../relationships.mjs';

function fixture(page = 11, entity = 'opening', relationships = ['opening_gambit']) {
    const values = {
        [`P${page}_${entity.toUpperCase()}_ID`]:'7',
        [`P${page}_ROW_VERSION`]:'3',
        P11_NAME:'Unsaved title'
    };
    const handlers = {};
    const refreshes = [];
    const requests = [];
    let confirm = true;
    const root = {querySelectorAll:()=>relationships.map(name=>({id:`chess-related-${name}`})),contains:()=>true,addEventListener:(name,fn,capture)=>{handlers[capture ? name+'Capture' : name]=fn;}};
    globalThis.window = {apex:{
        item:name=>({getValue:()=>values[name],setValue:value=>{values[name]=value;}}),
        region:name=>({refresh:()=>refreshes.push({name,version:values[`P${page}_ROW_VERSION`]})}),
        jQuery:()=>({on:(name,fn)=>{handlers[name]=fn;}}),
        message:{confirm:(_text,fn)=>fn(confirm),alert:()=>{},showErrors:()=>{}},
        server:{process:(name,args,callbacks)=>requests.push({name,args,callbacks})}
    }};
    installRelationships({page,entity},root);
    const click = (selector,dataset,intercept=false) => {
        const event={target:{closest:name=>name===selector?{dataset}:null}};
        handlers.clickCapture(event);
        if (!intercept) handlers.click(event);
    };
    const close = data => handlers['apexafterclosedialog.chessRelationships']({},data);
    const result = {P221_RD_REL:'opening_gambit',P221_RD_ID:'7',P221_RD_EXPECTED:'3',P221_RD_TOKEN:'signed-token',P221_RD_NEW_VERSION:4};
    return {values,handlers,requests,refreshes,click,close,result,setConfirm:value=>{confirm=value;}};
}

test('only matching open drawer adopts exact returned origin version',()=>{
    const f=fixture();
    f.close(f.result); assert.equal(f.values.P11_ROW_VERSION,'3');
    f.click('[data-chess-drawer]',{chessDrawer:'opening_gambit',token:'signed-token'});
    for (const delta of [{P221_RD_TOKEN:'forged'},{P221_RD_ID:'8'},{P221_RD_EXPECTED:'2'},{P221_RD_REL:'unknown'}]) {
        f.close({...f.result,...delta}); assert.equal(f.values.P11_ROW_VERSION,'3'); assert.equal(f.refreshes.length,0);
    }
    f.close(f.result);
    assert.equal(f.values.P11_ROW_VERSION,'4');assert.equal(f.values.P11_NAME,'Unsaved title');
    assert.deepEqual(f.refreshes,[{name:'chess-related-opening_gambit',version:'4'}]);
    f.close({...f.result,P221_RD_EXPECTED:'4',P221_RD_NEW_VERSION:99});
    assert.equal(f.values.P11_ROW_VERSION,'4'); // consumed once
});

test('Video drawer returns refresh their own report and unlink retains its refresh behaviour',()=>{
    const relationships = ['video_opening','video_gambit','video_variation'];
    const f = fixture(41,'video',relationships);
    const refreshesAt = version => relationships.map(relationship=>({
        name:`chess-related-${relationship}`,version:String(version)
    }));
    for (const relationship of relationships) {
        const version = Number(f.values.P41_ROW_VERSION);
        const token = `token-${relationship}`;
        const refreshStart = f.refreshes.length;
        f.click('[data-chess-drawer]',{chessDrawer:relationship,token},true);
        const result = {
            P121_RD_REL:relationship,
            P121_RD_ID:'7',
            P121_RD_EXPECTED:String(version),
            P121_RD_TOKEN:token,
            P121_RD_NEW_VERSION:version+1
        };
        for (const other of relationships.filter(name=>name!==relationship)) {
            f.close({...result,P121_RD_REL:other});
        }
        assert.equal(f.refreshes.length,refreshStart);
        f.close(result);
        const originating = {name:`chess-related-${relationship}`, version:String(version+1)};
        assert.deepEqual(f.refreshes.slice(refreshStart),[originating]);

        f.click('[data-chess-unlink]',{chessUnlink:relationship,target:'29',label:'Subject'});
        const request = f.requests.at(-1);
        assert.equal(request.args.x01,relationship);
        assert.equal(request.args.x02,'29');
        request.callbacks.success({relationship,version:version+2});
        request.callbacks.complete();
        assert.equal(f.values.P41_ROW_VERSION,String(version+2));
        assert.deepEqual(f.refreshes.slice(refreshStart),[
            originating,...refreshesAt(version+2)
        ]);
    }
});

test('editing a related record without changing the origin version refreshes its report only',()=>{
    const f=fixture(11,'opening',['opening_gambit','opening_video','opening_alias']);
    f.click('[data-chess-drawer]',{chessDrawer:'opening_gambit',token:'signed-token'});
    f.close({...f.result,P221_RD_NEW_VERSION:3});
    assert.deepEqual(f.refreshes,[{name:'chess-related-opening_gambit',version:'3'}]);
});

test('cancel performs no writes, explicit unlink uses row identity and serialises writes',()=>{
    const f=fixture();const row={chessUnlink:'opening_gambit',target:'29',label:'Target'};
    f.setConfirm(false);f.click('[data-chess-unlink]',row);assert.equal(f.requests.length,0);
    f.setConfirm(true);f.click('[data-chess-unlink]',row);assert.equal(f.requests.length,1);
    const request=f.requests[0];assert.equal(request.name,'RELATIONSHIP_UNLINK');assert.equal(request.args.x02,'29');
    assert.match(request.args.pageItems,/#P11_VIEW_CONTEXT/);assert.match(request.args.pageItems,/#P11_ROW_VERSION/);
    assert.equal(f.handlers['apexbeforepagesubmit.chessRelationships'](),false);
    f.click('[data-chess-unlink]',{...row,target:'30'});assert.equal(f.requests.length,1);
    request.callbacks.success({relationship:'opening_gambit',version:4});request.callbacks.complete();
    assert.equal(f.values.P11_ROW_VERSION,'4');assert.equal(f.values.P11_NAME,'Unsaved title');
    assert.deepEqual(f.refreshes,[{name:'chess-related-opening_gambit',version:'4'}]);
    assert.equal(f.handlers['apexbeforepagesubmit.chessRelationships'](),undefined);
});

test('late mutation results cannot replace another observed version',()=>{
    const f=fixture();f.click('[data-chess-unlink]',{chessUnlink:'opening_gambit',target:'29',label:'Target'});
    f.values.P11_ROW_VERSION='8';f.requests[0].callbacks.success({relationship:'opening_gambit',version:4});
    assert.equal(f.values.P11_ROW_VERSION,'8');assert.equal(f.refreshes.length,0);
});

for (const [page, entity] of [[11,'opening'],[21,'gambit'],[51,'concept']]) {
    test(`${entity} Link and Create returns survive intercepted dialog clicks`,()=>{
        for (const drawer of [121,241]) {
            const f=fixture();
            // Adapt the public fixture to each origin without changing its fields.
            const values=f.values;
            values[`P${page}_${entity.toUpperCase()}_ID`]='7';
            values[`P${page}_ROW_VERSION`]='3';
            const handlers={};const refreshes=[];
            const relationship=`${entity}_video`;
            const root={querySelectorAll:()=>[{id:`chess-related-${relationship}`}],contains:()=>true,
                addEventListener:(name,fn,capture)=>{handlers[capture?name+'Capture':name]=fn;}};
            window.apex.jQuery=()=>({on:(name,fn)=>{handlers[name]=fn;}});
            window.apex.region=name=>({refresh:()=>refreshes.push(name)});
            installRelationships({page,entity},root);
            handlers.clickCapture({target:{closest:()=>({dataset:{chessDrawer:relationship,token:'token'}})}});
            // Framework interception suppresses the bubble listener entirely.
            const result=Object.fromEntries(Object.entries({REL:relationship,ID:'7',EXPECTED:'3',TOKEN:'token',NEW_VERSION:4}).map(([k,v])=>[`P${drawer}_RD_${k}`,v]));
            const close=handlers['apexafterclosedialog.chessRelationships'];
            close({},result);close({},result);
            assert.equal(values[`P${page}_ROW_VERSION`],'4');
            assert.equal(values.P11_NAME,'Unsaved title');
            assert.deepEqual(refreshes,[`chess-related-${relationship}`]);
            // The next form save consumes the updated item value.
            assert.equal(window.apex.item(`P${page}_ROW_VERSION`).getValue(),'4');
        }
    });
}

test('a stale sibling refresh never opens an edit for a different pair', () => {
    const f = fixture(41, 'video', ['video_opening', 'video_variation']);
    const handlers = {};
    const region = {
        element: {
            off: () => region.element,
            one: (name, listener) => { handlers[name] = listener; }
        },
        refresh: () => {}
    };
    window.apex.region = () => region;
    const original = {
        dataset: {chessDrawer:'video_variation', chessAction:'edit:29'},
        closest: () => ({dataset:{chessRenderVersion:'2'}})
    };
    let opened = null;
    let candidates = [
        {dataset:{chessAction:'edit:30'}, click: () => { opened = 30; }}
    ];
    const root = {
        querySelectorAll: () => [{id:'chess-related-video_variation'}],
        contains: () => true,
        addEventListener: (name, listener, capture) => {
            if (capture) handlers[name] = listener;
        },
        getElementById: () => ({
            querySelector: () => ({dataset:{chessRenderVersion:f.values.P41_ROW_VERSION}}),
            querySelectorAll: () => candidates
        })
    };
    installRelationships({page:41, entity:'video'}, root);
    const event = {
        target: {closest: () => original},
        preventDefault() {},
        stopImmediatePropagation() {}
    };
    handlers.click(event);
    handlers['apexafterrefresh.chessRelationshipReopen']();
    assert.equal(opened, null);
    candidates = [
        ...candidates,
        {dataset:{chessAction:'edit:29'}, click: () => { opened = 29; }}
    ];
    handlers.click(event);
    handlers['apexafterrefresh.chessRelationshipReopen']();
    assert.equal(opened, 29);
});
