#!/usr/bin/env python3
"""
Personal Factory - FREE AI Assistant
Main application orchestrator connecting all components
ONLY USES FREE TOOLS AND APIS
"""
import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, jsonify, Response, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import json
import io

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import our FREE modules
try:
    from agents.model_manager import model_manager
    from agents.free_mcp_tools import free_mcp_tools
    from agents.whisper_service import free_whisper_service
    from exports.export_manager import free_export_manager
    from exports.version_tracker import free_version_tracker
    from agents.generate import generate_answer
    from ui.styles import THEME_CSS, THEME_JS
    from config.settings import load_env
    logger.info("✅ All FREE modules imported successfully")
except Exception as e:
    logger.error(f"❌ Module import failed: {e}")
    sys.exit(1)

# Load environment
load_env()

# Initialize Flask app with UI
app = Flask(__name__, 
           static_folder='ui/static', 
           template_folder='ui/templates')
CORS(app, origins=["*"])
socketio = SocketIO(app, cors_allowed_origins="*")

# Global state for FREE services
class PersonalFactoryState:
    """Track state of all FREE services"""
    def __init__(self):
        self.conversations = {}
        self.current_conversation = None
        self.active_models = []
        self.service_status = {}
        self.initialize_services()
    
    def initialize_services(self):
        """Initialize all FREE services"""
        logger.info("🚀 Initializing Personal Factory FREE services...")
        
        # Test model manager
        try:
            models = model_manager.get_available_models()
            self.active_models = models
            self.service_status['models'] = {'status': 'healthy', 'count': len(models)}
            logger.info(f"✅ Models ready: {models[:3]}...")
        except Exception as e:
            self.service_status['models'] = {'status': 'error', 'error': str(e)}
            logger.error(f"❌ Models failed: {e}")
        
        # Test MCP tools
        try:
            tools = free_mcp_tools.get_available_tools()
            self.service_status['tools'] = {'status': 'healthy', 'count': len(tools)}
            logger.info(f"✅ FREE tools ready: {len(tools)} tools")
        except Exception as e:
            self.service_status['tools'] = {'status': 'error', 'error': str(e)}
            logger.error(f"❌ Tools failed: {e}")
        
        # Test whisper service
        try:
            whisper_info = free_whisper_service.get_model_info()
            self.service_status['whisper'] = {'status': 'healthy', 'models': whisper_info['available_models']}
            logger.info("✅ FREE Whisper ready")
        except Exception as e:
            self.service_status['whisper'] = {'status': 'error', 'error': str(e)}
            logger.error(f"❌ Whisper failed: {e}")
        
        # Test export manager
        try:
            formats = free_export_manager.get_supported_formats()
            self.service_status['exports'] = {'status': 'healthy', 'formats': len(formats['formats'])}
            logger.info(f"✅ FREE exports ready: {len(formats['formats'])} formats")
        except Exception as e:
            self.service_status['exports'] = {'status': 'error', 'error': str(e)}
            logger.error(f"❌ Exports failed: {e}")

# Initialize global state
state = PersonalFactoryState()

# MAIN ROUTES - Frontend Serving
@app.route('/')
def index():
    """Serve the main FREE ChatGPT-style UI"""
    try:
        return render_template('index.html', 
                             css=THEME_CSS, 
                             js=THEME_JS,
                             service_status=state.service_status,
                             available_models=state.active_models[:5])
    except Exception as e:
        logger.error(f"UI serving failed: {e}")
        return f"""
        <html><body style="font-family: arial; padding: 20px; background: #1a1a1a; color: white;">
        <h1>Personal Factory - FREE AI Assistant</h1>
        <p>UI template missing. Service status:</p>
        <pre>{json.dumps(state.service_status, indent=2)}</pre>
        <p>Available models: {', '.join(state.active_models[:3])}</p>
        <p style="color: #10a37f;">All services are FREE - no paid APIs!</p>
        </body></html>
        """

