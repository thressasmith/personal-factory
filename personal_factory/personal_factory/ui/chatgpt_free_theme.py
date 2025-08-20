"""
FREE ChatGPT-Style Theme for Gradio
Modern chat interface using only free tools and CSS/JS
No paid services or external dependencies
"""

# ChatGPT-inspired CSS theme (completely free)
CHATGPT_FREE_CSS = """
/* FREE ChatGPT-Style Interface */
/* Using only CSS - no external dependencies */

:root {
    --bg-primary: #212121;
    --bg-secondary: #2f2f2f;
    --bg-tertiary: #1e1e1e;
    --text-primary: #ececec;
    --text-secondary: #b4b4b4;
    --accent-primary: #10a37f;
    --accent-hover: #0d8a6b;
    --border-color: #4d4d4f;
    --message-user: #2f2f2f;
    --message-assistant: #444654;
    --input-bg: #40414f;
    --button-primary: #10a37f;
    --button-secondary: #40414f;
}

/* Light theme variables */
.light-theme {
    --bg-primary: #ffffff;
    --bg-secondary: #f7f7f8;
    --bg-tertiary: #ffffff;
    --text-primary: #353740;
    --text-secondary: #6e6e80;
    --accent-primary: #10a37f;
    --accent-hover: #0d8a6b;
    --border-color: #d1d5db;
    --message-user: #f7f7f8;
    --message-assistant: #ffffff;
    --input-bg: #ffffff;
    --button-primary: #10a37f;
    --button-secondary: #f7f7f8;
}

/* Global styles */
* {
    box-sizing: border-box;
}

body, .gradio-container {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif !important;
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
    margin: 0;
    padding: 0;
}

/* Main layout */
.gradio-container {
    max-width: none !important;
    margin: 0 !important;
    padding: 0 !important;
    height: 100vh !important;
}

/* Chat container */
.chat-container {
    display: flex;
    height: 100vh;
    background: var(--bg-primary);
}

/* Sidebar */
.sidebar {
    width: 260px;
    background: var(--bg-secondary);
    border-right: 1px solid var(--border-color);
    display: flex;
    flex-direction: column;
    padding: 12px;
}

.sidebar-header {
    padding: 12px 0;
    border-bottom: 1px solid var(--border-color);
    margin-bottom: 12px;
}

.new-chat-btn {
    background: var(--button-primary) !important;
    color: white !important;
    border: none !important;
    border-radius: 6px !important;
    padding: 12px 16px !important;
    font-weight: 500 !important;
    cursor: pointer !important;
    width: 100% !important;
    margin-bottom: 12px !important;
}

.new-chat-btn:hover {
    background: var(--accent-hover) !important;
}

.conversation-list {
    flex: 1;
    overflow-y: auto;
}

.conversation-item {
    padding: 12px;
    margin: 2px 0;
    border-radius: 6px;
    cursor: pointer;
    transition: background-color 0.2s;
    color: var(--text-primary);
    font-size: 14px;
    border: none;
    background: transparent;
    width: 100%;
    text-align: left;
}

.conversation-item:hover {
    background: var(--bg-tertiary);
}

.conversation-item.active {
    background: var(--bg-tertiary);
}

/* Main chat area */
.chat-main {
    flex: 1;
    display: flex;
    flex-direction: column;
    background: var(--bg-primary);
}

/* Chat header */
.chat-header {
    padding: 16px 24px;
    border-bottom: 1px solid var(--border-color);
    background: var(--bg-secondary);
    display: flex;
    justify-content: between;
    align-items: center;
}

.chat-title {
    font-size: 18px;
    font-weight: 600;
    color: var(--text-primary);
}

.theme-toggle {
    background: var(--button-secondary) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 6px !important;
    padding: 8px 12px !important;
    color: var(--text-primary) !important;
    cursor: pointer !important;
}

/* Messages area */
.messages-container {
    flex: 1;
    overflow-y: auto;
    padding: 0;
    background: var(--bg-primary);
}

.message {
    padding: 24px;
    border-bottom: 1px solid var(--border-color);
    display: flex;
    gap: 16px;
    max-width: none;
    margin: 0;
}

.message.user {
    background: var(--message-user);
}

.message.assistant {
    background: var(--message-assistant);
}

.message-avatar {
    width: 30px;
    height: 30px;
    border-radius: 4px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 600;
    font-size: 14px;
    flex-shrink: 0;
}

.message-avatar.user {
    background: var(--accent-primary);
    color: white;
}

.message-avatar.assistant {
    background: var(--button-primary);
    color: white;
}

.message-content {
    flex: 1;
    line-height: 1.6;
    color: var(--text-primary);
}

.message-content pre {
    background: var(--bg-tertiary);
    border: 1px solid var(--border-color);
    border-radius: 6px;
    padding: 12px;
    overflow-x: auto;
    margin: 8px 0;
}

.message-content code {
    background: var(--bg-tertiary);
    padding: 2px 6px;
    border-radius: 4px;
    font-family: 'SF Mono', Monaco, 'Cascadia Code', 'Roboto Mono', Consolas, 'Courier New', monospace;
}

.message-actions {
    display: flex;
    gap: 8px;
    margin-top: 8px;
    opacity: 0;
    transition: opacity 0.2s;
}

.message:hover .message-actions {
    opacity: 1;
}

.message-action-btn {
    background: transparent !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 4px !important;
    padding: 4px 8px !important;
    font-size: 12px !important;
    color: var(--text-secondary) !important;
    cursor: pointer !important;
}

.message-action-btn:hover {
    background: var(--bg-tertiary) !important;
    color: var(--text-primary) !important;
}

/* Input area */
.input-area {
    padding: 24px;
    background: var(--bg-primary);
    border-top: 1px solid var(--border-color);
}

.input-container {
    max-width: 768px;
    margin: 0 auto;
    position: relative;
}

.input-box {
    background: var(--input-bg) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 12px !important;
    padding: 12px 48px 12px 16px !important;
    color: var(--text-primary) !important;
    font-size: 16px !important;
    line-height: 1.5 !important;
    resize: none !important;
    outline: none !important;
    width: 100% !important;
    min-height: 48px !important;
    max-height: 200px !important;
}

.input-box:focus {
    border-color: var(--accent-primary) !important;
    box-shadow: 0 0 0 2px rgba(16, 163, 127, 0.1) !important;
}

.send-button {
    position: absolute !important;
    right: 8px !important;
    top: 50% !important;
    transform: translateY(-50%) !important;
    background: var(--button-primary) !important;
    border: none !important;
    border-radius: 6px !important;
    width: 32px !important;
    height: 32px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    cursor: pointer !important;
    color: white !important;
}

.send-button:hover {
    background: var(--accent-hover) !important;
}

.send-button:disabled {
    background: var(--text-secondary) !important;
    cursor: not-allowed !important;
}

/* Voice input */
.voice-button {
    position: absolute !important;
    right: 48px !important;
    top: 50% !important;
    transform: translateY(-50%) !important;
    background: transparent !important;
    border: none !important;
    border-radius: 6px !important;
    width: 32px !important;
    height: 32px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    cursor: pointer !important;
    color: var(--text-secondary) !important;
}

.voice-button:hover {
    color: var(--text-primary) !important;
    background: var(--bg-tertiary) !important;
}

.voice-button.recording {
    color: #ef4444 !important;
    animation: pulse 1s infinite !important;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

/* Welcome screen */
.welcome-screen {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 48px 24px;
    text-align: center;
}

.welcome-title {
    font-size: 32px;
    font-weight: 600;
    margin-bottom: 16px;
    color: var(--text-primary);
}

.welcome-subtitle {
    font-size: 18px;
    color: var(--text-secondary);
    margin-bottom: 32px;
    max-width: 600px;
    line-height: 1.5;
}

.welcome-examples {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 16px;
    max-width: 800px;
    width: 100%;
}

.welcome-example {
    background: var(--bg-secondary);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 20px;
    cursor: pointer;
    transition: all 0.2s;
}

.welcome-example:hover {
    border-color: var(--accent-primary);
    transform: translateY(-2px);
}

.example-title {
    font-weight: 600;
    margin-bottom: 8px;
    color: var(--text-primary);
}

.example-description {
    color: var(--text-secondary);
    font-size: 14px;
    line-height: 1.4;
}

/* Loading states */
.loading-dots {
    display: inline-flex;
    gap: 4px;
    align-items: center;
}

.loading-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--text-secondary);
    animation: loading 1.4s infinite ease-in-out both;
}

.loading-dot:nth-child(1) { animation-delay: -0.32s; }
.loading-dot:nth-child(2) { animation-delay: -0.16s; }

@keyframes loading {
    0%, 80%, 100% {
        transform: scale(0);
        opacity: 0.5;
    }
    40% {
        transform: scale(1);
        opacity: 1;
    }
}

/* Responsive design */
@media (max-width: 768px) {
    .sidebar {
        width: 100%;
        position: fixed;
        left: -100%;
        transition: left 0.3s;
        z-index: 1000;
    }
    
    .sidebar.open {
        left: 0;
    }
    
    .chat-main {
        width: 100%;
    }
    
    .message {
        padding: 16px;
    }
    
    .input-area {
        padding: 16px;
    }
}

/* Scrollbar styling */
::-webkit-scrollbar {
    width: 6px;
}

::-webkit-scrollbar-track {
    background: var(--bg-secondary);
}

::-webkit-scrollbar-thumb {
    background: var(--border-color);
    border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
    background: var(--text-secondary);
}

/* Hide Gradio elements we don't want */
.gradio-container .wrap {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
}

.gradio-container .panel {
    border: none !important;
    background: transparent !important;
}

/* Custom button styles */
.btn-primary {
    background: var(--button-primary) !important;
    border: none !important;
    color: white !important;
    border-radius: 6px !important;
    font-weight: 500 !important;
}

.btn-primary:hover {
    background: var(--accent-hover) !important;
}

.btn-secondary {
    background: var(--button-secondary) !important;
    border: 1px solid var(--border-color) !important;
    color: var(--text-primary) !important;
    border-radius: 6px !important;
}

.btn-secondary:hover {
    background: var(--bg-tertiary) !important;
}

/* Status indicators */
.status-free {
    background: #10a37f;
    color: white;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 500;
    display: inline-block;
    margin-left: 8px;
}

.model-indicator {
    font-size: 12px;
    color: var(--text-secondary);
    background: var(--bg-tertiary);
    padding: 4px 8px;
    border-radius: 4px;
    display: inline-block;
}
"""

