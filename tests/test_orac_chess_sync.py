"""Check Chess.com request boundaries and exported browser code offline."""
# Author: Clive Bostock
# Date: 03-Dec-2026
# Description: Exercise the exported navigation and durable-status presentation.
# Purpose: Keep provider jobs out of poll and page-load paths.
# Usage: python -m pytest tests/test_orac_chess_sync.py

from pathlib import Path
import json
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1] / 'plugins/orac_chess'
APEX = ROOT / 'apex/orac_chess_explorer.sql'
SCHEMA = ROOT / 'db/schema'


def _exported_javascript(section: str, attribute: str) -> str:
    block = section.split(attribute + '=>wwv_flow_string.join(wwv_flow_t_varchar2(\n', 1)[1]
    block = block.split('))\n', 1)[0]
    return '\n'.join(
        item.replace("''", "'")
        for item in re.findall(r"^'((?:[^']|'')*)',?$", block, flags=re.M)
    )


def _execute(javascript: str, assertions: str) -> None:
    command = f'const exportedCode = {json.dumps(javascript)};\n{assertions}'
    result = subprocess.run(['node', '-e', command], check=False, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


def test_unconfigured_menu_has_no_destination_and_blocks_activation() -> None:
    """Run the exported navigation action against the disabled and enabled menu states."""
    source = APEX.read_text()
    navigation = source.split('-- BEGIN CHESS.COM NAVIGATION\n')[1].split('-- END CHESS.COM NAVIGATION')[0]
    assert "p_list_item_link_target=>'#chess-com-unconfigured'" in navigation
    assert 'chess_sync_api.configured = 0' in navigation
    assert 'chess_sync_api.configured = 1' in navigation
    assert "p_list_item_link_text=>'Preferences'" in navigation
    disabled = source.split('-- BEGIN CHESS.COM DISABLED MENU\n')[1].split('-- END CHESS.COM DISABLED MENU')[0]
    _execute(_exported_javascript(disabled, 'p_attribute_01'), r"""
const assert = require('node:assert/strict');
const attributes = new Map([['href', '#chess-com-unconfigured']]);
const events = new Map();
const link = {
    setAttribute: (key, value) => attributes.set(key, value),
    removeAttribute: (name) => attributes.delete(name),
    hasAttribute: (name) => attributes.has(name),
    addEventListener: (event, handle) => events.set(event, handle),
    style: {}
};
global.document = {querySelector: () => link};
new Function(exportedCode)();
assert.equal(attributes.get('aria-disabled'), 'true');
assert.equal(attributes.get('role'), 'link');
assert.equal(attributes.has('href'), false);
assert.equal(link.style.opacity, '.6');
for (const eventType of ['click', 'keydown']) {
    let cancelled = false;
    events.get(eventType)({
        type: eventType,
        key: 'Enter',
        preventDefault: () => { cancelled = true; },
        stopImmediatePropagation: () => {}
    });
    assert.equal(cancelled, true);
}
global.document.querySelector = () => null;
new Function(exportedCode)();
""")


_STATUS_HARNESS = r"""
const assert = require('node:assert/strict');
const fields = new Map();
for (const name of ['state', 'activity', 'progress', 'freshness', 'reconnect', 'reason',
                    'archivesProcessed', 'retrieved', 'imported', 'skipped', 'excluded', 'failed',
                    'lastSuccess', 'months', 'history', 'historyEntries']) {
    fields.set(name, {textContent: '', rows: [], dataset: {},
        get childElementCount() { return this.rows.length; },
        replaceChildren() { this.rows = []; }, append(node) { this.rows.push(node); },
        removeAttribute(name) { delete this[name]; },
        addEventListener(name, callback) { this[name] = callback; }});
}
const report = {dataset: {preferencesVersion: '3'},
    querySelector: (selector) => fields.get(selector.match(/"([^"]+)"/)[1])};
const buttons = {'chess-sync-validate': {}, 'chess-sync-submit': {}};
global.document = {
    getElementById: (id) => id === 'chess-sync-progress' ? report : buttons[id],
    createElement: () => ({textContent: ''})
};
const timers = new Map();
let timerId = 0;
let reloads = 0;
let requests = 0;
let request = null;
const diagnostics = [];
global.window = {
    addEventListener(name, callback) { this[name] = callback; },
    setTimeout(callback, delay) {
        timers.set(++timerId, {callback, delay});
        return timerId;
    },
    clearTimeout: (id) => timers.delete(id),
    location: {reload: () => { reloads += 1; }}
};
function tick(delay) {
    assert.equal(timers.size, 1, 'At most one watchdog or scheduled poll');
    const [[id, timer]] = timers;
    assert.equal(timer.delay, delay);
    timers.delete(id);
    timer.callback();
}
function actionsDisabled(expected) {
    assert.equal(buttons['chess-sync-validate'].disabled, expected);
    assert.equal(buttons['chess-sync-submit'].disabled, expected);
}
global.apex = {
    jQuery: (callback) => callback(),
    debug: {info(...args) { diagnostics.push(args); }, warn(...args) { diagnostics.push(args); }},
    server: {process(name, args, options) {
        assert.equal(name, 'CHESS_SYNC_STATUS');
        assert.deepEqual(args, {});
        assert.equal(options.dataType, 'json');
        assert.equal(request, null, 'Do not start a second status request');
        requests += 1;
        request = {
            done(callback) { this.resolve = callback; return this; },
            fail(callback) { this.reject = callback; return this; },
            abort() { fail(0, 'abort'); }
        };
        return request;
    }}
};
function respond(value) {
    const previous = request;
    request = null;
    previous.resolve(value);
}
function fail(code, reason = 'error') {
    const previous = request;
    request = null;
    previous.reject({status: code, responseText: 'PRIVATE DATA'}, reason, 'PRIVATE ERROR');
}
const runId = 'A'.repeat(32);
const baseline = {preferencesVersion: 3, runId, state: 'RUNNING', action: 'VALIDATE',
    activity: {state: 'RUNNING', action: 'VALIDATE', stage: 'Checking Chess.com profile'},
    sync: {state: 'PARTIAL', reason: 'Some archives had problems.',
        archivesProcessed: 2, retrieved: 10, imported: 5, skipped: 2, excluded: 2, failed: 1,
        months: [{month: '2026-12', reason: 'An invalid game was present.', retryable: 'Y'}]},
    history: [{state: 'SUCCEEDED', createdAt: '2026-11-30T10:00:00Z', durationSeconds: 65.2}],
    lastSuccess: '2026-11-30T10:01:05Z'};
const start = () => new Function(exportedCode)();
"""


def test_dashboard_keeps_sync_results_during_validation_and_refreshes_preferences() -> None:
    """Exercise persisted stats, archive presentation and account identity changes."""
    page = APEX.read_text().split('prompt --application/pages/page_00131\n')[1]
    _execute(_exported_javascript(page, 'p_javascript_code'), _STATUS_HARNESS + r"""
start();
actionsDisabled(true);
respond(baseline);
assert.equal(fields.get('state').textContent, 'Partially completed');
assert.equal(fields.get('failed').textContent, '1');
assert.ok(fields.get('lastSuccess').textContent.includes('2026'));
assert.equal(fields.get('reason').textContent, 'Some archives had problems.');
assert.equal(fields.get('activity').textContent, 'Validation: Checking Chess.com profile');
assert.equal(fields.get('progress').hidden, false);
assert.equal(fields.get('progress').value, undefined);
const december = new Intl.DateTimeFormat(undefined, {month: 'long', year: 'numeric', timeZone: 'UTC'})
    .format(new Date('2026-12-01T00:00:00Z'));
assert.ok(fields.get('months').rows[0].textContent.startsWith(december));
assert.match(fields.get('months').rows[0].textContent, /invalid game.*Retry available/);
assert.match(fields.get('historyEntries').rows[0].textContent, /Succeeded \(1m 5s\)$/);
tick(3000);
respond({...baseline, action: 'SYNC', activity: {state: 'RUNNING', action: 'SYNC',
    stage: 'Processing 2026-12', archivePosition: 3, archiveTotal: 15}});
assert.equal(fields.get('activity').textContent, 'Processing ' + december + ' (archive 3 of 15)');
assert.equal(fields.get('progress').value, 2);
assert.equal(fields.get('progress').max, 15);
assert.equal(fields.get('archivesProcessed').textContent, '2');
tick(3000);
respond({...baseline, action: 'SYNC', activity: {state: 'RUNNING', action: 'SYNC',
    stage: 'Processing 2026-12'}});
assert.equal(fields.get('activity').textContent, 'Processing ' + december);
assert.equal(fields.get('progress').value, undefined);
tick(3000);
respond({...baseline, state: 'FAILED',
    activity: {state: 'FAILED', action: 'VALIDATE', reason: 'Account is unavailable.'}});
assert.equal(reloads, 1);
assert.equal(timers.size, 0);
assert.equal(fields.get('activity').textContent, 'Validation: Failed - Account is unavailable.');
assert.equal(fields.get('progress').hidden, true);
start();
const newAccount = {...baseline, preferencesVersion: 4, action: 'SYNC', state: 'FAILED',
    sync: null, activity: null, history: [], lastSuccess: null};
respond(newAccount);
assert.equal(reloads, 2, 'Refresh account when validation changed before the initial status poll');
report.dataset.preferencesVersion = '4';
start();
respond({...newAccount, activity: {state: 'FAILED', action: 'SYNC', reason: 'Identity changed.'}});
assert.equal(fields.get('state').textContent, 'No sync yet');
assert.equal(fields.get('failed').textContent, '--');
assert.equal(fields.get('months').hidden, true);
assert.equal(fields.get('history').hidden, true);
assert.equal(fields.get('activity').textContent, 'Sync: Failed - Identity changed.');
assert.equal(timers.size, 0);
actionsDisabled(false);
start();
respond({...newAccount, state: 'RUNNING', stage: 'Other username'});
actionsDisabled(true);
assert.equal(fields.get('activity').textContent, '');
assert.equal(fields.get('progress').hidden, true);
tick(3000);
respond(newAccount);
assert.equal(reloads, 3, 'Poll owner activity without displaying another account');
""")


def test_dashboard_recovers_status_without_restarting_sync() -> None:
    """Exercise serialized polling, stale snapshots, retries, timeouts and re-entry."""
    page = APEX.read_text().split('prompt --application/pages/page_00131\n')[1]
    _execute(_exported_javascript(page, 'p_javascript_code'), _STATUS_HARNESS + r"""
const process = apex.server.process;
apex.server.process = function () {
    apex.server.process = process;
    throw new Error('PRIVATE EXCEPTION');
};
start();
assert.equal(fields.get('freshness').textContent, 'Status unavailable. Reconnecting...');
tick(3000);
respond(baseline);
tick(3000);
fail(503);
assert.equal(fields.get('state').textContent, 'Partially completed');
assert.equal(fields.get('imported').textContent, '5');
assert.equal(fields.get('freshness').textContent, 'Status may be out of date. Reconnecting...');
assert.equal(fields.get('reconnect').hidden, true);
actionsDisabled(true);
tick(3000);
respond({...baseline, state: {toString: null, valueOf: null}});
assert.equal(fields.get('imported').textContent, '5');
assert.equal(reloads, 0, 'Malformed terminal response cannot trigger a reload');
tick(6000);
fail(200, 'APEX');
tick(12000);
fail(429);
tick(24000);
fail(200, 'parsererror');
tick(30000);
const expiredRequest = request;
tick(15000);
expiredRequest.resolve({...baseline, state: 'SUCCEEDED'});
assert.equal(reloads, 0, 'An aborted request cannot update the page');
assert.equal(timers.size, 0);
assert.equal(fields.get('reconnect').hidden, false);
assert.equal(fields.get('freshness').textContent, 'Status may be out of date. Reconnect to try again.');
fields.get('reconnect').click();
const reconnectRequests = requests;
fields.get('reconnect').click();
assert.equal(requests, reconnectRequests);
assert.equal(fields.get('reconnect').disabled, true);
respond({...baseline, action: 'SYNC', state: 'SUCCEEDED', activity: null,
    sync: {...baseline.sync, state: 'SUCCEEDED', reason: null, months: [], imported: 163}});
assert.equal(fields.get('freshness').textContent, '');
assert.equal(fields.get('reconnect').hidden, true);
assert.equal(fields.get('state').textContent, 'Succeeded');
assert.equal(fields.get('imported').textContent, '163');
assert.equal(timers.size, 0);
assert.equal(reloads, 1);
assert.ok(diagnostics.some((entry) => entry[0] === 'Chess.com status restored' && entry[1] === runId));
assert.doesNotMatch(JSON.stringify(diagnostics), /PRIVATE/);

start();
fail(401);
assert.equal(timers.size, 0);
assert.equal(fields.get('reconnect').hidden, false);
assert.equal(fields.get('freshness').textContent, 'Status unavailable. Reconnect to try again.');
fields.get('reconnect').click();
respond({...baseline, action: null, state: null, activity: null, sync: null, history: []});
actionsDisabled(false);
assert.equal(timers.size, 0);
window.pageshow({persisted: true});
actionsDisabled(true);
respond({...baseline, state: 'SUCCEEDED', action: 'SYNC', activity: null});
actionsDisabled(false);
assert.equal(reloads, 1);
assert.equal(timers.size, 0);

start();
respond(baseline);
tick(3000);
fail(0);
tick(3000);
respond(baseline);
assert.equal(fields.get('freshness').textContent, '');
tick(3000);
fail(503);
tick(3000);
respond(baseline);
actionsDisabled(true);

tick(3000);
request.abort = () => { throw new Error('PRIVATE ABORT ERROR'); };
tick(15000);
assert.equal(fields.get('freshness').textContent,
    'Status may be out of date. Waiting for the status request to finish.');
assert.equal(timers.size, 0);
const stuckRequests = requests;
window.pageshow({persisted: true});
assert.equal(requests, stuckRequests, 'An abort error must not allow overlapping requests');
respond(baseline);
assert.equal(fields.get('freshness').textContent, '');
assert.doesNotMatch(JSON.stringify(diagnostics), /PRIVATE/);
""")


def test_status_cannot_dispatch_and_withdrawal_keeps_ownership_guards() -> None:
    """Pin the allowed APEX grant and verify the worker fence precedes removal."""
    facade = (SCHEMA / 'package_body/chess_sync_api.sql').read_text()
    read_path = facade.split('function status return clob', 1)[1]
    assert 'request_owner' in read_path
    assert 'owner_name=l_owner and username=l_username' in read_path
    assert not re.search(r'\b(update|insert|delete|commit|dbms_scheduler|dispatch_run|reconcile_run)\b', read_path)
    grants = (SCHEMA / 'grant/chess_sync_api.sql').read_text()
    assert 'grant execute on orac_chess.chess_sync_api to orac_apx_pub;' in grants
    withdraw = (ROOT / 'db/recovery/mle/withdraw.sql').read_text()
    assert withdraw.index('chess_sync_dispatch_api.withdraw') < withdraw.index('@@chess_sync_worker.sql')
    assert withdraw.index('@@chess_sync_worker.sql') < withdraw.index('drop function')
    assert 'CHESS.COM PAGES' not in (ROOT / 'apex/recovery/orac_chess_admin_readonly.sql').read_text()
    game_view = (SCHEMA / 'view/chess_game_v.sql').read_text()
    assert 'import_owner is null or import_owner =' in game_view
    assert 'chess_request_owner' in game_view


def test_recorded_replays_precede_configuration_and_dispatch_checks() -> None:
    """Keep resending an accepted action a read-only operation after preference changes."""
    facade = (SCHEMA / 'package_body/chess_sync_api.sql').read_text()
    lookup = facade.split('function find_replay(', 1)[1].split('function replay(', 1)[0]
    assert 'owner_name=p_owner and submission_key=p_submission_key' in lookup
    assert 'l_action<>p_action' in lookup
    replay = facade.split('function replay(', 1)[1].split('function submit(', 1)[0]
    assert 'request_owner' in replay
    assert 'find_replay' in replay
    assert not re.search(r'configured|preferences|dispatch_run|reconcile_run|for update', replay)
    submit = facade.split('function submit(', 1)[1]
    fast_path = submit.split('l_existing := find_replay', 1)[1].split('select accepting_jobs', 1)[0]
    assert 'return rawtohex(l_existing)' in fast_path
    assert 'dispatch_run' not in fast_path
    action = APEX.read_text().split('-- BEGIN CHESS.COM REPLAY\n')[1].split('-- END CHESS.COM REPLAY')[0]
    assert 'chess_sync_api.replay(' in action
    assert 'chess_sync_api.submit(' not in action
    assert 'CHESS_SYNC_REPLAY' not in (ROOT / 'apex/recovery/orac_chess_admin_readonly.sql').read_text()


def test_scheduler_mutation_has_a_fresh_exact_definition_check() -> None:
    """Require an exact binding before enabling or fencing a retained job."""
    dispatch = (SCHEMA / 'package_body/chess_sync_dispatch_api.sql').read_text()
    binding = dispatch.split('function definition_matches(', 1)[1].split('function pre_attempt_job(', 1)[0]
    assert 'l_arguments=2 and l_matches=2' in binding
    assert 'value=rawtohex(p_run.run_id)' in binding
    assert 'value=rawtohex(p_run.nonce)' in binding
    assert binding.rstrip().endswith('return false;\n  end;')
    pre_attempt = dispatch.split('function pre_attempt_job(', 1)[1].split('procedure mark_attempt(', 1)[0]
    assert "p_job.enabled='FALSE' and p_job.state='DISABLED'" in pre_attempt
    assert 'p_job.last_start_date is null' in pre_attempt
    assert 'user_scheduler_running_jobs' in pre_attempt
    assert 'user_scheduler_job_run_details' in pre_attempt
    for name, next_name in (('enable_job', 'fence_job'), ('fence_job', 'reconcile_run')):
        action = dispatch.split('procedure ' + name, 1)[1].split('procedure ' + next_name, 1)[0]
        assert action.index('select * into l_job') < action.index('definition_matches') < action.index('dbms_scheduler.')


def test_provider_mle_metadata_uses_one_authoritative_parse() -> None:
    """Verify the imported metadata comes from the canonical PGN parser."""
    bridge = (ROOT / 'tools/mle/production_bridge.mjs').read_text()
    policy = (ROOT / 'tools/mle/validator.mjs').resolve().as_uri()
    bridge = bridge.replace("'orac-chess-policy'", json.dumps(policy))
    _execute(bridge, r"""
const assert = require('node:assert/strict');
const source = 'data:text/javascript;base64,' + Buffer.from(exportedCode).toString('base64');
const oracleClob = (data) => ({length: () => data.length, getData: () => data});
(async function () {
    const {pgnGameMetadata} = await import(source);
    const header = `[White "First"]\n[Black "Second"]\n[Date "2026.12.03"]\n[ECO "A00"]\n[Result "1-0"]\n\n`;
    const longPgn = header + '1. e4 ' + ('{' + 'x'.repeat(2500) + '} ').repeat(15) + 'e5 1-0';
    assert.ok(longPgn.length > 32768);
    assert.deepEqual(JSON.parse(pgnGameMetadata(oracleClob(longPgn))), {
        white: 'First', black: 'Second', event: null, site: null, date: '2026.12.03',
        eco: 'A00', result: '1-0'
    });
    assert.equal(pgnGameMetadata(oracleClob(header + '1. Qe8 1-0')), null);
    assert.equal(pgnGameMetadata(oracleClob(header + '1. e4 e5 0-1')), null);
})().catch((err) => { console.error(err); process.exitCode = 1; });
""")
    tapi = (SCHEMA / 'package_body/chess_admin_tapi_eco.sql').read_text()
    import_path = tapi.split('function import_provider_game(', 1)[1].split('procedure delete_game(', 1)[0]
    assert import_path.count('chess_validation_api.import_headers(') == 1
    assert 'chess_validation_api.pgn_header(' not in import_path
    assert 'save_game(' not in import_path


def test_structural_sql_accepts_only_absent_or_exact_shapes() -> None:
    """Check the generated DDL uses one complete conditional block per changeset."""
    paths = [SCHEMA / 'alter_table/chess_game_provider.sql', *(SCHEMA / 'table').glob('chess_sync*.sql')]
    for controller in ('09_admin_views', '20_chess_sync'):
        source = (ROOT / f'db/liquibase/controllers/{controller}.xml').read_text()
        paths.extend(SCHEMA / name for name in re.findall(r'\.\./\.\./schema/(constraint_[^"]+)', source))
    assert len(paths) == len(set(paths))
    for path in paths:
        source = path.read_text()
        assert source.count('endDelimiter:/') == 1, path
        assert source.count("execute immediate q'~") == 1, path
        assert source.count("~';") == 1, path
        assert source.count('\n/\n') == 1, path
        assert 'raise_application_error' in source and 'MARK_RAN' not in source, path


def test_worker_matches_the_effective_owner_and_exact_running_job() -> None:
    """Allow gateway-created jobs only while their bound Scheduler session is running."""
    worker = (SCHEMA / 'package_body/chess_sync_worker.sql').read_text()
    entry = worker.split('procedure execute_run(', 1)[1]
    assert "sys_context('USERENV','CURRENT_USER')" in entry
    assert "'SESSION_USER'" not in entry
    assert 'run_id=l_id and nonce=l_nonce' in entry
    assert 'user_scheduler_running_jobs' in entry
    assert 'user_scheduler_jobs' in entry
    assert "r.session_id=to_number(sys_context('USERENV','SID'))" in entry
    assert "r.running_instance=to_number(sys_context('USERENV','INSTANCE'))" in entry
    assert "j.job_action='ORAC_CHESS.CHESS_SYNC_WORKER.EXECUTE_RUN'" in entry
    assert 'j.number_of_arguments=2' in entry
    assert "j.comments='ORAC Chess.com sync '||p_run_id||' '||p_nonce" in entry
    assert 'argument_position=1 and value=p_run_id' in entry
    assert 'argument_position=2 and value=p_nonce' in entry
    assert entry.index('if l_matches<>2') < entry.index('work(l_id,l_nonce,false)')
