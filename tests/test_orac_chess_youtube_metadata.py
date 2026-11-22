"""Exercise the exported YouTube client against asynchronous APEX responses."""
# Author: Clive Bostock
# Date: 20-Nov-2026
# Description: Verify metadata suggestion races and connected source deployment.

from pathlib import Path
import json
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "plugins/orac_chess"


def test_exported_metadata_client_preserves_edits_and_ignores_stale_results() -> None:
    """Run the actual page JavaScript with controlled request completion order."""
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    page = source.split("prompt --application/pages/page_00041\n", 1)[1].split("prompt --application/pages/", 1)[0]
    joined = page.split("p_javascript_code_onload=>wwv_flow_string.join(wwv_flow_t_varchar2(\n", 1)[1].split("\n,p_step_title", 1)[0]
    code = "\n".join(re.findall(r"^'((?:[^']|'')*)'(?:,|\)\))?$", joined, re.M)).replace("''", "'")
    assert code.endswith("}());")
    harness = r'''
const assert = require('node:assert/strict');
const code = CODE;
function setup(record = '', initial = {}) {
  const values = {P41_VIDEO_URL:'https://youtu.be/Abc_123-xyz', P41_PLATFORM:'YouTube', P41_VIDEO_ID:record,
    P41_TITLE:'old title',P41_CREATOR:'old creator',P41_DURATION_SECONDS:'09:00',P41_PUBLISHED_ON:'01-Jan-2020'};
  Object.assign(values, initial);
  const handlers = {}, requests = [], nodes = {}, window = {}, notifications = [];
  let confirm = true, confirmations = 0, removed = 0, failField = null;
  function jq(selector) {
    nodes[selector] ||= {disabled:false, visible:true, message:''};
    const node = nodes[selector];
    return {on(events, fn) {for (const sel of selector.split(',')) for (const event of events.split(' ')) {
      const k = sel + ':' + event.split('.')[0]; (handlers[k] ||= []).push(fn);
    } return this;}, toggle(v) {node.visible = v;return this;}, prop(k,v) {node[k] = v;return this;}, text(v) {node.message = v;return this;}};
  }
  const apex = {jQuery:jq,item:name=>({getValue:()=>values[name],setValue:(v,display,suppress)=>{
    assert.notEqual(suppress,true,'metadata fills must notify APEX item/theme listeners');
    if (failField === name) { failField = null; throw new Error('setValue failed'); }
    values[name]=v;
    notifications.push(name);
    (handlers['#'+name+':change'] || []).forEach(fn=>fn());
  }}),util:{showSpinner:()=>({remove:()=>removed++})},message:{confirm:(msg,fn)=>{confirmations++;fn(confirm);}},
  server:{process:(name,data,options)=>{assert.equal(name,'YOUTUBE_VIDEO_METADATA');requests.push({data,options});}}};
  new Function('apex','window',code)(apex,window);
  const fire = (name,event='input') => (handlers['#'+name+':'+event] || []).forEach(fn=>fn());
  const reply = (index,data) => {requests[index].options.success(data);requests[index].options.complete();};
  const success = {status:'ok',title:'official title',creator:'official channel',duration:'1:02:03',published:'20-Nov-2026',message:'Review before saving.'};
  return {values,requests,window,nodes,notifications,fire,reply,success,setConfirm:v=>confirm=v,failNext:name=>failField=name,
    counts:()=>({confirmations,removed})};
}
let h=setup();
assert.equal(h.requests.length,0,'onload must never request');
h.window.chessYouTubeMetadata(false); h.window.chessYouTubeMetadata(false);
assert.equal(h.requests.length,1,'deduplicate active identity');
h.values.P41_TITLE='typed';h.fire('P41_TITLE');
h.values.P41_TITLE='old title';h.fire('P41_TITLE'); // edit then revert must still be preserved
h.reply(0,h.success);
assert.equal(h.values.P41_TITLE,'old title');assert.equal(h.values.P41_CREATOR,'official channel');
assert.equal(h.values.P41_DURATION_SECONDS,'1:02:03');assert.equal(h.values.P41_PUBLISHED_ON,'20-Nov-2026');
assert.deepEqual(h.notifications,['P41_CREATOR','P41_DURATION_SECONDS','P41_PUBLISHED_ON']);
assert.equal(h.counts().removed,1);assert.equal(h.nodes['#refresh-youtube'].disabled,false);
// Model APEX DA running before our change listener on the same event.
h=setup();h.values.P41_VIDEO_URL='https://youtu.be/dQw4w9WgXcQ';h.window.chessYouTubeMetadata(false);h.fire('P41_VIDEO_URL','change');
h.reply(0,h.success);assert.equal(h.values.P41_TITLE,'official title','same change event cannot invalidate its own request');
h=setup('123');h.window.chessYouTubeMetadata(false);assert.equal(h.requests.length,0,'existing record is manual');
h.setConfirm(false);h.window.chessYouTubeMetadata(true);assert.equal(h.requests.length,0);
h.setConfirm(true);h.window.chessYouTubeMetadata(true);assert.equal(h.requests.length,1);
h.reply(0,h.success);assert.equal(h.values.P41_TITLE,'official title');assert.equal(h.counts().confirmations,2);
for (const changed of ['P41_VIDEO_URL','P41_PLATFORM','P41_VIDEO_ID']) {
 h=setup();h.window.chessYouTubeMetadata(false);
 h.values[changed]='changed';h.fire(changed);h.reply(0,h.success);
 assert.equal(h.values.P41_TITLE,'old title',changed+' invalidates immediately before blur');
}
h=setup();h.window.chessYouTubeMetadata(false);
h.values.P41_VIDEO_URL='https://youtu.be/dQw4w9WgXcQ';h.fire('P41_VIDEO_URL');h.window.chessYouTubeMetadata(false);
h.reply(1,{...h.success,title:'second result'});h.reply(0,h.success);
assert.equal(h.values.P41_TITLE,'second result','old response cannot replace newer result');
assert.equal(h.counts().removed,2);assert.equal(h.nodes['#refresh-youtube'].disabled,false);
h=setup();h.values.P41_PLATFORM='Vimeo';h.fire('P41_PLATFORM');h.window.chessYouTubeMetadata(false);h.window.chessYouTubeMetadata(true);
assert.equal(h.requests.length,0);assert.equal(h.nodes['#refresh-youtube'].visible,false);
for (const result of [{status:'unavailable',message:'Try later.'},{status:'invalid_url',message:'Use a YouTube URL.'},null]) {
 h=setup();h.window.chessYouTubeMetadata(false);h.reply(0,result);assert.equal(h.values.P41_TITLE,'old title');
 assert.equal(h.values.P41_CREATOR,'old creator');assert.equal(h.values.P41_DURATION_SECONDS,'09:00');
}
h=setup();h.window.chessYouTubeMetadata(false);h.requests[0].options.error();h.requests[0].options.complete();
assert.equal(h.values.P41_TITLE,'old title');assert.equal(h.nodes['#refresh-youtube'].disabled,false);
h=setup();h.window.chessYouTubeMetadata(false);h.reply(0,{...h.success,duration:null});
assert.equal(h.values.P41_DURATION_SECONDS,'09:00','missing live runtime preserves existing duration');

// Retrieve Details is exclusive to YouTube forms with at least one blank field.
const fields=['P41_TITLE','P41_CREATOR','P41_DURATION_SECONDS','P41_PUBLISHED_ON'];
h=setup('123');assert.equal(h.nodes['#retrieve-youtube'].visible,false);assert.equal(h.nodes['#refresh-youtube'].visible,true);
h.window.chessYouTubeRetrieveDetails();assert.equal(h.requests.length,0);assert.equal(h.counts().confirmations,0);
for (const field of fields) {
 for (const blank of ['', '   \t ']) {
  h=setup('123');h.values[field]=blank;h.fire(field);
  assert.equal(h.requests.length,0,'clearing metadata cannot request automatically');
  assert.equal(h.nodes['#retrieve-youtube'].visible,true,field+' missing');assert.equal(h.nodes['#refresh-youtube'].visible,false);
  h.values[field]='filled';h.fire(field,'change');
  assert.equal(h.nodes['#retrieve-youtube'].visible,false);assert.equal(h.nodes['#refresh-youtube'].visible,true);
 }
}
h=setup('123');h.values.P41_TITLE='';h.fire('P41_TITLE');h.setConfirm(false);h.window.chessYouTubeRetrieveDetails();
assert.equal(h.requests.length,0);h.setConfirm(true);h.window.chessYouTubeRetrieveDetails();
assert.equal(h.requests.length,1);assert.equal(h.nodes['#retrieve-youtube'].disabled,true);assert.equal(h.nodes['#refresh-youtube'].disabled,true);
h.reply(0,h.success);
assert.equal(h.values.P41_TITLE,'official title');assert.equal(h.values.P41_CREATOR,'official channel');
assert.equal(h.values.P41_DURATION_SECONDS,'1:02:03');assert.equal(h.values.P41_PUBLISHED_ON,'20-Nov-2026');
assert.equal(h.nodes['#retrieve-youtube'].visible,false);assert.equal(h.nodes['#refresh-youtube'].visible,true);
assert.equal(h.nodes['#retrieve-youtube'].disabled,false);assert.equal(h.nodes['#refresh-youtube'].disabled,false);
h=setup('123');h.values.P41_CREATOR='';h.fire('P41_CREATOR');h.values.P41_PLATFORM='Vimeo';h.fire('P41_PLATFORM');h.window.chessYouTubeRetrieveDetails();
assert.equal(h.requests.length,0);assert.equal(h.nodes['#retrieve-youtube'].visible,false);assert.equal(h.nodes['#refresh-youtube'].visible,false);
for (const result of [null,{status:'unavailable',message:'Try later.'}]) {
 h=setup('123');h.values.P41_TITLE='';h.fire('P41_TITLE');h.window.chessYouTubeRetrieveDetails();h.reply(0,result);
 assert.equal(h.values.P41_TITLE,'');assert.equal(h.nodes['#retrieve-youtube'].visible,true);assert.equal(h.nodes['#retrieve-youtube'].disabled,false);
}
h=setup('123');h.values.P41_DURATION_SECONDS='';h.fire('P41_DURATION_SECONDS');h.window.chessYouTubeRetrieveDetails();h.reply(0,{...h.success,duration:null});
assert.equal(h.values.P41_DURATION_SECONDS,'');assert.equal(h.nodes['#retrieve-youtube'].visible,true);assert.equal(h.nodes['#refresh-youtube'].visible,false);
assert.deepEqual(h.notifications,['P41_TITLE','P41_CREATOR','P41_PUBLISHED_ON'],'missing duration emits no item change');
h=setup('123');h.values.P41_TITLE='';h.fire('P41_TITLE');h.window.chessYouTubeRetrieveDetails();
h.values.P41_CREATOR='my edit';h.fire('P41_CREATOR');h.reply(0,h.success);assert.equal(h.values.P41_CREATOR,'my edit');
h=setup('123');h.values.P41_TITLE='';h.fire('P41_TITLE');h.window.chessYouTubeRetrieveDetails();
h.values.P41_VIDEO_URL='https://youtu.be/dQw4w9WgXcQ';h.fire('P41_VIDEO_URL');h.window.chessYouTubeRetrieveDetails();
h.requests[0].options.success(h.success);h.requests[0].options.complete();
assert.equal(h.values.P41_TITLE,'');assert.equal(h.nodes['#retrieve-youtube'].disabled,true,'old cleanup cannot enable active lookup');
h.reply(1,h.success);assert.equal(h.nodes['#refresh-youtube'].disabled,false);assert.equal(h.nodes['#retrieve-youtube'].disabled,false);

for (const emptyUrl of ['', '   \t ']) {
 h=setup('123',{P41_VIDEO_URL:emptyUrl,P41_TITLE:''});
 assert.equal(h.requests.length,0);assert.equal(h.nodes['#retrieve-youtube'].visible,false);assert.equal(h.nodes['#refresh-youtube'].visible,false);
 h.window.chessYouTubeRetrieveDetails();h.window.chessYouTubeMetadata(true);assert.equal(h.requests.length,0);
 h.values.P41_VIDEO_URL='https://youtu.be/Abc_123-xyz';h.fire('P41_VIDEO_URL');
 assert.equal(h.nodes['#retrieve-youtube'].visible,true);assert.equal(h.nodes['#refresh-youtube'].visible,false);
 h.values.P41_VIDEO_URL=emptyUrl;h.fire('P41_VIDEO_URL');assert.equal(h.nodes['#retrieve-youtube'].visible,false);
 h.window.chessYouTubeRetrieveDetails();assert.equal(h.requests.length,0);
}

// Normal unsuppressed APEX item changes notify all four item/theme listeners.
h=setup('123');h.window.chessYouTubeMetadata(true);h.reply(0,h.success);
assert.deepEqual(h.notifications,fields);
h.window.chessYouTubeMetadata(true);
h.values.P41_DURATION_SECONDS='typed';h.fire('P41_DURATION_SECONDS','change');
h.values.P41_DURATION_SECONDS='1:02:03';h.fire('P41_DURATION_SECONDS','change');
h.reply(1,{...h.success,duration:'2:00:00'});
assert.equal(h.values.P41_DURATION_SECONDS,'1:02:03','manual edits after a metadata fill still count');
// A failed item update must release the programmatic-edit guard.
h=setup('123');h.window.chessYouTubeMetadata(true);h.failNext('P41_TITLE');
assert.throws(()=>h.requests[0].options.success(h.success),/setValue failed/);h.requests[0].options.complete();
h.window.chessYouTubeMetadata(true);
h.values.P41_CREATOR='typed';h.fire('P41_CREATOR');h.values.P41_CREATOR='old creator';h.fire('P41_CREATOR');
h.reply(1,h.success);assert.equal(h.values.P41_CREATOR,'old creator','finally resets metadata guard after a thrown item update');
'''.replace("CODE", json.dumps(code))
    subprocess.run(["node", "-e", harness], check=True, text=True)


