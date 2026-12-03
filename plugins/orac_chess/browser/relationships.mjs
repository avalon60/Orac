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
    const refreshAfterChange = (relationship, version, originatingOnly = false) => {
        const nextVersion = String(version);
        const versionChanged = nextVersion !== String(item('ROW_VERSION').getValue());
        item('ROW_VERSION').setValue(nextVersion, null, true);
        // Every relationship on this form signs its controls with the same origin version.
        for (const name of versionChanged && !originatingOnly ? allowed : [relationship]) {
            apex.region(`chess-related-${name}`).refresh();
        }
    };
    // APEX can consume a dialog link before a bubbling document listener runs.
    root.addEventListener('click', event => {
        const link = event.target.closest('[data-chess-drawer]');
        if (!link || !root.contains(link) || !allowed.has(link.dataset.chessDrawer)) return;
        const relationship = link.dataset.chessDrawer;
        const rendered = link.closest?.('[data-chess-render-version]');
        if (rendered && rendered.dataset.chessRenderVersion !== String(item('ROW_VERSION').getValue())) {
            // A previous drawer advanced this record. Refresh this sibling when
            // requested, then use the returned APEX URL and signature.
            event.preventDefault();
            event.stopImmediatePropagation();
            if (busy) return;
            const regionId = `chess-related-${relationship}`;
            const action = link.dataset.chessAction;
            const region = apex.region(regionId);
            const refreshed = region.element;
            const eventName = 'apexafterrefresh.chessRelationshipReopen';
            refreshed.off(eventName).one(eventName, () => {
                const updated = root.getElementById(regionId);
                const newVersion = updated?.querySelector('[data-chess-render-version]')?.dataset.chessRenderVersion;
                const control = Array.from(updated?.querySelectorAll('[data-chess-action]') || [])
                    .find(candidate => candidate.dataset.chessAction === action);
                if (newVersion === String(item('ROW_VERSION').getValue()) && control) control.click();
                else apex.message.alert('The relationship list changed. Choose the action again.');
            });
            const refreshing = region.refresh();
            refreshing?.then?.(undefined, () => {
                refreshed.off(eventName);
                apex.message.alert('Unable to refresh this relationship. Try again.');
            });
            return;
        }
        pending.set(relationship, link.dataset.token);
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
        refreshAfterChange(relationship, version, key === "P121_RD_REL" && (relationship.startsWith("video_") || relationship.endsWith("_video")));
    });
    $(root).on('apexbeforepagesubmit.chessRelationships', () => {
        if (busy) { apex.message.alert('Wait for the relationship change to finish before saving.'); return false; }
        return undefined;
    });
}

/**
 * Bind an optional association clock to the server's current playback capability.
 * Selection changes start a new pair. URL and platform changes keep the form draft.
 */
