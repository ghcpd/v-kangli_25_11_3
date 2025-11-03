(() => {
    const editor = document.getElementById('editor');
    if (!editor) {
        return;
    }

    const versionEl = document.getElementById('document-version');
    const lastUpdatedEl = document.getElementById('last-updated');
    const presenceCountEl = document.getElementById('presence-count');
    const conflictBanner = document.getElementById('conflict-banner');
    const historyContainer = document.getElementById('version-history');
    const refreshHistoryBtn = document.getElementById('refresh-history');

    const state = {
        localVersion: window.__COLLABDOCS__?.initialVersion ?? 0,
        debounceTimer: null,
        suppressChange: false,
        lastKnownContent: editor.value,
        currentUser: window.__COLLABDOCS__?.currentUser ?? 'unknown'
    };

    const historyEndpoint = window.__COLLABDOCS__?.historyEndpoint ?? '/history';
    const socket = io();

    const relativeTimeFormatter = new Intl.RelativeTimeFormat('en', { numeric: 'auto' });

    const formatRelativeTime = (isoString) => {
        if (!isoString) {
            return 'just now';
        }
        const target = new Date(isoString);
        const now = new Date();
        const diffSeconds = Math.floor((target.getTime() - now.getTime()) / 1000);
        const thresholds = [
            { limit: 60, divisor: 1, unit: 'second' },
            { limit: 3600, divisor: 60, unit: 'minute' },
            { limit: 86400, divisor: 3600, unit: 'hour' },
            { limit: 604800, divisor: 86400, unit: 'day' }
        ];
        for (const threshold of thresholds) {
            if (Math.abs(diffSeconds) < threshold.limit) {
                return relativeTimeFormatter.format(Math.round(diffSeconds / threshold.divisor), threshold.unit);
            }
        }
        return target.toLocaleString();
    };

    const renderHistory = (items) => {
        if (!Array.isArray(items)) {
            return;
        }
        historyContainer.innerHTML = '';
        if (!items.length) {
            const p = document.createElement('p');
            p.textContent = 'No updates recorded yet.';
            historyContainer.appendChild(p);
            return;
        }
        items.forEach((item) => {
            const article = document.createElement('article');
            const header = document.createElement('header');
            const strong = document.createElement('strong');
            strong.textContent = item.editor;
            const small = document.createElement('small');
            small.textContent = new Date(item.timestamp).toLocaleString();
            header.appendChild(strong);
            header.appendChild(small);
            article.appendChild(header);

            const summary = document.createElement('p');
            summary.textContent = item.summary;
            article.appendChild(summary);

            const details = document.createElement('details');
            const summaryToggle = document.createElement('summary');
            summaryToggle.textContent = 'Show diff';
            const pre = document.createElement('pre');
            pre.className = 'diff';
            pre.textContent = item.diff;
            details.appendChild(summaryToggle);
            details.appendChild(pre);
            article.appendChild(details);

            historyContainer.appendChild(article);
        });
    };

    const fetchHistory = () => {
        fetch(historyEndpoint, { headers: { 'Accept': 'application/json' } })
            .then((response) => response.json())
            .then(renderHistory)
            .catch((err) => console.error('Failed to load history', err));
    };

    const queueUpdate = () => {
        if (state.suppressChange) {
            return;
        }
        if (state.debounceTimer) {
            clearTimeout(state.debounceTimer);
        }
        state.debounceTimer = setTimeout(() => {
            state.debounceTimer = null;
            socket.emit('edit_document', {
                content: editor.value,
                cursorStart: editor.selectionStart,
                cursorEnd: editor.selectionEnd,
                clientVersion: state.localVersion + 1
            });
        }, 400);
    };

    editor.addEventListener('input', () => {
        state.lastKnownContent = editor.value;
        queueUpdate();
    });

    socket.on('connect', () => {
        socket.emit('join_document', {});
    });

    socket.on('document_state', (payload) => {
        if (!payload) {
            return;
        }
        state.localVersion = payload.version ?? state.localVersion;
        const remoteContent = payload.content ?? '';
        const isRemoteChange = remoteContent !== state.lastKnownContent;
        if (isRemoteChange) {
            const start = editor.selectionStart;
            const end = editor.selectionEnd;
            state.suppressChange = true;
            editor.value = remoteContent;
            state.lastKnownContent = remoteContent;
            // try to restore selection for smoother UX
            try {
                editor.setSelectionRange(start, end);
            } catch (err) {
                console.debug('Selection restore skipped', err);
            }
            const release = () => {
                state.suppressChange = false;
            };
            requestAnimationFrame(release);
        }
        if (versionEl && typeof payload.version !== 'undefined') {
            versionEl.textContent = payload.version;
        }
        if (lastUpdatedEl && payload.updated_at) {
            lastUpdatedEl.textContent = formatRelativeTime(payload.updated_at);
        }
    });

    socket.on('presence', (payload) => {
        if (presenceCountEl && payload && typeof payload.count === 'number') {
            presenceCountEl.textContent = `Currently online: ${payload.count}`;
        }
    });

    socket.on('version_history', renderHistory);

    socket.on('conflict', (payload) => {
        if (!payload) {
            return;
        }
        const users = payload.users?.join(', ') ?? 'multiple users';
        const range = Array.isArray(payload.range) ? payload.range.join('–') : 'unknown';
        const message = `⚠️ Conflict detected between ${users} near characters ${range}. Most recent update is shown.`;
        conflictBanner.textContent = message;
        conflictBanner.classList.add('active');
        editor.classList.add('conflict');
        console.warn('[CollabDocs] Conflict', payload);
        setTimeout(() => {
            conflictBanner.classList.remove('active');
            editor.classList.remove('conflict');
        }, 2500);
    });

    socket.on('auth_error', (payload) => {
        if (!payload) {
            return;
        }
        console.error('Authentication error from server', payload);
        conflictBanner.textContent = 'Authentication required. Please refresh the page.';
        conflictBanner.classList.add('active');
        editor.setAttribute('disabled', 'disabled');
    });

    refreshHistoryBtn?.addEventListener('click', (event) => {
        event.preventDefault();
        fetchHistory();
    });

    fetchHistory();
})();