def test_metadata_endpoint_is_authorised_and_reachable_through_plugin_controller() -> None:
    """Trace package and grant installation and restrict the authorised AJAX path."""
    paths: list[Path] = []

    def visit(path: Path) -> None:
        """Follow concrete relative Liquibase includes in execution order."""
        if path.suffix == ".xml":
            for node in ET.parse(path).getroot():
                if node.tag.endswith("include"):
                    child = (path.parent / node.attrib["file"]).resolve()
                    assert child.exists()
                    visit(child)
        else:
            paths.append(path)

    visit(ROOT / "db/liquibase/pluginController.xml")
    for kind in ("package_spec", "package_body", "grant"):
        path = (ROOT / f"db/schema/{kind}/chess_video_metadata_api.sql").resolve()
        assert paths.count(path) == 1
        sql = path.read_text()
        assert sql.startswith("--liquibase formatted sql\n")
        assert "--rollback " in sql
    spec = (ROOT / "db/schema/package_spec/chess_video_metadata_api.sql").resolve()
    body = (ROOT / "db/schema/package_body/chess_video_metadata_api.sql").resolve()
    assert paths.index(spec) < paths.index(body)
    sql = body.read_text()
    assert sql.count("make_rest_request(") == 1
    assert "p_url=>'https://www.googleapis.com/youtube/v3/videos'" in sql
    assert "p_credential_static_id=>'YOUTUBE_API_KEY'" in sql
    assert "p_transfer_timeout=>15" in sql
    assert "sqlerrm" not in sql.lower()
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    process = source.split("p_process_name=>'YOUTUBE_VIDEO_METADATA'", 1)[1].split("\n);", 1)[0]
    assert "p_security_scheme=>wwv_flow_imp.id(21969436581161538)" in process
    assert "fetch_metadata(apex_application.g_x01)" in process
    for name, static_id, callback in (
        ('RETRIEVE_YOUTUBE', 'retrieve-youtube', 'window.chessYouTubeRetrieveDetails()'),
        ('REFRESH_YOUTUBE', 'refresh-youtube', 'window.chessYouTubeMetadata(true)'),
    ):
        button = source.split(f"p_button_name=>'{name}'", 1)[1].split("\n);", 1)[0]
        assert f"p_button_static_id=>'{static_id}'" in button
        assert "p_button_action=>'REDIRECT_URL'" in button
        assert f"p_button_redirect_url=>'javascript:{callback};'" in button
    for name in ("chess_admin_tapi.sql", "chess_admin_tapi_eco.sql"):
        assert "chess_validation_api.youtube_video_id(p_video_url)" in (ROOT / "db/schema/package_body" / name).read_text()