# Free JavaScript for ChatGPT-style interactions
CHATGPT_FREE_JS = """
// FREE ChatGPT-Style JavaScript
// No external dependencies - pure vanilla JS

class ChatGPTFreeInterface {
    constructor() {
        this.currentTheme = 'dark';
        this.conversations = [];
        this.currentConversationId = null;
        this.isRecording = false;
        
        this.init();
    }
    
    init() {
        this.setupThemeToggle();
        this.setupKeyboardShortcuts();
        this.setupAutoResize();
        this.setupVoiceInput();
        this.loadConversations();
        
        console.log('✅ FREE ChatGPT Interface initialized');
    }
    
    setupThemeToggle() {
        const toggleTheme = () => {
            this.currentTheme = this.currentTheme === 'dark' ? 'light' : 'dark';
            document.body.className = this.currentTheme === 'light' ? 'light-theme' : '';
            localStorage.setItem('chatgpt-theme', this.currentTheme);
            
            // Update theme toggle button text
            const toggleBtn = document.querySelector('.theme-toggle');
            if (toggleBtn) {
                toggleBtn.textContent = this.currentTheme === 'dark' ? '☀️' : '🌙';
            }
        };
        
        // Load saved theme
        const savedTheme = localStorage.getItem('chatgpt-theme');
        if (savedTheme) {
            this.currentTheme = savedTheme;
            document.body.className = this.currentTheme === 'light' ? 'light-theme' : '';
        }
        
        // Setup toggle button
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('theme-toggle')) {
                toggleTheme();
            }
        });
    }
    
    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + Enter to send message
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                const sendBtn = document.querySelector('.send-button');
                if (sendBtn && !sendBtn.disabled) {
                    sendBtn.click();
                }
            }
            
            // Ctrl/Cmd + N for new conversation
            if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
                e.preventDefault();
                this.startNewConversation();
            }
            
            // Escape to stop voice recording
            if (e.key === 'Escape' && this.isRecording) {
                this.stopVoiceRecording();
            }
        });
    }
    
    setupAutoResize() {
        // Auto-resize textarea as user types
        document.addEventListener('input', (e) => {
            if (e.target.classList.contains('input-box')) {
                const textarea = e.target;
                textarea.style.height = 'auto';
                textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px';
                
                // Update send button state
                const sendBtn = document.querySelector('.send-button');
                if (sendBtn) {
                    sendBtn.disabled = !textarea.value.trim();
                }
            }
        });
    }
    
    setupVoiceInput() {
        // Setup voice recording button
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('voice-button')) {
                if (this.isRecording) {
                    this.stopVoiceRecording();
                } else {
                    this.startVoiceRecording();
                }
            }
        });
    }
    
    startVoiceRecording() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            this.showToast('Voice recording not supported in this browser', 'error');
            return;
        }
        
        const voiceBtn = document.querySelector('.voice-button');
        if (voiceBtn) {
            voiceBtn.classList.add('recording');
            voiceBtn.innerHTML = '⏹️';
        }
        
        this.isRecording = true;
        this.showToast('Recording... Press ESC to stop', 'info');
        
        // This would integrate with the actual voice recording
        // For now, just simulate
        setTimeout(() => {
            if (this.isRecording) {
                this.stopVoiceRecording();
            }
        }, 5000);
    }
    
    stopVoiceRecording() {
        const voiceBtn = document.querySelector('.voice-button');
        if (voiceBtn) {
            voiceBtn.classList.remove('recording');
            voiceBtn.innerHTML = '🎤';
        }
        
        this.isRecording = false;
        this.showToast('Recording stopped', 'success');
    }
    
    startNewConversation() {
        const conversationId = 'conv_' + Date.now();
        const conversation = {
            id: conversationId,
            title: 'New Chat',
            messages: [],
            created_at: new Date().toISOString()
        };
        
        this.conversations.unshift(conversation);
        this.currentConversationId = conversationId;
        
        this.updateConversationList();
        this.updateChatArea();
        
        // Focus on input
        const inputBox = document.querySelector('.input-box');
        if (inputBox) {
            inputBox.focus();
        }
    }
    
    updateConversationList() {
        const listContainer = document.querySelector('.conversation-list');
        if (!listContainer) return;
        
        listContainer.innerHTML = this.conversations.map(conv => `
            <button class="conversation-item ${conv.id === this.currentConversationId ? 'active' : ''}"
                    data-conversation-id="${conv.id}">
                ${conv.title}
                <span class="status-free">FREE</span>
            </button>
        `).join('');
        
        // Add click handlers
        listContainer.addEventListener('click', (e) => {
            const item = e.target.closest('.conversation-item');
            if (item) {
                this.switchConversation(item.dataset.conversationId);
            }
        });
    }
    
    switchConversation(conversationId) {
        this.currentConversationId = conversationId;
        this.updateConversationList();
        this.updateChatArea();
    }
    
    updateChatArea() {
        const conversation = this.conversations.find(c => c.id === this.currentConversationId);
        const messagesContainer = document.querySelector('.messages-container');
        
        if (!conversation || !messagesContainer) return;
        
        if (conversation.messages.length === 0) {
            messagesContainer.innerHTML = this.getWelcomeScreen();
        } else {
            messagesContainer.innerHTML = conversation.messages.map(msg => 
                this.formatMessage(msg)
            ).join('');
        }
        
        // Scroll to bottom
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
    
    getWelcomeScreen() {
        return `
            <div class="welcome-screen">
                <div class="welcome-title">Personal Factory</div>
                <div class="welcome-subtitle">
                    Your FREE AI assistant powered by local models and open-source tools.
                    No paid APIs, complete privacy, unlimited usage.
                </div>
                <div class="welcome-examples">
                    <div class="welcome-example" onclick="chatInterface.fillExample('Analyze this document for key insights')">
                        <div class="example-title">📄 Document Analysis</div>
                        <div class="example-description">Upload and analyze PDFs, research papers, and documents</div>
                    </div>
                    <div class="welcome-example" onclick="chatInterface.fillExample('Generate a presentation about renewable energy')">
                        <div class="example-title">📊 Content Creation</div>
                        <div class="example-description">Create presentations, reports, and visual content</div>
                    </div>
                    <div class="welcome-example" onclick="chatInterface.fillExample('Help me learn Python programming')">
                        <div class="example-title">🎓 Learning Assistant</div>
                        <div class="example-description">Get help with coding, explanations, and tutorials</div>
                    </div>
                    <div class="welcome-example" onclick="chatInterface.fillExample('Search the web for latest AI news')">
                        <div class="example-title">🔍 Research & Search</div>
                        <div class="example-description">Search the web and gather information on any topic</div>
                    </div>
                </div>
            </div>
        `;
    }
    
    fillExample(text) {
        const inputBox = document.querySelector('.input-box');
        if (inputBox) {
            inputBox.value = text;
            inputBox.style.height = 'auto';
            inputBox.style.height = Math.min(inputBox.scrollHeight, 200) + 'px';
            inputBox.focus();
            
            // Enable send button
            const sendBtn = document.querySelector('.send-button');
            if (sendBtn) {
                sendBtn.disabled = false;
            }
        }
    }
    
    formatMessage(message) {
        const isUser = message.role === 'user';
        const avatar = isUser ? 'You' : 'AI';
        const avatarClass = isUser ? 'user' : 'assistant';
        
        return `
            <div class="message ${avatarClass}">
                <div class="message-avatar ${avatarClass}">
                    ${isUser ? '👤' : '🤖'}
                </div>
                <div class="message-content">
                    ${this.formatMessageContent(message.content)}
                    <div class="message-actions">
                        <button class="message-action-btn" onclick="chatInterface.copyMessage('${message.id}')">
                            📋 Copy
                        </button>
                        ${!isUser ? `
                            <button class="message-action-btn" onclick="chatInterface.regenerateMessage('${message.id}')">
                                🔄 Regenerate
                            </button>
                        ` : ''}
                        <span class="model-indicator">FREE Model</span>
                    </div>
                </div>
            </div>
        `;
    }
    
    formatMessageContent(content) {
        // Basic markdown-like formatting
        let formatted = content
            .replace(/```([\\s\\S]*?)```/g, '<pre><code>$1</code></pre>')
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/\\*\\*([^*]+)\\*\\*/g, '<strong>$1</strong>')
            .replace(/\\*([^*]+)\\*/g, '<em>$1</em>')
            .replace(/\\n/g, '<br>');
        
        return formatted;
    }
    
    copyMessage(messageId) {
        // Find and copy message content
        const message = this.findMessage(messageId);
        if (message) {
            navigator.clipboard.writeText(message.content).then(() => {
                this.showToast('Message copied to clipboard', 'success');
            });
        }
    }
    
    regenerateMessage(messageId) {
        this.showToast('Regenerating response...', 'info');
        // This would trigger the actual regeneration
        // For now, just show a toast
        setTimeout(() => {
            this.showToast('Response regenerated', 'success');
        }, 2000);
    }
    
    findMessage(messageId) {
        const conversation = this.conversations.find(c => c.id === this.currentConversationId);
        return conversation ? conversation.messages.find(m => m.id === messageId) : null;
    }
    
    showToast(message, type = 'info') {
        // Create toast notification
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        toast.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: var(--bg-secondary);
            color: var(--text-primary);
            padding: 12px 16px;
            border-radius: 6px;
            border: 1px solid var(--border-color);
            z-index: 10000;
            animation: slideIn 0.3s ease;
        `;
        
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => {
                document.body.removeChild(toast);
            }, 300);
        }, 3000);
    }
    
    loadConversations() {
        // Load conversations from localStorage
        const saved = localStorage.getItem('chatgpt-conversations');
        if (saved) {
            this.conversations = JSON.parse(saved);
        }
        
        // Start with a new conversation if none exist
        if (this.conversations.length === 0) {
            this.startNewConversation();
        } else {
            this.currentConversationId = this.conversations[0].id;
            this.updateConversationList();
            this.updateChatArea();
        }
    }
    
    saveConversations() {
        localStorage.setItem('chatgpt-conversations', JSON.stringify(this.conversations));
    }
}

// CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.chatInterface = new ChatGPTFreeInterface();
    });
} else {
    window.chatInterface = new ChatGPTFreeInterface();
}

console.log('✅ FREE ChatGPT-style interface loaded');
"""

def get_chatgpt_free_theme():
    """Get the complete free ChatGPT theme"""
    return {
        "css": CHATGPT_FREE_CSS,
        "js": CHATGPT_FREE_JS,
        "cost": "FREE",
        "description": "ChatGPT-style interface using only free tools and vanilla CSS/JS"
    }
