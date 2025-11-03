(() => {
    const config = window.COLLABDOCS || {};
    const editor = document.getElementById('editor');
    const onlineCountEl = document.getElementById('online-count');
    const historyList = document.getElementById('history-list');
    const conflictFeed = document.getElementById('conflict-feed');
    const versionLabel = document.getElementById('version-label');

    if (!editor) {
        return;
    }

    const socket = io({ transports: ['websocket', 'polling'] });
    const debounceMs = config.debounceMs ?? 400;
    let debounceTimer = null;
    let lastSentContent = editor.value;
    let lastServerContent = editor.value;

    function scheduleSync() {
        if (debounceTimer) {
            clearTimeout(debounceTimer);
        }
        debounceTimer = setTimeout(pushUpdate, debounceMs);
    }

    function pushUpdate() {
        debounceTimer = null;
        const currentValue = editor.value;
        if (currentValue === lastSentContent) {
            return;
        }
        lastSentContent = currentValue;
        socket.emit('client_update', {
            content: currentValue,
            cursorStart: editor.selectionStart ?? 0,
            cursorEnd: editor.selectionEnd ?? editor.selectionStart ?? 0,
            clientTs: Date.now(),
        });
    }

    editor.addEventListener('input', scheduleSync);

    socket.on('connect', () => {
        socket.emit('request_state');
    });

    socket.on('document_update', payload => {
        if (!payload) {
            return;
        }
        const { content, version, editor: editorName } = payload;
        if (typeof version === 'number' && versionLabel) {
            versionLabel.textContent = String(version);
        }
        if (typeof content === 'string' && content !== editor.value) {
            const { selectionStart, selectionEnd } = editor;
            editor.value = content;
            if (document.activeElement === editor && typeof selectionStart === 'number') {
                const offset = content.length - lastServerContent.length;
                const nextPos = Math.max(0, Math.min(content.length, selectionStart + offset));
                editor.selectionStart = editor.selectionEnd = nextPos;
            }
        }
        lastServerContent = content;
        lastSentContent = content;
        if (editorName && conflictFeed) {
            conflictFeed.textContent = `Latest edit by ${editorName}.`;
        }
    });

    socket.on('version_history', records => {
        if (!Array.isArray(records) || !historyList) {
            return;
        }
        historyList.innerHTML = '';
        if (!records.length) {
            historyList.innerHTML = '<em>No edits yet. Start typing to create history.</em>';
            return;
        }
        records.forEach(entry => {
            const item = document.createElement('div');
            item.className = 'history-entry';

            const header = document.createElement('div');
            const versionBadge = document.createElement('strong');
            versionBadge.textContent = `v${entry.version ?? '?'}`;
            header.appendChild(versionBadge);

            const separator = document.createTextNode(' · ');
            header.appendChild(separator);

            const author = document.createElement('span');
            author.textContent = entry.editor ?? 'Unknown';
            header.appendChild(author);

            item.appendChild(header);

            const timeEl = document.createElement('time');
            timeEl.textContent = entry.timestamp ?? '';
            item.appendChild(timeEl);

            const summary = document.createElement('div');
            summary.textContent = entry.summary ?? '';
            item.appendChild(summary);

            historyList.appendChild(item);
        });
    });

    socket.on('online_users', payload => {
        if (!onlineCountEl || !payload) {
            return;
        }
        const count = payload.count ?? 0;
        onlineCountEl.textContent = `Currently online: ${count}`;
    });

    socket.on('conflict_detected', payload => {
        if (!payload) {
            return;
        }
        const { section, users } = payload;
        const userList = Array.isArray(users) ? users.join(', ') : 'multiple users';
        if (conflictFeed) {
            conflictFeed.textContent = `Conflict detected between ${userList} around characters ${section?.[0] ?? '?'}-${section?.[1] ?? '?'}.`;
        }
        editor.classList.add('conflict');
        setTimeout(() => editor.classList.remove('conflict'), 1200);
        console.warn('Conflict detected', payload);
    });

    window.addEventListener('beforeunload', () => {
        if (debounceTimer) {
            clearTimeout(debounceTimer);
            pushUpdate();
        }
    });
})();
