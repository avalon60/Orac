/** Author: Clive Bostock; Date: 21-Nov-2026
 * Purpose: Exercise exact drawer returns and asynchronous association-only mutations.
 * Usage: node --test plugins/orac_chess/browser/tests/relationships.test.mjs */
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {installRelationships} from '../relationships.mjs';

function fixture() {
    const values = {P11_OPENING_ID:'7',P11_ROW_VERSION:'3',P11_NAME:'Unsaved title'};
    const handlers = {};
    const refreshes = [];
    const requests = [];
    let confirm = true;
    const root = {querySelectorAll:()=>[{id:'chess-related-opening_gambit'}],contains:()=>true,addEventListener:(name,fn,capture)=>{handlers[capture ? name+'Capture' : name]=fn;}};
    globalThis.window = {apex:{
        item:name=>({getValue:()=>values[name],setValue:value=>{values[name]=value;}}),
        region:name=>({refresh:()=>refreshes.push(name)}),
        jQuery:()=>({on:(name,fn)=>{handlers[name]=fn;}}),
        message:{confirm:(_text,fn)=>fn(confirm),alert:()=>{},showErrors:()=>{}},
        server:{process:(name,args,callbacks)=>requests.push({name,args,callbacks})}
    }};
    installRelationships({page:11,entity:'opening'},root);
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
    assert.deepEqual(f.refreshes,['chess-related-opening_gambit']);
    f.close({...f.result,P221_RD_EXPECTED:'4',P221_RD_NEW_VERSION:99});
    assert.equal(f.values.P11_ROW_VERSION,'4'); // consumed once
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
    assert.deepEqual(f.refreshes,['chess-related-opening_gambit']);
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