export function installPlaybackStart({page}, root = document) {
    const apex = window.apex;
    const $ = apex.jQuery;
    const prefix = `P${page}_`;
    const clockName = prefix + 'START_AT';
    const field = root.getElementById(clockName);
    const container = root.getElementById(clockName + '_CONTAINER');
    if (!field || !container) return;

    const item = name => apex.item(prefix + name);
    if (page !== 121 && item('VIDEO_ID').getValue()) {
        installExistingVideoStart({page, root, field, container, item, $});
        return;
    }

    const clock = item('START_AT');
    const target = root.getElementById(prefix + 'TARGET');
    const proposed = page !== 121;
    const contextItems = ['REL', 'ID', 'EXPECTED', 'NONCE', 'TOKEN'];
    const context = page === 41 ? {} : Object.fromEntries(contextItems.map((name, index) => [`x${String(index + 3).padStart(2, '0')}`, item('RD_' + name).getValue()]));
    const status = root.createElement('p');
    status.hidden = true;
    status.setAttribute('role', 'status');
    const clear = root.createElement('button');
    clear.type = 'button';
    clear.className = 't-Button t-Button--small';
    clear.textContent = 'Clear start time';
    clear.hidden = true;
    const keep = root.createElement('button');
    keep.type = 'button';
    keep.className = 't-Button t-Button--small';
    keep.textContent = 'Keep start time';
    keep.hidden = true;
    container.after(status, clear, keep);

    let generation = 0;
    const initial = page === 121 ? item('RD_INITIAL_SUPPORTED').getValue() : null;
    let supported = initial === 'Y';
    let confirming = initial === 'N' && Boolean(String(clock.getValue() || '').trim());
    let pending = initial !== 'Y' && initial !== 'N';
    const targetItem = target ? item('TARGET') : null;
    let targetValue = targetItem?.getValue();
    let targetDisplay = targetItem?.displayValueFor(targetValue);
    let selection = 0;
    let lastChecked;
    const draft = () => String(clock.getValue() || '').trim();
    const state = () => proposed
        ? [item('PLATFORM').getValue(), item('VIDEO_URL').getValue()]
        : [targetValue];
    const show = () => {
        container.toggleAttribute('data-start-visible', supported && !pending);
        clear.hidden = !draft() || (!pending && supported && !confirming);
        keep.hidden = !draft() || pending || !supported || !confirming;
        status.hidden = clear.hidden;
        status.textContent = pending ? 'Checking whether this video supports a start time.'
            : supported ? 'Confirm the saved draft for this video URL, or clear it.'
                : 'This video URL cannot use the draft start time. Clear it to continue.';
    };
    const refresh = () => {
        const values = state();
        const identity = JSON.stringify(values);
        if (identity === lastChecked) return;
        if (proposed && lastChecked !== undefined && draft()) confirming = true;
        lastChecked = identity;
        const request = ++generation;
        pending = true;
        show();
        apex.server.process('VIDEO_START_CAPABILITY', {x01: values[0], x02: values[1], ...context}, {
            dataType: 'json',
            success(data) {
                if (request !== generation || JSON.stringify(state()) !== identity) return;
                supported = data.supported === true;
                if (!supported && draft()) confirming = true;
                pending = false;
                show();
            },
            error() {
                if (request !== generation) return;
                supported = false;
                if (draft()) confirming = true;
                pending = false;
                lastChecked = undefined;
                show();
            }
        });
    };
    clear.addEventListener('click', () => {
        clock.setValue('', null, true);
        confirming = false;
        show();
    });
    keep.addEventListener('click', () => {
        confirming = false;
        show();
        field.focus();
    });
    if (target) {
        $(target).on('change.chessPlaybackStart', () => {
            const selected = targetItem.getValue();
            if (selected === targetValue) return;
            const chosen = ++selection;
            const label = targetItem.displayValueFor(selected);
            if (!draft()) {
                targetValue = selected;
                targetDisplay = label;
                refresh();
                return;
            }
            targetItem.setValue(targetValue, targetDisplay, true);
            apex.message.confirm('Choose another record and clear the draft start time?', ok => {
                if (!ok || chosen !== selection) return;
                clock.setValue('', null, true);
                confirming = false;
                targetValue = selected;
                targetDisplay = label;
                targetItem.setValue(targetValue, targetDisplay, true);
                refresh();
            });
        });
    }
    if (proposed) {
        $(`#${prefix}PLATFORM,#${prefix}VIDEO_URL`).on('input.chessPlaybackStart change.chessPlaybackStart', refresh);
    }
    $(root).on('apexbeforepagesubmit.chessPlaybackStart', () => {
        if (!draft() || (!pending && supported && !confirming)) return undefined;
        apex.message.alert('Confirm or clear the draft start time before saving.');
        return false;
    });
    if (pending) refresh();
    else {
        lastChecked = JSON.stringify(state());
        show();
    }
}

