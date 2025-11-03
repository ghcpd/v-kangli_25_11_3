(function(){
  if(!document.getElementById('doc')) return; // not logged in
  const socket = io();
  const textarea = document.getElementById('doc');
  const presenceEl = document.getElementById('presence');
  const historyList = document.getElementById('historyList');
  const conflictsEl = document.getElementById('conflicts');

  let lastSentContent = textarea.value;
  let debounceTimer = null;

  function fetchHistory(){
    fetch('/history').then(r=>r.json()).then(list => {
      historyList.innerHTML = list.map(v => `<div class="history-entry"><span class='user'>${v.user}</span> @ ${v.timestamp}<br/><code>${escapeHtml(v.summary)}</code></div>`).join('');
    }).catch(()=>{});
  }

  function escapeHtml(str){
    return str.replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
  }

  function sendEdit(){
    const content = textarea.value;
    if(content === lastSentContent) return;
    const cursorStart = textarea.selectionStart;
    const cursorEnd = textarea.selectionEnd;
    socket.emit('edit', {content, cursor_start: cursorStart, cursor_end: cursorEnd});
    lastSentContent = content;
  }

  textarea.addEventListener('input', () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(sendEdit, 400); // 400ms debounce
  });

  socket.on('document_state', data => {
    textarea.value = data.content;
    lastSentContent = data.content;
    fetchHistory();
  });

  socket.on('document_update', data => {
    // Last Write Wins: always replace
    textarea.value = data.content;
    lastSentContent = data.content;
    if(data.conflicts && data.conflicts.length){
      conflictsEl.textContent = 'Conflict(s) detected with user segment(s): ' + data.conflicts.map(c => `${c.user_id}[${c.segment[0]}-${c.segment[1]}]`).join(', ');
      conflictsEl.style.display = 'block';
    } else {
      conflictsEl.textContent = '';
    }
    fetchHistory();
  });

  socket.on('presence_update', data => {
    presenceEl.textContent = 'Currently online: ' + data.online;
  });

  // Periodic refresh of presence & history fallback
  setInterval(fetchHistory, 5000);

})();