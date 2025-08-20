# ui/chat_ui.py - Enhanced chat UI components
import gradio as gr
import requests
import json
import markdown
from typing import List, Dict, Any

API_BASE = "http://127.0.0.1:8000"

class ChatUI:
    """Enhanced chat UI with bubbles, markdown, and features"""
    
    @staticmethod
    def create_chat_interface():
        """Create the complete chat interface"""
        
        with gr.Row():
            # Left sidebar - Conversation list
            with gr.Column(scale=2):
                gr.Markdown("### 💬 Conversations")
                
                new_chat_btn = gr.Button("➕ New Chat", variant="primary")
                chat_list = gr.HTML()
                
                with gr.Row():
                    delete_chat_btn = gr.Button("🗑️", variant="secondary", size="sm")
                    pin_chat_btn = gr.Button("📌", variant="secondary", size="sm")
                    search_chats = gr.Textbox(placeholder="Search chats...", lines=1)
                
                selected_chat_id = gr.Textbox(visible=False)
            
            # Main chat area
            with gr.Column(scale=5):
                chat_title = gr.Markdown("### Select a conversation")
                
                # Chat messages with bubble styling
                chat_messages = gr.HTML(
                    value=ChatUI._get_welcome_html(),
                    elem_id="chat-messages"
                )
                
                # Input area with dictation
                with gr.Row():
                    with gr.Column(scale=8):
                        chat_input = gr.Textbox(
                            label="",
                            placeholder="Type your message... (or use 🎤 for voice)",
                            lines=2,
                            max_lines=5
                        )
                    with gr.Column(scale=1):
                        dictate_btn = gr.Button("🎤", variant="secondary")
                        audio_input = gr.Audio(visible=False, source="microphone", type="filepath")
                
                # Chat controls
                with gr.Row():
                    send_btn = gr.Button("Send", variant="primary")
                    regenerate_btn = gr.Button("🔄", variant="secondary", size="sm")
                    export_btn = gr.Button("📤", variant="secondary", size="sm")
                
                # Status and suggestions
                chat_status = gr.Markdown("Ready to chat! 💫")
                suggestions = gr.HTML()
            
            # Right sidebar - Tools and artifacts
            with gr.Column(scale=2):
                gr.Markdown("### 🛠️ Tools")
                
                with gr.Accordion("Quick Actions", open=True):
                    research_btn = gr.Button("🔍 Research Mode", size="sm")
                    create_btn = gr.Button("🎨 Create Mode", size="sm")
                
                with gr.Accordion("Artifacts", open=True):
                    artifacts_display = gr.HTML()
                
                with gr.Accordion("Settings", open=False):
                    enable_web = gr.Checkbox(label="Web search", value=True)
                    enable_memory = gr.Checkbox(label="Long-term memory", value=True)
                    auto_title = gr.Checkbox(label="Auto-generate titles", value=True)
        
        return {
            'new_chat_btn': new_chat_btn,
            'chat_list': chat_list,
            'selected_chat_id': selected_chat_id,
            'chat_title': chat_title,
            'chat_messages': chat_messages,
            'chat_input': chat_input,
            'dictate_btn': dictate_btn,
            'audio_input': audio_input,
            'send_btn': send_btn,
            'chat_status': chat_status,
            'suggestions': suggestions,
            'artifacts_display': artifacts_display
        }
    
    @staticmethod
    def _get_welcome_html():
        """Get ChatGPT-style welcome message HTML"""
        return """
        <div style="height: 400px; overflow-y: auto; padding: 24px; background: #ffffff; 
                    border: 2px solid #000000; border-radius: 12px;">
            <div style="text-align: center; padding: 40px 20px; color: #000000;">
                <div style="width: 60px; height: 60px; margin: 0 auto 20px; background: #ffffff; 
                            border-radius: 50%; display: flex; align-items: center; justify-content: center;
                            border: 2px solid #000000;">
                    <span style="font-size: 24px; color: #000000;">Chat</span>
                </div>
                <h3 style="color: #000000; font-size: 20px; font-weight: 600; margin-bottom: 12px;">How can I help you today?</h3>
                <p style="color: #000000; font-size: 15px; margin-bottom: 24px;">I can assist with research, content creation, and much more.</p>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; max-width: 400px; margin: 0 auto;">
                    <div style="padding: 16px; background: #ffffff; border-radius: 8px; border: 2px solid #000000;">
                        <div style="font-size: 13px; color: #000000; font-weight: 500; margin-bottom: 4px;">Research</div>
                        <div style="font-size: 12px; color: #000000;">Find information and answers</div>
                    </div>
                    <div style="padding: 16px; background: #ffffff; border-radius: 8px; border: 2px solid #000000;">
                        <div style="font-size: 13px; color: #000000; font-weight: 500; margin-bottom: 4px;">Create</div>
                        <div style="font-size: 12px; color: #000000;">Make presentations & documents</div>
                    </div>
                    <div style="padding: 16px; background: #ffffff; border-radius: 8px; border: 2px solid #000000;">
                        <div style="font-size: 13px; color: #000000; font-weight: 500; margin-bottom: 4px;">Analyze</div>
                        <div style="font-size: 12px; color: #000000;">Generate charts & data insights</div>
                    </div>
                    <div style="padding: 16px; background: #ffffff; border-radius: 8px; border: 2px solid #000000;">
                        <div style="font-size: 13px; color: #000000; font-weight: 500; margin-bottom: 4px;">Media</div>
                        <div style="font-size: 12px; color: #000000;">Create podcasts & videos</div>
                    </div>
                </div>
            </div>
        </div>
        """
    
    @staticmethod
    def format_chat_messages(messages: List[Dict]) -> str:
        """Format messages as chat bubbles with markdown support"""
        if not messages:
            return ChatUI._get_welcome_html()
        
        html_parts = ["""
        <div style="height: 400px; overflow-y: auto; padding: 15px; background: var(--bg); 
                    border: 1px solid var(--border); border-radius: 6px; line-height: 1.4;">
        """]
        
        for msg in messages:
            role = msg['role']
            content = msg['content']
            timestamp = msg.get('created_at', 0)
            
            # Convert markdown to HTML
            html_content = markdown.markdown(content, extensions=['codehilite', 'fenced_code'])
            
            # Format timestamp
            import datetime
            if timestamp:
                dt = datetime.datetime.fromtimestamp(timestamp)
                time_str = dt.strftime('%H:%M')
            else:
                time_str = ''
            
            if role == 'user':
                # User bubble (right side, pure black and white)
                html_parts.append(f"""
                <div style="display: flex; justify-content: flex-end; margin: 16px 0;">
                    <div style="max-width: 70%; background: #ffffff; color: #000000; 
                                padding: 16px 20px; border-radius: 18px; 
                                border: 2px solid #000000;">
                        <div style="font-size: 15px; line-height: 1.5; font-family: -apple-system, BlinkMacSystemFont, sans-serif;">
                            {html_content}
                        </div>
                        {f'<div style="font-size: 11px; color: #000000; text-align: right; margin-top: 8px;">{time_str}</div>' if time_str else ''}
                    </div>
                </div>
                """)
            elif role == 'assistant':
                # Assistant bubble (left side, pure black and white)
                html_parts.append(f"""
                <div style="display: flex; justify-content: flex-start; margin: 16px 0;">
                    <div style="background: #ffffff; color: #000000; width: 100%;
                                padding: 16px 20px; border-radius: 12px; 
                                border: 2px solid #000000;">
                        <div style="font-size: 15px; line-height: 1.6; font-family: -apple-system, BlinkMacSystemFont, sans-serif;">
                            {html_content}
                        </div>
                        {f'<div style="font-size: 11px; color: #000000; margin-top: 8px;">Assistant • {time_str}</div>' if time_str else '<div style="font-size: 11px; color: #000000; margin-top: 8px;">Assistant</div>'}
                    </div>
                </div>
                """)
        
        html_parts.append("</div>")
        
        # Auto-scroll script
        html_parts.append("""
        <script>
            setTimeout(() => {
                const chatDiv = document.querySelector('#chat-messages div');
                if (chatDiv) chatDiv.scrollTop = chatDiv.scrollHeight;
            }, 100);
        </script>
        """)
        
        return ''.join(html_parts)
    
    @staticmethod
    def format_suggestions(suggestions: List[str]) -> str:
        """Format suggestion buttons"""
        if not suggestions:
            return ""
        
        html_parts = ['<div style="margin: 10px 0;"><strong>💡 Suggestions:</strong></div>']
        
        for suggestion in suggestions[:3]:
            html_parts.append(f"""
            <div style="margin: 4px 0; padding: 8px 12px; background: var(--surface); 
                        border: 1px solid var(--border); border-radius: 15px; cursor: pointer;
                        font-size: 13px; display: inline-block; margin-right: 8px;"
                 onclick="document.querySelector('textarea').value = '{suggestion}'; 
                          document.querySelector('textarea').focus();">
                {suggestion}
            </div>
            """)
        
        return ''.join(html_parts)
    
    @staticmethod
    def format_artifacts(artifacts: List[Dict]) -> str:
        """Format artifacts display"""
        if not artifacts:
            return "<div style='color: var(--muted); font-style: italic;'>No artifacts yet</div>"
        
        html_parts = []
        for artifact in artifacts:
            title = artifact.get('title', 'Untitled')
            file_type = artifact.get('type', 'file').upper()
            path = artifact.get('path', '')
            is_draft = artifact.get('is_draft', False)
            
            status = " (draft)" if is_draft else ""
            rel_path = path.replace('out/', '') if path else ''
            
            # Get appropriate icon
            icon = "📄"
            if file_type == "PPTX":
                icon = "📽️"
            elif file_type == "XLSX":
                icon = "📊"
            elif file_type == "MP3":
                icon = "🎵"
            elif file_type == "MP4":
                icon = "🎬"
            elif file_type == "HTML":
                icon = "📈"
            
            html_parts.append(f"""
            <div style="margin: 8px 0; padding: 10px; background: var(--surface); 
                        border: 1px solid var(--border); border-radius: 6px;">
                <div style="font-weight: 600; margin-bottom: 4px;">
                    {icon} {title}{status}
                </div>
                <div style="font-size: 12px; color: var(--muted); margin-bottom: 6px;">
                    {file_type}
                </div>
                {f'<a href="/files/{rel_path}" target="_blank" style="font-size: 12px; color: var(--primary);">Download</a>' if rel_path else ''}
            </div>
            """)
        
        return ''.join(html_parts) if html_parts else "<div style='color: var(--muted);'>No artifacts</div>"
