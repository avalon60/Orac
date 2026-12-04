/** Render the offline PGN viewer fixture using Chrome and the DevTools Protocol.
 * Author: Clive Bostock
 * Date: 29-Nov-2026
 * Purpose: Verify touch sizing, keyboard scope, and real board rendering at representative sizes.
 * Usage: node plugins/orac_chess/browser/tests/viewer-rendered.mjs
 */
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {extname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const plugin = new URL('../../', import.meta.url);
const types = new Map([['.html', 'text/html'], ['.css', 'text/css'], ['.js', 'text/javascript'],
    ['.mjs', 'text/javascript'], ['.svg', 'image/svg+xml']]);
const server = createServer(async (request, response) => {
    const path = new URL(request.url, 'http://localhost').pathname;
    const file = new URL('.' + path, plugin);
    try {
        const type = types.get(extname(path));
        if (!file.href.startsWith(plugin.href) || !type) throw new Error('Unsupported resource');
        const bytes = await readFile(fileURLToPath(file));
        response.writeHead(200, {'Content-Type': type}).end(bytes);
    } catch {
        response.writeHead(404).end();
    }
});
const profile = await mkdtemp(join(tmpdir(), 'orac-pgn-chrome-'));
let chrome;

try {
    await new Promise((resolve, reject) => server.listen(0, '127.0.0.1', resolve).once('error', reject));
    chrome = spawn(process.env.ORAC_PGN_CHROME || 'google-chrome', [
        '--headless', '--disable-dev-shm-usage', '--remote-debugging-pipe', `--user-data-dir=${profile}`,
        ...process.argv.slice(2),
    ], {stdio: ['ignore', 'ignore', 'inherit', 'pipe', 'pipe']});
    const requests = new Map();
    let output = '';
    let id = 0;
    let sessionId;
    const rejectPending = error => {
        for (const {reject, timer} of requests.values()) {
            clearTimeout(timer);
            reject(error);
        }
        requests.clear();
    };
    chrome.once('error', rejectPending);
    chrome.once('exit', code => rejectPending(new Error(`Chrome exited with status ${code}`)));
    chrome.stdio[4].setEncoding('utf8').on('data', chunk => {
        output += chunk;
        let end;
        while ((end = output.indexOf('\0')) >= 0) {
            const result = JSON.parse(output.slice(0, end));
            output = output.slice(end + 1);
            const pending = requests.get(result.id);
            if (!pending) continue;
            requests.delete(result.id);
            clearTimeout(pending.timer);
            if (result.error) pending.reject(new Error(result.error.message));
            else pending.resolve(result.result);
        }
    });

    function send(method, params = {}) {
        return new Promise((resolve, reject) => {
            const request = ++id;
            const timer = setTimeout(() => {
                requests.delete(request);
                reject(new Error(`Chrome did not answer ${method}`));
            }, 10000);
            requests.set(request, {resolve, reject, timer});
            chrome.stdio[3].write(JSON.stringify({id: request, sessionId, method, params}) + '\0');
        });
    }

    async function evaluate(code) {
        const response = await send('Runtime.evaluate', {expression: code, awaitPromise: true, returnByValue: true});
        assert.ok(!response.exceptionDetails, response.exceptionDetails?.exception?.description || code);
        return response.result.value;
    }

    const button = (name, host = 'one') => `document.querySelector('#${host} button[aria-label="${name}"]')`;
    const status = (host = 'one') => evaluate(`document.querySelector('#${host} .orac-pgn-status').textContent`);
    const selected = () => evaluate(`[...document.querySelectorAll('#one [aria-current=step]')].map(node => +node.dataset.ply)`);
    const root = "document.querySelector('#one .orac-pgn-viewer')";
    const moves = "document.querySelector('#one .orac-pgn-moves')";
    const markerSquares = () => evaluate(`[...document.querySelectorAll('#one .marker-frame-primary')]
        .map(node => node.parentElement.dataset.square).sort()`);
    const orientation = () => evaluate(`document.querySelector('#one .coordinate.file').textContent`);
    const boardReady = condition => evaluate(`new Promise((resolve, reject) => {
        const deadline = performance.now() + 5000;
        function check() {
            if (${condition}) return resolve(true);
            if (performance.now() > deadline) return reject(new Error('Board did not render expected state'));
            requestAnimationFrame(check);
        }
        check();
    })`);
    const click = async selector => {
        const {x, y} = await evaluate(`(() => {
            const node = ${selector};
            node.scrollIntoView({block: 'center', inline: 'nearest'});
            const bounds = node.getBoundingClientRect();
            return {x: bounds.x + bounds.width / 2, y: bounds.y + bounds.height / 2};
        })()`);
        await send('Input.dispatchMouseEvent', {type: 'mousePressed', x, y, button: 'left', clickCount: 1});
        await send('Input.dispatchMouseEvent', {type: 'mouseReleased', x, y, button: 'left', clickCount: 1});
    };
    const keys = {ArrowLeft: 37, ArrowRight: 39, Home: 36, End: 35, Tab: 9, Enter: 13, ' ': 32};
    const press = async (key, modifiers = 0) => {
        const event = {key, windowsVirtualKeyCode: keys[key], modifiers};
        const text = key === 'Enter' ? '\r' : key === ' ' ? ' ' : '';
        await send('Input.dispatchKeyEvent', {type: text ? 'keyDown' : 'rawKeyDown', text, ...event});
        await send('Input.dispatchKeyEvent', {type: 'keyUp', ...event});
    };
    const load = async pgn => {
        await evaluate(`document.querySelector('#pgn').value = ${JSON.stringify(pgn)}`);
        await click("document.querySelector('#load')");
    };
    const geometry = () => evaluate(`(() => {
        const root = ${root}, board = root.querySelector('.orac-pgn-board');
        const controls = root.querySelector('.orac-pgn-controls');
        const rect = node => {
            const {x, y, width, height, bottom, right} = node.getBoundingClientRect();
            return {x, y, width, height, bottom, right};
        };
        const buttons = [...controls.querySelectorAll('button')].map(node => ({
            label: node.getAttribute('aria-label'), text: node.innerText.trim(),
            ...rect(node), disabled: node.disabled, weight: getComputedStyle(node).fontWeight,
            background: getComputedStyle(node).backgroundColor
        }));
        return {buttons, board: rect(board), controls: rect(controls), viewer: rect(root),
            viewport: document.documentElement.clientWidth, page: document.documentElement.scrollWidth,
            viewerScroll: root.scrollWidth, viewerWidth: root.clientWidth,
            moves: rect(${moves}), moveScroll: ${moves}.scrollHeight};
    })()`);

    console.log((await send('Browser.getVersion')).product);
    const {targetId} = await send('Target.createTarget', {url: 'about:blank'});
    ({sessionId} = await send('Target.attachToTarget', {targetId, flatten: true}));
    const url = `http://127.0.0.1:${server.address().port}/browser/fixture.html`;
    const labels = ['Previous position', 'Next position', 'First position', 'Last position', 'Flip board', 'Reset position'];
    const longGame = Array.from({length: 39}, (_, index) =>
        `${index * 2 + 1}. Nf3 Nf6 ${index * 2 + 2}. Ng1 Ng8`).join(' ') + ' 79. e4 e5 80. Nf3 Nc6 *';
    const resize = (width, height, mobile) => send('Emulation.setDeviceMetricsOverride',
        {width, height, deviceScaleFactor: 1, mobile});

    for (const [width, height, mobile] of [[1440, 900, false], [768, 1024, true], [1024, 768, true],
        [390, 844, true], [844, 390, true], [320, 640, true]]) {
        await resize(width, height, mobile);
        await send('Page.navigate', {url});
        await boardReady("document.querySelector('#one .pieces .piece')");
        await load(longGame);
        await boardReady("document.querySelectorAll('#one .orac-pgn-moves button').length === 160");
        const {buttons, board, controls, viewer, viewport, page, viewerScroll, viewerWidth, moves, moveScroll} = await geometry();
        assert.equal(await evaluate("window.innerWidth"), width);
        assert.equal(page, viewport);
        assert.equal(viewerScroll, viewerWidth);
        assert.deepEqual(buttons.map(item => item.label), labels);
        assert.deepEqual(buttons.map(item => item.disabled), [true, false, true, false, false, false]);
        assert.ok(buttons.every(item => item.width >= 44 && item.height >= 44 && item.right <= viewer.right));
        assert.ok(buttons.every((item, index) => item.text.includes(labels[index].split(' ')[0])));
        const [previous, next, first, last] = buttons;
        assert.equal(previous.y, next.y);
        assert.ok(next.x - previous.right >= 8);
        assert.ok(last.x - first.right >= 8);
        assert.ok(last.y - next.bottom >= 8);
        assert.ok(buttons[4].y - last.bottom >= 8);
        assert.ok(Number(next.weight) > Number(last.weight) && next.background !== last.background);
        assert.ok(moveScroll > moves.height);
        if (width === 1440) assert.ok(controls.x > board.right);
        if (width === 320 || width === 390) assert.ok(controls.y > board.bottom);
        console.log(`${width}×${height}: ${next.width.toFixed(1)}×${next.height} Next, ${last.y - next.bottom}px row gap, no overflow`);
    }

    await resize(1440, 900, false);
    await evaluate("document.querySelector('#one').style.width = '320px'; document.querySelector('#one').style.fontSize = '200%'");
    await boardReady(`${root}.scrollWidth <= ${root}.clientWidth`);
    const drawer = await geometry();
    assert.ok(drawer.controls.y > drawer.board.bottom);
    assert.equal(drawer.viewerScroll, drawer.viewerWidth);
    assert.ok(drawer.buttons.every(item => item.right <= drawer.viewer.right));
    console.log('320px desktop drawer with 200% text: stacked without overflow');

    await resize(390, 844, true);
    await send('Emulation.setTouchEmulationEnabled', {enabled: true});
    await send('Page.navigate', {url});
    await boardReady("document.querySelector('#one .pieces .piece')");
    await load(longGame);
    await boardReady("document.querySelectorAll('#one .orac-pgn-moves button').length === 160");
    for (let ply = 1; ply <= 6; ply++) {
        await evaluate(`${button('Next position')}.scrollIntoView({block: 'center'})`);
        await boardReady(`(() => {
            const next = ${button('Next position')};
            const box = next.getBoundingClientRect();
            return next.contains(document.elementFromPoint(box.right - 3, box.bottom - 3));
        })()`);
        const point = await evaluate(`(() => {
            const next = ${button('Next position')};
            const box = next.getBoundingClientRect();
            return {x: box.right - 3, y: box.bottom - 3};
        })()`);
        await send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [point]});
        await send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
        await boardReady(`document.querySelector('#one button[aria-current="step"][data-ply="${ply}"]')`);
        assert.deepEqual(await selected(), [ply]);
    }
    await click(button('Last position'));
    assert.deepEqual(await selected(), [160]);
    await send('Emulation.setTouchEmulationEnabled', {enabled: false});
    await resize(1440, 900, false);
    await click(button('First position'));
    await evaluate(`${root}.focus()`);
    await press('ArrowRight');
    assert.deepEqual(await selected(), [1]);
    await press('End');
    assert.deepEqual(await selected(), [160]);
    await evaluate(`${button('Previous position')}.focus()`);
    await press('Home');
    assert.deepEqual(await selected(), []);
    assert.equal(await evaluate(`document.activeElement === ${root}`), true);
    assert.equal(await evaluate(`getComputedStyle(${root}).outlineStyle`), 'solid');
    await press('Tab');
    assert.equal(await evaluate(`document.activeElement === ${button('Next position')}`), true);
    await press('Enter');
    assert.deepEqual(await selected(), [1]);
    await press(' ');
    assert.deepEqual(await selected(), [2]);
    const move = "document.querySelector('#one button[data-ply=\"79\"]')";
    await click(move);
    assert.deepEqual(await selected(), [79]);
    await press('ArrowRight');
    assert.deepEqual(await selected(), [80]);
    const editor = "document.querySelector('#pgn')";
    await evaluate(`${editor}.focus(); ${editor}.setSelectionRange(3, 3)`);
    await press('ArrowLeft');
    assert.equal(await evaluate(`${editor}.selectionStart`), 2);
    await press('Home');
    assert.equal(await evaluate(`${editor}.selectionStart`), 0);
    await press('End');
    assert.ok(await evaluate(`${editor}.selectionStart`) > 0);
    assert.deepEqual(await selected(), [80]);
    await evaluate(`${root}.append(Object.assign(document.createElement('a'), {id: 'fixture-link', href: '#pgn', textContent: 'Outside viewer controls'}));
        document.querySelector('#fixture-link').focus();
        ${root}.append(Object.assign(document.createElement('select'), {id: 'fixture-select'}));
        document.querySelector('#fixture-select').add(new Option('One', '1'));
        document.querySelector('#fixture-select').add(new Option('Two', '2'));
    `);
    await press('End');
    assert.deepEqual(await selected(), [80]);
    await evaluate("document.querySelector('#fixture-select').focus()");
    await press('End');
    assert.equal(await evaluate("document.querySelector('#fixture-select').value"), '2');
    assert.deepEqual(await selected(), [80]);
    await evaluate(`${root}.focus()`);
    for (const modifier of [1, 2, 4, 8]) await press('ArrowRight', modifier);
    assert.deepEqual(await selected(), [80]);
    await evaluate("document.querySelector('#two .orac-pgn-viewer').focus()");
    await press('ArrowRight');
    assert.match(await status('two'), /1 of 11 half-moves/);
    assert.deepEqual(await selected(), [80]);

    await evaluate(`${root}.focus()`);
    for (let pair = 0; pair < 6; pair++) {
        await press('ArrowRight');
        await press('ArrowLeft');
    }
    assert.deepEqual(await selected(), [80]);
    await press('End');
    await boardReady("document.querySelector('#one .pieces [data-square=c6] .piece') && document.querySelectorAll('#one .marker-frame-primary').length === 2");
    assert.match(await status(), /160 of 160/);
    assert.deepEqual(await markerSquares(), ['b8', 'c6']);
    await click(button('Flip board'));
    await boardReady("document.querySelector('#one .coordinate.file')?.textContent === 'h'");
    await boardReady("document.querySelectorAll('#one .marker-frame-primary').length === 2");
    assert.deepEqual(await markerSquares(), ['b8', 'c6']);
    assert.deepEqual(await selected(), [160]);
    assert.ok(await evaluate("!!document.querySelector('#one .pieces [data-square=c6] .piece')"));
    await evaluate(`${moves}.scrollTop = ${moves}.scrollHeight`);
    assert.ok(await evaluate(`${moves}.scrollTop > 0`));
    await click(button('Reset position'));
    await boardReady("document.querySelector('#one .coordinate.file')?.textContent === 'a'");
    assert.equal(await orientation(), 'a');
    assert.deepEqual(await selected(), []);
    await boardReady("document.querySelectorAll('#one .marker-frame-primary').length === 0");
    assert.deepEqual(await markerSquares(), []);
    await click("document.querySelector('#invalid')");
    assert.match(await status(), /cannot be displayed/);
    assert.ok(await evaluate("[...document.querySelectorAll('#one button[aria-label]')].every(button => button.disabled)"));
    await click("document.querySelector('#empty')");
    assert.equal(await status(), 'No PGN available.');
    await click("document.querySelector('#replace')");
    await boardReady("document.querySelector('#one .pieces .piece')");
    assert.match(await status(), /Initial position — 8 half-moves/);
    assert.deepEqual(await selected(), []);
    assert.match(await status('two'), /1 of 11 half-moves/);

    await evaluate(`(async () => {
        const {PgnViewer} = await import('/browser/viewer.mjs');
        const gambit = document.body.appendChild(Object.assign(document.createElement('div'), {id: 'gambit'}));
        window.gambitViewer = new PgnViewer({container: gambit});
    })()`);
    const gambitFile = `document.querySelector('#gambit .coordinate.file')?.textContent`;
    const lines = [
        ['1. e4 e5 2. Nc3 Nf6 3. f4 *', 'w', 'a'], // Vienna
        ['1. e4 e5 2. Nf3 Nf6 3. Nxe5 Nc6 *', 'b', 'h'], // Stafford
        ['1. e4 e5 2. Nc3 Nf6 3. f4 *', 'w', 'a'],
        ['1. e4 d5 2. exd5 Nf6 3. c4 e6 *', 'b', 'h'], // Icelandic-Palme
        ['1. e4 c5 2. d4 cxd4 3. c3 *', 'w', 'a'], // Smith-Morra
    ];
    for (const [pgn, side, file] of lines) {
        assert.ok(await evaluate(`gambitViewer.loadPgn(${JSON.stringify(pgn)}, null, '${side}')`));
        await boardReady(`${gambitFile} === '${file}'`);
        assert.equal(await evaluate('gambitViewer.game.initialFen.split(" ")[1]'), 'w');
    }
    const initialFen = await evaluate('gambitViewer.game.initialFen');
    await click(button('Flip board', 'gambit'));
    await click(button('Next position', 'gambit'));
    await boardReady(`${gambitFile} === 'h'`);
    await boardReady("document.querySelectorAll('#gambit .marker-frame-primary').length === 2");
    await click(button('Reset position', 'gambit'));
    assert.equal(await evaluate(gambitFile), 'h');
    assert.equal(await evaluate('gambitViewer.ply'), 0);
    assert.equal(await evaluate('gambitViewer.game.positions[0]'), initialFen);
    assert.ok(await evaluate("gambitViewer.loadPgn('1. e4 e5 *', null, 'b')"));
    await boardReady(`${gambitFile} === 'h'`);
    assert.ok(await evaluate("gambitViewer.loadPgn('1. e4 *')"));
    await boardReady(`${gambitFile} === 'a'`);
    await click(button('Flip board', 'gambit'));
    await boardReady(`${gambitFile} === 'h'`);
    assert.ok(await evaluate("gambitViewer.loadPgn('1. d4 *', null, 'w')"));
    await boardReady(`${gambitFile} === 'a'`);
    assert.ok(await evaluate("gambitViewer.loadPgn('1. e4 *', null, 'BLACK')"));
    await boardReady(`${gambitFile} === 'h'`);
    await click(button('Reset position', 'gambit'));
    await boardReady(`${gambitFile} === 'a'`);

    console.log('Touch, keyboard, markers, gambit orientation, reset and reload passed');
} finally {
    if (chrome && chrome.exitCode === null && chrome.signalCode === null) {
        const stopped = new Promise(resolve => chrome.once('exit', resolve));
        chrome.kill();
        await stopped;
    }
    server.close();
    await rm(profile, {recursive: true, force: true, maxRetries: 3});
}