function installExistingVideoStart({page, root, field, container, item, $}) {
    const apex = window.apex;
    const selector = root.getElementById(`P${page}_START_ASSOCIATION`);
    const clock = item('START_AT');
    const context = item('START_CONTEXT');
    const dirty = item('START_DIRTY');
    const rdNames = ['REL', 'ID', 'EXPECTED', 'NONCE', 'TOKEN'];
    const drawer = page === 241 ? Object.fromEntries(rdNames.map((name, i) =>
        [`x${String(i + 6).padStart(2, '0')}`, item('RD_' + name).getValue()])) : {};
    const status = root.createElement('p');
    status.hidden = true;
    status.setAttribute('role', 'status');
    const clear = root.createElement('button');
    clear.type = 'button';
    clear.className = 't-Button t-Button--small';
    clear.textContent = 'Clear start time';
    clear.hidden = true;
    const keep = root.createElement('button');
    keep.type = 'button';
    keep.className = 't-Button t-Button--small';
    keep.textContent = 'Keep start time';
    keep.hidden = true;
    container.after(status, clear, keep);

    let pair = null;
    let selected = selector ? item('START_ASSOCIATION').getValue() : '';
    let selection = 0;
    let choiceRevision = 0;
    let capability = 0;
    let supported = false;
    let checking = false;
    let loading = false;
    let failure = '';
    let reconfirm = false;
    let lastURL;
    const edited = () => dirty.getValue() === 'Y';
    const blank = () => !String(clock.getValue() || '').trim();
    const proposed = () => [item('PLATFORM').getValue(), item('VIDEO_URL').getValue()];
    const show = () => {
        container.toggleAttribute('data-start-visible', Boolean(pair && supported && !checking));
        const canClear = pair && ((pair.hasOffset && !edited()) || (edited() && !blank()));
        clear.hidden = !canClear || checking || (supported && !reconfirm);
        keep.hidden = !pair || !supported || checking || !reconfirm;
        status.hidden = !failure && clear.hidden && keep.hidden;
        status.textContent = failure || (supported
            ? 'Confirm the start time for this URL or clear it.'
            : 'This URL does not support a start time. You can clear the selected association’s start before saving.');
    };
    const check = () => {
        if (!pair) return;
        const urls = proposed();
        const identity = JSON.stringify(urls);
        if (identity === lastURL) return;
        if (lastURL !== undefined && edited() && !blank()) reconfirm = true;
        lastURL = identity;
        const request = ++capability;
        checking = true;
        failure = '';
        show();
        const capabilityContext = page === 241 ? Object.fromEntries(rdNames.map((name, i) =>
            [`x${String(i + 3).padStart(2, '0')}`, item('RD_' + name).getValue()])) : {};
        apex.server.process('VIDEO_START_CAPABILITY', {x01:urls[0],x02:urls[1],...capabilityContext}, {
            dataType:'json',
            success(data) {
                if (request !== capability || JSON.stringify(proposed()) !== identity) return;
                supported = data.supported === true;
                checking = false;
                if (!supported && edited() && !blank()) reconfirm = true;
                show();
            },
            error() {
                if (request !== capability) return;
                supported = false;
                checking = false;
                lastURL = undefined;
                failure = 'Unable to check start-time availability. Try again before saving.';
                show();
            }
        });
    };
    const read = ({preserveDraft = false} = {}) => {
        const request = ++selection;
        ++capability;
        pair = null;
        supported = false;
        reconfirm = false;
        lastURL = undefined;
        loading = page === 241 || Boolean(selected);
        checking = false;
        failure = '';
        context.setValue('', null, true);
        if (!preserveDraft) {
            dirty.setValue('N', null, true);
            clock.setValue('', null, true);
        }
        show();
        if (!loading) return;
        apex.server.process('READ_VIDEO_ASSOCIATION_START', {
            x01:selected, x02:item('VIDEO_ID').getValue(), x03:item('ROW_VERSION').getValue(),
            x04:item('VIEW_NONCE').getValue(), x05:item('VIEW_CONTEXT').getValue(), ...drawer
        }, {
            dataType:'json',
            success(data) {
                if (request !== selection) return;
                loading = false;
                if (!data?.token) {
                    failure = 'Unable to open this association. Reopen Edit and try again.';
                    show();
                    return;
                }
                pair = data;
                context.setValue(JSON.stringify(data), null, true);
                if (!preserveDraft) clock.setValue(data.clock, null, true);
                check();
            },
            error() {
                if (request !== selection) return;
                loading = false;
                failure = 'The video or association may have changed. Reopen Edit and try again.';
                show();
            }
        });
    };
    field.addEventListener('input', () => {
        if (pair) dirty.setValue('Y', null, true);
    });
    clear.addEventListener('click', () => {
        clock.setValue('', null, true);
        dirty.setValue('Y', null, true);
        reconfirm = false;
        show();
    });
    keep.addEventListener('click', () => {
        reconfirm = false;
        show();
        field.focus();
    });
    if (selector) {
        $(selector).on('change.chessPlaybackStart', () => {
            const picked = item('START_ASSOCIATION').getValue();
            if (picked === selected) return;
            const revision = ++choiceRevision;
            const choose = () => {
                if (revision !== choiceRevision) return;
                selected = picked;
                item('START_ASSOCIATION').setValue(selected, null, true);
                read();
            };
            if (!edited()) {
                choose();
                return;
            }
            item('START_ASSOCIATION').setValue(selected, null, true);
            apex.message.confirm('Choose another association and discard the start-time draft?', ok => {
                if (ok) choose();
            });
        });
    }
    $(`#P${page}_PLATFORM,#P${page}_VIDEO_URL`).on('input.chessPlaybackStart change.chessPlaybackStart', check);
    $(root).on('apexbeforepagesubmit.chessPlaybackStart', (_event, request) => {
        if (request && request !== 'SAVE') return undefined;
        if (!loading && (pair || (page !== 241 && !selected)) &&
            (!edited() || (!checking && (blank() || (supported && !reconfirm))))) return undefined;
        apex.message.alert('Confirm or clear the draft start time, or reopen Edit if the association could not be loaded.');
        return false;
    });
    read({preserveDraft: edited()});
}
