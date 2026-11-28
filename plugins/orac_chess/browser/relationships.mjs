/** Shared relationship drawer return and association-only unlink handling.
 * Author: Clive Bostock
 * Date: 28-Nov-2026
 * Description: Maintain signed relationship controls without submitting unsaved form fields.
 * Codex-assisted generated/modified.
 * Codex SDK reviewability guardrails followed.
 * Usage: installRelationships({page, entity}) from generated APEX regions.
 */
export function installRelationships({page, entity}, root = document) {
    const apex = window.apex;
    const $ = apex.jQuery;
    const prefix = `P${page}_`;
    const item = name => apex.item(prefix + name);
    let busy = false;
    const pending = new Map();
    const allowed = new Set(Array.from(root.querySelectorAll('[id^="chess-related-"]'), node => node.id.slice('chess-related-'.length)));
    const refreshAfterChange = (relationship, version) => {
        const nextVersion = String(version);
        const versionChanged = nextVersion !== String(item('ROW_VERSION').getValue());
        item('ROW_VERSION').setValue(nextVersion, null, true);
        // Every relationship on this form signs its controls with the same origin version.
        for (const name of versionChanged ? allowed : [relationship]) {
            apex.region(`chess-related-${name}`).refresh();
        }
    };
    // APEX can consume a dialog link before a bubbling document listener runs.
    root.addEventListener('click', event => {
        const link = event.target.closest('[data-chess-drawer]');
        if (link && root.contains(link) && allowed.has(link.dataset.chessDrawer)) {
            pending.set(link.dataset.chessDrawer, link.dataset.token);
        }
    }, true);
    root.addEventListener('click', event => {
        const button = event.target.closest('[data-chess-unlink]');
        if (!button || !root.contains(button)) return;
        const relationship = button.dataset.chessUnlink;
        if (!allowed.has(relationship) || busy) return;
        apex.message.confirm(`Unlink ${button.dataset.label}? The shared record will be retained.`, ok => {
            if (!ok) return;
            const observedId = String(item(`${entity.toUpperCase()}_ID`).getValue());
            const observedVersion = String(item('ROW_VERSION').getValue());
            busy = true;
            button.disabled = true;
            apex.server.process('RELATIONSHIP_UNLINK', {
                x01: relationship, x02: button.dataset.target,
                pageItems: [`${prefix}${entity.toUpperCase()}_ID`, `${prefix}ROW_VERSION`, `${prefix}VIEW_MODE`, `${prefix}VIEW_NONCE`, `${prefix}VIEW_CONTEXT`].map(name => `#${name}`).join(',')
            }, {
                dataType: 'json',
                success(data) {
                    if (String(item(`${entity.toUpperCase()}_ID`).getValue()) !== observedId || String(item('ROW_VERSION').getValue()) !== observedVersion) return;
                    if (data.relationship !== relationship || !Number.isSafeInteger(data.version)) return;
                    refreshAfterChange(relationship, data.version);
                },
                error(_xhr, _status, error) { apex.message.showErrors([{type: 'error', location: 'page', message: String(error || 'Unable to unlink. Reopen Edit and try again.'), unsafe: false}]); },
                complete() { busy = false; button.disabled = false; }
            });
        });
    });
    $(root).on('apexafterclosedialog.chessRelationships', (_event, data) => {
        if (!data) return;
        const key = Object.keys(data).find(name => /^P\d+_RD_REL$/.test(name));
        if (!key) return;
        const drawer = key.slice(0, -3);
        const relationship = data[key];
        if (!allowed.has(relationship) || String(data[drawer + 'ID']) !== String(item(`${entity.toUpperCase()}_ID`).getValue())) return;
        // A return must belong to this exact open dialog, never another tab/render.
        if (pending.get(relationship) !== String(data[drawer + 'TOKEN'])) return;
        if (String(data[drawer + 'EXPECTED']) !== String(item('ROW_VERSION').getValue())) return;
        const version = Number(data[drawer + 'NEW_VERSION']);
        if (!Number.isSafeInteger(version) || version < 1) return;
        pending.delete(relationship);
        refreshAfterChange(relationship, version);
    });
    $(root).on('apexbeforepagesubmit.chessRelationships', () => {
        if (busy) { apex.message.alert('Wait for the relationship change to finish before saving.'); return false; }
        return undefined;
    });
}