# API ROUTES - Core Chat Functionality
@app.route('/api/chat', methods=['POST'])
def chat():
    """Main chat endpoint - FREE models only"""
    try:
        data = request.json
        message = data.get('message', '')
        model_name = data.get('model', 'auto')
        conversation_id = data.get('conversation_id')
        
        if not message.strip():
            return jsonify({'success': False, 'error': 'Empty message'}), 400
        
        # Select best FREE model for the task
        if model_name == 'auto':
            model_name = model_manager.get_best_model_for_task(message)
        
        logger.info(f"Processing message with FREE model: {model_name}")
        
        # Generate response using FREE models only
        response_data = model_manager.generate_response(
            prompt=message,
            model_name=model_name,
            system_prompt="You are a helpful AI assistant. Always mention that you're using FREE tools and models.",
            temperature=0.7
        )
        
        if response_data.get('success'):
            # Store conversation (simple in-memory for now)
            if conversation_id not in state.conversations:
                state.conversations[conversation_id] = []
            
            state.conversations[conversation_id].extend([
                {'role': 'user', 'content': message, 'timestamp': datetime.now().isoformat()},
                {'role': 'assistant', 'content': response_data['content'], 'timestamp': datetime.now().isoformat()}
            ])
            
            return jsonify({
                'success': True,
                'response': response_data['content'],
                'model': response_data.get('model', model_name),
                'cost': 'FREE',
                'conversation_id': conversation_id
            })
        else:
            return jsonify({
                'success': False, 
                'error': response_data.get('error', 'Model generation failed'),
                'cost': 'FREE'
            }), 500
            
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({
            'success': False, 
            'error': f'Chat service error: {str(e)}',
            'cost': 'FREE'
        }), 500

@app.route('/api/stream-chat', methods=['POST'])
def stream_chat():
    """Streaming chat responses like ChatGPT - FREE only"""
    def generate():
        try:
            data = request.json
            message = data.get('message', '')
            model_name = data.get('model', 'auto')
            
            if model_name == 'auto':
                model_name = model_manager.get_best_model_for_task(message)
            
            # For now, simulate streaming by chunking the response
            response_data = model_manager.generate_response(
                prompt=message,
                model_name=model_name,
                system_prompt="You are a helpful AI assistant using FREE tools.",
                temperature=0.7
            )
            
            if response_data.get('success'):
                content = response_data['content']
                words = content.split(' ')
                
                for i, word in enumerate(words):
                    chunk_data = {
                        'chunk': word + ' ',
                        'index': i,
                        'model': model_name,
                        'cost': 'FREE'
                    }
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                    
                # Final chunk
                yield f"data: {json.dumps({'chunk': '', 'done': True, 'cost': 'FREE'})}\n\n"
            else:
                yield f"data: {json.dumps({'error': 'Generation failed', 'cost': 'FREE'})}\n\n"
                
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e), 'cost': 'FREE'})}\n\n"
    
    return Response(generate(), mimetype='text/event-stream')

# WHISPER/VOICE ROUTES - FREE Audio Processing
@app.route('/api/transcribe', methods=['POST'])
def transcribe_audio():
    """FREE audio transcription endpoint"""
    try:
        if 'audio' not in request.files:
            return jsonify({'success': False, 'error': 'No audio file provided'}), 400
        
        audio_file = request.files['audio']
        
        # Save temporarily
        temp_path = f"/tmp/audio_{datetime.now().timestamp()}.webm"
        audio_file.save(temp_path)
        
        # Transcribe using FREE service
        result = free_whisper_service.transcribe_with_fallbacks(temp_path)
        
        # Cleanup
        os.unlink(temp_path)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        return jsonify({
            'success': False, 
            'error': str(e),
            'cost': 'FREE'
        }), 500

# EXPORT ROUTES - FREE Export Functionality
@app.route('/api/export', methods=['POST'])
def export_content():
    """FREE content export endpoint"""
    try:
        data = request.json
        content = data.get('content', '')
        format_type = data.get('format', 'pdf')
        title = data.get('title', 'export')
        
        # Create export using FREE tools
        result = free_export_manager.create_export(
            title=title,
            content=content,
            format_type=format_type,
            metadata={'exported_at': datetime.now().isoformat()}
        )
        
        if result['success']:
            # Send file
            file_path = result['file_path']
            return send_file(
                file_path,
                as_attachment=True,
                download_name=Path(file_path).name
            )
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logger.error(f"Export error: {e}")
        return jsonify({
            'success': False, 
            'error': str(e),
            'cost': 'FREE'
        }), 500

