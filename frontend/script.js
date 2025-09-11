// API Configuration
const API_BASE_URL = 'http://localhost:5000/api';

// DOM Elements
const noteForm = document.getElementById('note-form');
const notesGrid = document.getElementById('notes-grid');
const editModal = document.getElementById('edit-modal');
const editForm = document.getElementById('edit-form');
const closeModalBtn = document.getElementById('close-modal');
const cancelEditBtn = document.getElementById('cancel-edit');

// Initialize app when DOM loads
document.addEventListener('DOMContentLoaded', function() {
    loadNotes();
    loadStats();
    setupEventListeners();
});

// Setup event listeners
function setupEventListeners() {
    noteForm.addEventListener('submit', handleCreateNote);
    editForm.addEventListener('submit', handleEditNote);
    closeModalBtn.addEventListener('click', closeModal);
    cancelEditBtn.addEventListener('click', closeModal);
    
    // Close modal when clicking outside
    window.addEventListener('click', function(event) {
        if (event.target === editModal) {
            closeModal();
        }
    });
}

// API Helper Functions
async function apiCall(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
            },
            ...options
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'API request failed');
        }
        
        return data;
    } catch (error) {
        console.error('API call failed:', error);
        showMessage(error.message, 'error');
        throw error;
    }
}

// Load all notes
async function loadNotes() {
    try {
        showLoading();
        const notes = await apiCall('/notes');
        displayNotes(notes);
    } catch (error) {
        notesGrid.innerHTML = '<p class="error">Failed to load notes. Please try again.</p>';
    }
}

// Load statistics
async function loadStats() {
    try {
        const stats = await apiCall('/stats');
        document.getElementById('total-notes').textContent = `${stats.total_notes} notes`;
        document.getElementById('total-views').textContent = `${stats.total_views} views`;
    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

// Display notes in grid
function displayNotes(notes) {
    if (!notes || notes.length === 0) {
        notesGrid.innerHTML = '<p class="loading">No notes yet. Create your first note above!</p>';
        return;
    }
    
    notesGrid.innerHTML = notes.map(note => `
        <div class="note-card" data-note-id="${note.id}">
            <div class="note-title">${escapeHtml(note.title)}</div>
            <div class="note-content">${escapeHtml(note.content)}</div>
            <div class="note-meta">
                <span>Created: ${formatDate(note.created_at)}</span>
                ${note.updated_at !== note.created_at ? 
                    `<span>Updated: ${formatDate(note.updated_at)}</span>` : 
                    '<span></span>'
                }
            </div>
            <div class="note-actions">
                <button class="btn-edit" onclick="openEditModal(${note.id})">Edit</button>
                <button class="btn-delete" onclick="deleteNote(${note.id})">Delete</button>
            </div>
        </div>
    `).join('');
}

// Handle create note form submission
async function handleCreateNote(e) {
    e.preventDefault();
    
    const title = document.getElementById('note-title').value.trim();
    const content = document.getElementById('note-content').value.trim();
    
    if (!title || !content) {
        showMessage('Please fill in both title and content', 'error');
        return;
    }
    
    try {
        await apiCall('/notes', {
            method: 'POST',
            body: JSON.stringify({ title, content })
        });
        
        // Clear form
        noteForm.reset();
        
        // Reload notes and stats
        await loadNotes();
        await loadStats();
        
        showMessage('Note created successfully!', 'success');
    } catch (error) {
        // Error already handled in apiCall
    }
}

// Open edit modal
async function openEditModal(noteId) {
    try {
        const note = await apiCall(`/notes/${noteId}`);
        
        document.getElementById('edit-note-id').value = noteId;
        document.getElementById('edit-title').value = note.title;
        document.getElementById('edit-content').value = note.content;
        
        editModal.style.display = 'block';
    } catch (error) {
        // Error already handled in apiCall
    }
}

// Handle edit note form submission
async function handleEditNote(e) {
    e.preventDefault();
    
    const noteId = document.getElementById('edit-note-id').value;
    const title = document.getElementById('edit-title').value.trim();
    const content = document.getElementById('edit-content').value.trim();
    
    if (!title || !content) {
        showMessage('Please fill in both title and content', 'error');
        return;
    }
    
    try {
        await apiCall(`/notes/${noteId}`, {
            method: 'PUT',
            body: JSON.stringify({ title, content })
        });
        
        closeModal();
        await loadNotes();
        await loadStats();
        
        showMessage('Note updated successfully!', 'success');
    } catch (error) {
        // Error already handled in apiCall
    }
}

// Delete note
async function deleteNote(noteId) {
    if (!confirm('Are you sure you want to delete this note?')) {
        return;
    }
    
    try {
        await apiCall(`/notes/${noteId}`, {
            method: 'DELETE'
        });
        
        await loadNotes();
        await loadStats();
        
        showMessage('Note deleted successfully!', 'success');
    } catch (error) {
        // Error already handled in apiCall
    }
}

// Close modal
function closeModal() {
    editModal.style.display = 'none';
    editForm.reset();
}

// Show loading state
function showLoading() {
    notesGrid.innerHTML = '<p class="loading">Loading notes...</p>';
}

// Show message to user
function showMessage(message, type) {
    // Remove existing messages
    const existingMessages = document.querySelectorAll('.error, .success');
    existingMessages.forEach(msg => msg.remove());
    
    // Create new message
    const messageDiv = document.createElement('div');
    messageDiv.className = type;
    messageDiv.textContent = message;
    
    // Insert at top of container
    const container = document.querySelector('.container');
    container.insertBefore(messageDiv, container.firstChild);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        messageDiv.remove();
    }, 5000);
}

// Utility Functions
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(dateString) {
    if (!dateString) return 'Unknown';
    
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit'
    });
}