// Initialize Socket.IO connection
const socket = io();

// DOM elements
const editor = document.getElementById('editor');
const userCount = document.getElementById('userCount');
const lastEdit = document.getElementById('lastEdit');
const versionsList = document.getElementById('versionsList');
const conflictIndicator = document.getElementById('conflictIndicator');
const conflictMessage = document.getElementById('conflictMessage');
const statusMessage = document.getElementById('statusMessage');

// State management
let isUpdating = false;
let debounceTimeout = null;
let lastCursorPosition = 0;
let conflictTimeout = null;

// Debounce configuration
const DEBOUNCE_DELAY = 400; // 400ms as specified

// Load initial document
async function loadDocument() {
    try {
        const response = await fetch('/api/document/default');
        const data = await response.json();
        
        isUpdating = true;
        editor.value = data.content || '';
        isUpdating = false;
        
        updateLastEdit(data.last_modified, data.last_editor);
        
        // Load version history
        loadVersionHistory();
    } catch (error) {
        console.error('Error loading document:', error);
        statusMessage.textContent = 'Error loading document';
    }
}

// Load version history
async function loadVersionHistory() {
    try {
        const response = await fetch('/api/document/default/versions');
        const versions = await response.json();
        
        if (versions.length === 0) {
            versionsList.innerHTML = '<div class="empty-state">No versions yet</div>';
            return;
        }
        
        versionsList.innerHTML = versions.reverse().map(version => {
            const date = new Date(version.timestamp);
            const timeStr = formatTimeAgo(date);
            
            return `
                <div class="version-item">
                    <div class="version-editor">👤 ${version.editor_name}</div>
                    <div class="version-time">🕒 ${timeStr}</div>
                    <div class="version-diff">${version.diff_summary}</div>
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Error loading version history:', error);
    }
}

// Format time ago
function formatTimeAgo(date) {
    const seconds = Math.floor((new Date() - date) / 1000);
    
    if (seconds < 60) return 'just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)} minutes ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)} hours ago`;
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

// Update last edit info
function updateLastEdit(timestamp, editor) {
    if (!timestamp) {
        lastEdit.textContent = 'Last edited: Never';
        return;
    }
    
    const date = new Date(timestamp);
    const timeStr = formatTimeAgo(date);
    lastEdit.textContent = `Last edited: ${timeStr}${editor ? ' by ' + editor : ''}`;
}

// Debounced document change handler
function handleEditorInput() {
    if (isUpdating) return;
    
    // Clear existing timeout
    if (debounceTimeout) {
        clearTimeout(debounceTimeout);
    }
    
    // Set new timeout
    debounceTimeout = setTimeout(() => {
        const content = editor.value;
        const cursorPosition = editor.selectionStart;
        
        // Emit document change
        socket.emit('document_change', {
            doc_id: 'default',
            content: content,
            cursor_position: cursorPosition
        });
        
        statusMessage.textContent = 'Changes saved';
        
        // Reload version history after a short delay
        setTimeout(loadVersionHistory, 500);
    }, DEBOUNCE_DELAY);
    
    statusMessage.textContent = 'Typing...';
}

// Track cursor movement
function handleCursorMove() {
    const cursorPosition = editor.selectionStart;
    
    // Only emit if cursor moved significantly
    if (Math.abs(cursorPosition - lastCursorPosition) > 10) {
        socket.emit('cursor_move', {
            cursor_position: cursorPosition
        });
        lastCursorPosition = cursorPosition;
    }
}

// Show conflict indicator
function showConflict(conflicts) {
    if (conflicts && conflicts.length > 0) {
        const conflict = conflicts[0];
        conflictMessage.textContent = `⚠️ Concurrent edit detected with ${conflict.user} in the same region`;
        conflictIndicator.classList.add('active');
        editor.classList.add('conflict');
        
        // Log conflict to console
        console.log('CONFLICT DETECTED:', {
            conflictingUser: conflict.user,
            region: conflict.region,
            timestamp: conflict.timestamp
        });
        
        // Clear conflict indicator after 5 seconds
        if (conflictTimeout) {
            clearTimeout(conflictTimeout);
        }
        
        conflictTimeout = setTimeout(() => {
            conflictIndicator.classList.remove('active');
            editor.classList.remove('conflict');
        }, 5000);
    }
}

// Socket.IO event handlers
socket.on('connect', () => {
    console.log('Connected to server');
    statusMessage.textContent = 'Connected';
    loadDocument();
});

socket.on('disconnect', () => {
    console.log('Disconnected from server');
    statusMessage.textContent = 'Disconnected - Reconnecting...';
});

socket.on('user_count', (data) => {
    userCount.textContent = `Currently online: ${data.count}`;
});

socket.on('document_update', (data) => {
    // Only update if the change came from another user
    if (isUpdating) return;
    
    // Store cursor position
    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    
    // Update content
    isUpdating = true;
    editor.value = data.content || '';
    isUpdating = false;
    
    // Restore cursor position (approximately)
    editor.setSelectionRange(start, end);
    
    // Update last edit info
    updateLastEdit(data.last_modified, data.last_editor);
    
    // Show notification
    if (data.last_editor) {
        statusMessage.textContent = `Updated by ${data.last_editor}`;
    }
    
    // Handle conflicts
    if (data.conflicts && data.conflicts.length > 0) {
        showConflict(data.conflicts);
    }
    
    // Reload version history
    setTimeout(loadVersionHistory, 500);
});

socket.on('conflict_detected', (data) => {
    showConflict(data.conflicts);
    
    // Log detailed conflict info
    console.log('CONFLICT VISUALIZATION:', {
        yourRegion: data.region,
        conflicts: data.conflicts,
        message: 'Multiple users are editing nearby sections simultaneously'
    });
});

// Editor event listeners
editor.addEventListener('input', handleEditorInput);
editor.addEventListener('click', handleCursorMove);
editor.addEventListener('keyup', handleCursorMove);

// Periodic version history refresh (every 10 seconds)
setInterval(() => {
    if (socket.connected) {
        loadVersionHistory();
    }
}, 10000);

// Update "time ago" displays every minute
setInterval(() => {
    const lastEditText = lastEdit.textContent;
    if (lastEditText.includes('by')) {
        const parts = lastEditText.split('by');
        const editor = parts[1].trim();
        const timestamp = lastEditText.match(/(\d+)\s+(minutes?|hours?|seconds?)/);
        if (timestamp) {
            // Refresh the display
            loadDocument();
        }
    }
}, 60000);

console.log('CollabDocs client initialized');
console.log('Debounce delay:', DEBOUNCE_DELAY + 'ms');