@app.route('/api/export/formats', methods=['GET'])
def get_export_formats():
    """Get available FREE export formats"""
    try:
        formats = free_export_manager.get_supported_formats()
        return jsonify(formats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# TOOLS/MCP ROUTES - FREE Tool Integration
@app.route('/api/tools', methods=['GET'])
def get_available_tools():
    """Get available FREE MCP tools"""
    try:
        tools = free_mcp_tools.get_available_tools()
        return jsonify({
            'tools': tools,
            'count': len(tools),
            'cost': 'FREE'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tools/execute', methods=['POST'])
def execute_tool():
    """Execute a FREE MCP tool"""
    try:
        data = request.json
        tool_name = data.get('tool')
        kwargs = data.get('params', {})
        
        result = free_mcp_tools.execute_tool(tool_name, **kwargs)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Tool execution error: {e}")
        return jsonify({
            'success': False, 
            'error': str(e),
            'cost': 'FREE'
        }), 500

# HEALTH CHECK - System Status
@app.route('/api/health', methods=['GET'])
def health_check():
    """Check all FREE system components"""
    try:
        # Update service status
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'services': state.service_status,
            'models': {
                'available': len(state.active_models),
                'list': state.active_models[:5],
                'health': model_manager.health_check()
            },
            'tools': {
                'available': len(free_mcp_tools.get_available_tools()),
                'cost': 'FREE'
            },
            'whisper': free_whisper_service.get_model_info(),
            'exports': free_export_manager.get_supported_formats(),
            'cost': 'ALL SERVICES ARE FREE'
        }
        
        # Check if any service is unhealthy
        unhealthy_services = [
            name for name, info in state.service_status.items() 
            if info.get('status') != 'healthy'
        ]
        
        if unhealthy_services:
            health_status['status'] = 'degraded'
            health_status['unhealthy_services'] = unhealthy_services
        
        return jsonify(health_status)
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat(),
            'cost': 'FREE'
        }), 503

# WEBSOCKET EVENTS - Real-time Features
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info("Client connected to FREE Personal Factory")
    emit('connection_status', {
        'status': 'connected',
        'services': state.service_status,
        'models': state.active_models[:5],
        'cost': 'FREE'
    })

@socketio.on('voice_data')
def handle_voice_data(data):
    """Process voice input in real-time - FREE only"""
    try:
        # This would process audio chunks in real-time
        # For now, just acknowledge
        emit('voice_status', {
            'status': 'processing',
            'message': 'Processing audio with FREE Whisper...',
            'cost': 'FREE'
        })
    except Exception as e:
        emit('voice_error', {'error': str(e), 'cost': 'FREE'})

@socketio.on('request_models')
def handle_model_request():
    """Send available FREE models"""
    try:
        models_info = model_manager.health_check()
        emit('models_update', {
            'models': models_info,
            'active': state.active_models,
            'cost': 'FREE'
        })
    except Exception as e:
        emit('models_error', {'error': str(e), 'cost': 'FREE'})

# ERROR HANDLERS
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'error': 'Endpoint not found',
        'available_endpoints': [
            '/api/chat', '/api/stream-chat', '/api/transcribe',
            '/api/export', '/api/tools', '/api/health'
        ],
        'cost': 'FREE'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'error': 'Internal server error',
        'message': 'Check logs for details',
        'cost': 'FREE'
    }), 500

# STARTUP
def start_personal_factory():
    """Start the Personal Factory FREE AI Assistant"""
    logger.info("🚀 Starting Personal Factory - FREE AI Assistant")
    logger.info("=" * 60)
    logger.info("✅ ALL SERVICES ARE COMPLETELY FREE")
    logger.info("✅ NO PAID APIS OR SERVICES USED")
    logger.info("✅ LOCAL PROCESSING + FREE TIERS ONLY")
    logger.info("=" * 60)
    
    # Print service status
    for service, status in state.service_status.items():
        if status['status'] == 'healthy':
            logger.info(f"✅ {service.upper()}: Ready")
        else:
            logger.warning(f"⚠️  {service.upper()}: {status.get('error', 'Unknown error')}")
    
    logger.info(f"🤖 Available FREE models: {', '.join(state.active_models[:3])}")
    logger.info("🌐 Starting web server on http://localhost:5000")
    logger.info("💰 Cost: $0.00 - Everything is FREE!")

if __name__ == '__main__':
    start_personal_factory()
    
    # Start the app on port 3000
    socketio.run(
        app,
        debug=True,
        host='0.0.0.0',
        port=3000,
        allow_unsafe_werkzeug=True
    )