def test_native_credential_template_contains_only_nonsecret_configuration() -> None:
    """Ship one native definition without calling its API for existing keys."""
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    blocks = re.findall(r"wwv_imp_workspace\.create_credential\(\n.*?\n\);", source, re.S)
    assert len(blocks) == 1
    block = blocks[0]
    expected = {
        "p_name": "'YouTube Data API'",
        "p_static_id": "'YOUTUBE_API_KEY'",
        "p_authentication_type": "'HTTP_QUERY_STRING'",
        "p_client_id": "'key'",
        "p_valid_for_urls": "'https://www.googleapis.com/youtube/v3/videos'",
        "p_prompt_on_install": "false",
    }
    for name, value in expected.items():
        assert f"{name}=>{value}" in block
    arguments = set(re.findall(r"[ ,](p_\w+)=>", block))
    assert arguments == {"p_id", *expected}
    assert not re.search(r"secret|password|dummy|placeholder|set_persistent|set_session|delete|remove", block, re.I)
    assert "set_persistent_credentials" not in source.lower()
    assert "set_session_credentials" not in source.lower()
    assert "prompt --workspace/credentials/youtube_api_key" in source
    runtime = (ROOT / "db/schema/package_body/chess_video_metadata_api.sql").read_text()
    assert "p_credential_static_id=>'YOUTUBE_API_KEY'" in runtime


def test_credential_import_never_calls_native_api_when_static_id_exists() -> None:
    """Require the sole credential operation to sit in the explicit absence branch."""
    source = (ROOT / "apex/orac_chess_explorer.sql").read_text()
    block = source.split("prompt --workspace/credentials/youtube_api_key\n", 1)[1].split("prompt --application/", 1)[0]
    match = re.fullmatch(
        r"declare\s+l_count pls_integer;\s+begin\s+"
        r"select count\(\*\) into l_count\s+from apex_workspace_credentials\s+"
        r"where workspace='ORAC' and static_id='YOUTUBE_API_KEY';\s+"
        r"if l_count=0\s+then\s+(wwv_imp_workspace\.create_credential\(.*?\);)\s+"
        r"end if;\s+end;\s+/\s*",
        block,
        re.S,
    )
    assert match, "Existing workspace credentials must bypass every credential API call"
    assert match[1].count("create_credential(") == 1
    assert source.lower().count("create_credential(") == 1
