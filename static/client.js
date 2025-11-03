/* global io */
(function () {
  const editor = document.getElementById('editor');
  const presenceEl = document.getElementById('presence-count');
  const historyList = document.getElementById('history-list');
  const conflictLog = document.getElementById('conflict-log');
  const lastSyncedEl = document.getElementById('last-synced');

  if (!editor) {
    return;
  }

  const socket = io({ transports: ['websocket', 'polling'] });
  let suppressNextInput = false;
  let pendingHighlightTimeout = null;

  const sanitize = (text) => {
    return String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  };

  const renderHistory = (entries) => {
    if (!Array.isArray(entries) || entries.length === 0) {
      historyList.innerHTML = '<em class="subtle">No history yet. Make an edit to see entries.</em>';
      return;
    }

    const fragments = entries.map((entry) => {
      const summary = sanitize(entry.summary || '');
      const timestamp = sanitize(entry.timestamp || '');
      const username = sanitize(entry.username || 'Unknown');
      return `
        <div class="history-item">
          <strong>${username}</strong>
          <div class="subtle">${timestamp}</div>
          <pre>${summary}</pre>
        </div>
      `;
    });
    historyList.innerHTML = fragments.join('');
  };

  const debounce = (fn, delay) => {
    let timer = null;
    return (...args) => {
      if (timer) {
        clearTimeout(timer);
      }
      timer = setTimeout(() => fn(...args), delay);
    };
  };

  const updateLastSynced = (text) => {
    if (!lastSyncedEl) return;
    lastSyncedEl.textContent = text;
  };

  const formatTimestamp = (ts) => {
    if (!Number.isFinite(ts) || ts <= 0) {
      return new Date().toLocaleTimeString();
    }
    return new Date(ts * 1000).toLocaleTimeString();
  };

  const sendUpdate = () => {
    const payload = {
      content: editor.value,
      timestamp: Date.now() / 1000,
      selection: {
        start: editor.selectionStart || 0,
        end: editor.selectionEnd || 0,
      },
    };
    socket.emit('document_update', payload);
    updateLastSynced('sending…');
  };

  const debouncedSend = debounce(sendUpdate, 400);

  editor.addEventListener('input', () => {
    if (suppressNextInput) {
      suppressNextInput = false;
      return;
    }
    debouncedSend();
  });

  socket.on('document_state', (payload) => {
    suppressNextInput = true;
    editor.value = payload.content || '';
    updateLastSynced(formatTimestamp(Number(payload.timestamp)));
  });

  socket.on('document_update', (payload) => {
    if (typeof payload !== 'object') {
      return;
    }
    suppressNextInput = true;
    const scrollPos = editor.scrollTop;
    editor.value = payload.content || '';
    editor.scrollTop = scrollPos;
    updateLastSynced(formatTimestamp(Number(payload.timestamp)));
  });

  socket.on('presence', (payload) => {
    if (!presenceEl) return;
    if (!payload || typeof payload.count !== 'number') return;
    presenceEl.textContent = `Currently online: ${payload.count}`;
  });

  socket.on('version_history', (payload) => {
    if (!payload) return;
    renderHistory(payload.versions || []);
  });

  socket.on('conflict', (payload) => {
    if (!payload || !Array.isArray(payload.conflicts) || payload.conflicts.length === 0) {
      return;
    }
    const fragments = payload.conflicts.map((conflict) => {
      const users = sanitize((conflict.users || []).join(' vs '));
      const start = sanitize(conflict.start ?? '?');
      const end = sanitize(conflict.end ?? '?');
      const ts = sanitize(conflict.timestamp || new Date().toISOString());
      return `<div><strong>Conflict:</strong> ${users} at [${start}, ${end}) <span class="subtle">${ts}</span></div>`;
    });

    if (conflictLog.dataset.empty !== 'false') {
      conflictLog.innerHTML = '';
    }
    conflictLog.dataset.empty = 'false';
    conflictLog.insertAdjacentHTML('afterbegin', fragments.join(''));

    highlightConflict();
  });

  const highlightConflict = () => {
    if (pendingHighlightTimeout) {
      clearTimeout(pendingHighlightTimeout);
    }
    const original = editor.style.backgroundColor;
    editor.style.backgroundColor = '#fff4d0';
    pendingHighlightTimeout = setTimeout(() => {
      editor.style.backgroundColor = original || '#fff';
      pendingHighlightTimeout = null;
    }, 1200);
  };

  if (window.__INITIAL_HISTORY__) {
    renderHistory(window.__INITIAL_HISTORY__);
  }
})();
