# Personal Factory 🏭

A premium AI-powered creative workspace that rivals ChatGPT, Claude, and other top AI services - but **completely FREE**! Features a beautiful modern interface, advanced AI capabilities, and comprehensive content creation tools with zero API costs.

## 🆕 **NEW: Modern Interface Update!**

Personal Factory now features a **stunning modern interface** that matches the quality of premium AI services:

- 🎨 **Beautiful ChatGPT-style design** with Inter font and professional styling
- ⚡ **Lightning-fast responses** with streaming UI and intelligent fallbacks
- 🌙 **Dark/light themes** with smooth transitions and custom color schemes
- 📱 **Mobile-responsive** design that works perfectly on all devices
- 🎤 **Built-in voice input** with Whisper-powered transcription
- 🎯 **Mode-based interface** for Chat, Create, Research, and Tools
- 💫 **Smooth animations** and professional user experience
- 📥 **One-click exports** to PDF, Word, HTML, Markdown, and more

**Experience premium AI without the premium price tag!** 🚀

## Features

### 🧠 **Core Intelligence**
- **Multi-format Ingestion**: PDFs, URLs, text, audio files, RSS feeds, YouTube transcripts
- **Web Search Integration**: DuckDuckGo search with intelligent content extraction
- **Hybrid Retrieval**: Dense embeddings + BM25 + neural reranking for optimal results
- **Smart Deduplication**: Automatic removal of near-duplicate content chunks
- **Intelligent Caching**: Reduces API costs by caching LLM responses

### 💬 **Conversational Interface**
- **Chat System**: Full conversation management with persistent history
- **Voice Input**: Whisper-powered speech-to-text with multiple format support
- **Auto-Titles**: Intelligent conversation title generation
- **Message Search**: Search across all conversation history
- **Conversation Management**: Pin, rename, delete, and organize chats

### 🎨 **Content Creation**
- **Multi-format Output**: Generate slides, spreadsheets, charts, podcasts, PDFs, and bundles
- **Preview Generation**: Automatic previews for PDFs, audio waveforms, images
- **Audio Fallbacks**: Multiple TTS options with placeholder generation when unavailable
- **Content Packs**: Pre-configured templates for research, strategy, and more

### 🔗 **Integrations & Automation**
- **Auto-Push**: Automatically sync content to Notion, Google Docs, and Obsidian
- **Collections & Tags**: Organize knowledge with custom collections and tags
- **Nightly Housekeeping**: Automated maintenance, evaluations, and health checks
- **External APIs**: Canva integration for enhanced visual content

### 🛠 **Modern Interface & Tools**
- **🎨 Beautiful Modern UI**: Premium ChatGPT-style interface with Inter font, dark/light themes, and smooth animations
- **⚡ Lightning Fast**: Instant responses, streaming UI, and intelligent fallbacks for zero downtime
- **📱 Responsive Design**: Mobile-friendly interface that works perfectly on all devices
- **🎯 Mode-Based Interface**: Seamless switching between Chat, Create, Research, and Tools modes
- **🎤 Voice Integration**: Built-in voice input with Whisper-powered transcription
- **🔄 Real-time Updates**: Live processing with WebSocket streaming and status indicators
- **📥 Export Everything**: One-click export to PDF, Word, HTML, Markdown, and more
- **🌙 Theme Support**: Professional dark/light themes with custom color schemes
- **💾 Auto-Save**: Persistent conversations and intelligent session management
- **⚙️ REST API**: Full FastAPI backend with comprehensive endpoints

## Installation

### Prerequisites

Install system dependencies:

```bash
# macOS (using Homebrew)
brew install poppler ffmpeg

# Ubuntu/Debian
sudo apt-get install poppler-utils ffmpeg

# Windows (using Chocolatey)
choco install poppler ffmpeg
```

### Python Setup

```bash
# Clone and navigate to the project
git clone <repository-url>
cd personal_factory

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create environment file (optional)
cp .env.example .env
# Edit .env with your preferences
```

### Environment Configuration

The `.env.example` file includes:

```bash
# Core Features
FEATURE_CANVA=true
FEATURE_TTS=true
SAFE_MODE=standard
ALLOWED_DOMAINS=
BLOCKED_DOMAINS=
DAILY_COST_CAP_USD=5
MAX_QPS=3

# Chat & Voice
USE_OPENAI_WHISPER_API=false
OPENAI_API_KEY=your_openai_key_here
STT_MODEL=base.en
MAX_AUDIO_MB=25
MAX_AUDIO_MINUTES=10

# Integrations
AUTO_PUSH_ENABLED=false
AUTO_PUSH_TARGETS=notion,gdocs,obsidian
NOTION_TOKEN=your_notion_token
NOTION_DATABASE_ID=your_database_id
GOOGLE_CREDENTIALS_PATH=path/to/credentials.json
GOOGLE_FOLDER_ID=your_folder_id
OBSIDIAN_VAULT_PATH=path/to/vault
```

## 🚀 Quick Start (2 Commands!)

### 1. Start the Backend (Terminal 1)

```bash
# Navigate to project directory
cd personal_factory

# Activate virtual environment
source .venv/bin/activate

# Start the FastAPI backend
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

✅ Backend will be available at `http://127.0.0.1:8001`

### 2. Start the Modern UI (Terminal 2)

```bash
# In the same directory, new terminal
source .venv/bin/activate

# Launch the beautiful modern interface
python ui/app.py
```

🎉 **Your Premium AI Workspace is Ready!** 

Open your browser to see the beautiful ChatGPT-style interface with:
- ✨ Modern dark theme by default
- 🎯 Quick access cards for Chat/Create/Research/Tools
- 🎤 Built-in voice input
- ⚡ Lightning-fast responses
- 📱 Mobile-responsive design
- 🌙 Theme toggle (dark/light)
- 💫 Smooth animations and professional styling

### 3. Basic Usage Examples

#### Multi-file Ingestion (API)
```bash
curl -X POST "http://127.0.0.1:8000/ingest_files" \
  -F "files=@document1.pdf" \
  -F "files=@document2.txt"
```

#### Batch URL Ingestion (API)
```bash
curl -X POST "http://127.0.0.1:8000/ingest_batch" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"type": "url", "value": "https://example.com/article", "title": "Research Article"},
      {"type": "text", "value": "Sample text content", "title": "Notes"}
    ]
  }'
```

#### Web Search + RAG (API)
```bash
curl -X POST "http://127.0.0.1:8000/web_ask" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "latest AI developments 2024",
    "k": 6,
    "max_results": 10,
    "max_pages": 5,
    "persist": false
  }'
```

#### All-in-One Content Generation (API)
```bash
curl -X POST "http://127.0.0.1:8000/compose" \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": {
      "topic": "AI productivity tools for teams",
      "notes": "Focus on practical implementation",
      "minutes": 8,
      "slides_count": 12,
      "chart_kind": "bar",
      "use_web": true
    },
    "outputs": ["brief", "slides", "sheet", "chart", "podcast", "zip"]
  }'
```

## Command Line Interface

The CLI provides convenient access to all major features:

### File Operations
```bash
# Upload multiple files
python cli.py files document1.pdf document2.txt notes.md

# Ingest URLs in batch
python cli.py urls https://example.com/article https://blog.example.com/post

# List all generated artifacts
python cli.py artifacts
```

### Knowledge Queries
```bash
# Ask questions using local knowledge base
python cli.py ask "What are the key benefits of AI automation?"

# Web search + RAG query
python cli.py web-ask "current machine learning trends 2024"
```

### Content Generation
```bash
# Generate comprehensive content package
python cli.py compose \
  --topic "Digital transformation strategy" \
  --outs brief,slides,sheet,chart,podcast,zip

# Strategy planning package
python cli.py compose \
  --topic "Implement AI governance framework" \
  --outs brief,slides,chart
```

### Chat Operations
```bash
# Start a new conversation
python cli.py chat-new "Planning meeting notes"

# Send a message to a conversation
python cli.py chat-send CONV_ID "What are the key action items?"

# List all conversations
python cli.py chat-list

# Search conversation history
python cli.py chat-search "project timeline"

# Export conversation to file
python cli.py chat-export CONV_ID --format markdown
```

### Voice & Audio
```bash
# Transcribe audio file
python cli.py transcribe audio_file.mp3

# Batch transcribe multiple audio files
python cli.py transcribe-batch *.mp3 --output-dir transcripts/
```

### Integration Management
```bash
# Test all configured integrations
python cli.py test-integrations

# Push content to external services
python cli.py push-brief "Meeting Notes" "content.md" --tags "meeting,notes"

# Check integration status
python cli.py integration-status
```

### Maintenance
```bash
# Run nightly housekeeping tasks
python cli.py nightly
```

## 🎨 Modern Interface Guide

### ✨ **What Makes It Special**
Personal Factory's interface rivals premium AI services like ChatGPT Plus, Claude Pro, and Gemini Advanced - but it's **completely FREE**!

### 🏠 **Modern Dashboard**
- **🎯 Quick Access Cards**: One-click access to Chat, Create, Research, and Tools
- **🌙 Professional Themes**: Dark/light mode with custom color schemes and smooth transitions
- **📱 Responsive Design**: Perfect experience on desktop, tablet, and mobile
- **⚡ Lightning Speed**: Instant loading with intelligent fallbacks for zero downtime

### 💬 **Premium Chat Experience**
- **🤖 ChatGPT-Style Interface**: Professional message bubbles with user/assistant avatars
- **📝 Smart Input**: Auto-resizing textarea with Enter-to-send (Shift+Enter for new line)
- **🎤 Voice Input**: Built-in microphone with Whisper transcription
- **💫 Live Animations**: Smooth typing indicators and message transitions
- **📚 Conversation Memory**: Persistent chat history with intelligent context management
- **🎯 Mode Switching**: Seamless switching between Chat, Create, and Research modes

### 🌍 Web Ask Tab
- **Query**: Enter your research question
- **Settings**: Configure search parameters (max results, pages, domains)
- **Persist**: Optionally save best results to main knowledge base
- **Output**: Structured answer with clickable source citations

### 🎛️ Composer Tab
- **Inputs**: Topic, scripture, notes, target duration
- **Voice Input**: Microphone support for content input
- **Outputs**: Select any combination:
  - Brief (PDF document)
  - Slides (PowerPoint presentation)
  - Sheet (Excel spreadsheet)
  - Chart (PNG visualization)
  - Podcast (MP3 audio)
  - Zip (Bundle of all outputs)

### 📥 Ingest Tab
- **Multi-file Upload**: Drag and drop PDFs, text files, markdown
- **Batch URLs**: Paste multiple URLs (one per line)
- **Audio Processing**: Upload audio files for automatic transcription
- **Collections**: Organize content into named collections
- **Tags**: Add comma-separated tags for better organization

### 🧰 Packs Tab
Available content packs:
- **ResearchPack**: Comprehensive research reports
- **DevotionalPack**: Spiritual content generation
- **TranscriptPack**: Meeting/audio transcript processing
- **StrategyPack**: Strategic planning with roadmaps

### 📦 Artifacts Tab
- **Gallery View**: Thumbnails and previews for generated content
- **Actions**: Download, duplicate, delete, open folder
- **Auto-Push**: Sync artifacts to external services
- **Filters**: Browse by type, date, or search

### ⚙️ Settings Tab
- **Feature Toggles**: Enable/disable Canva integration, TTS
- **Safety Mode**: Configure content filtering level
- **Domain Controls**: Allow/block specific websites for web search
- **Integration Setup**: Configure Notion, Google Docs, and Obsidian connections

## Advanced Features

### Hybrid Retrieval System
The system uses a three-stage retrieval approach:
1. **Dense Search**: Vector similarity using sentence-transformers
2. **Sparse Search**: BM25 lexical matching for keyword relevance
3. **Neural Reranking**: Cross-encoder model for final ranking

### Smart Caching
- Automatically caches LLM responses to reduce API costs
- Content-aware cache keys based on query + retrieved documents
- Configurable TTL and cleanup policies

### Audio Generation
Multiple fallback layers for podcast creation:
1. **Piper TTS**: High-quality neural text-to-speech (if installed)
2. **pyttsx3**: System TTS fallback
3. **Placeholder Audio**: Generated sine wave tones with metadata
4. **Text Sidecar**: Plain text file if all audio methods fail

### Voice Processing
Whisper-powered speech recognition with:
1. **Local Processing**: faster-whisper for offline transcription
2. **Cloud API**: OpenAI Whisper API fallback
3. **Format Support**: WAV, MP3, M4A, AAC, OGG, WebM
4. **Language Detection**: Automatic language identification
5. **Quality Controls**: File size and duration limits

### External Integrations
Auto-push system for seamless content distribution:

#### Notion Integration
- **Setup**: Requires Notion API token and database ID
- **Features**: Automatic page creation with tags and metadata
- **Content Types**: Briefs, artifacts, and structured content
- **Organization**: Automatic tagging and categorization

#### Google Docs Integration  
- **Setup**: Service account credentials and folder ID
- **Features**: Document creation and folder organization
- **Permissions**: Automatic sharing and access control
- **Formats**: Rich text with formatting preservation

#### Obsidian Integration
- **Setup**: Local vault path configuration
- **Features**: Markdown file creation with frontmatter
- **Linking**: Automatic backlink creation
- **Organization**: Folder structure and tag management

### Preview Generation
- **PDFs**: First page as PNG image (requires Poppler)
- **Audio**: 5-second waveform visualization
- **Images**: Thumbnail generation
- **Presentations**: Text content preview
- **Spreadsheets**: First 10 rows preview

### Nightly Housekeeping
Automated maintenance tasks include:
- Re-indexing files in `/data` directory
- Refreshing cached web content
- Running quality evaluations (RAGAS-style)
- Cache cleanup and health monitoring
- Detailed logging and metrics collection

## Testing

Run the comprehensive test suite:

```bash
# Ensure API is running first
uvicorn app.main:app --reload

# Run tests in another terminal
pytest tests/test_smoke.py -v
```

Test coverage includes:
- Multi-file PDF ingestion
- Batch URL processing
- Web search functionality
- All-output composition
- Preview generation
- Error handling
- File safety checks

## Architecture

```
personal_factory/
├── app/                  # FastAPI application
├── agents/              # LLM agents and templates
├── artifacts/           # File management and previews
├── config/              # Settings and configuration
├── exports/             # Content generators (slides, charts, etc.)
├── ingest/              # Content loaders and chunking
├── ops/                 # Operational tools (nightly tasks)
├── rag/                 # Retrieval system (embeddings, cache, store)
├── ui/                  # Gradio web interface
├── web/                 # Web search and content extraction
├── tests/               # Test suites
├── data/                # Local documents (auto-indexed)
├── out/                 # Generated outputs and logs
└── cli.py               # Command-line interface
```

## API Endpoints

### Core Endpoints
- `GET /health` - System health check
- `POST /ask` - Query local knowledge base
- `POST /web_ask` - Web search + RAG
- `POST /ingest_files` - Upload multiple files
- `POST /ingest_batch` - Batch ingest URLs/text
- `POST /compose` - Generate content packages
- `POST /run_pack` - Execute content packs
- `GET /artifacts` - List generated artifacts
- `GET /settings` - Get system configuration

### Chat System
- `POST /chat/new` - Create new conversation
- `POST /chat/{conv_id}` - Send message to conversation
- `GET /chat/{conv_id}` - Get conversation history
- `GET /chat/list` - List all conversations
- `POST /chat/{conv_id}/title` - Update conversation title
- `POST /chat/{conv_id}/auto-title` - Auto-generate conversation title
- `DELETE /chat/{conv_id}` - Delete conversation
- `POST /chat/{conv_id}/pin` - Pin/unpin conversation
- `POST /chat/search` - Search conversation history
- `GET /chat/{conv_id}/suggestions` - Get suggested follow-up prompts

### Voice & Audio
- `POST /dictate` - Convert audio to text using Whisper
- `POST /ingest_audio` - Upload and transcribe audio files

### Integration & Automation
- `POST /auto_push/artifact` - Push artifact to external services
- `POST /auto_push/brief` - Push brief content to external services
- `GET /auto_push/status` - Get integration status
- `POST /auto_push/test` - Test all configured integrations

## Performance Tips

1. **Optimize Retrieval**: Use hybrid search for best relevance
2. **Batch Operations**: Upload multiple files at once
3. **Cache Utilization**: Let the system cache repeated queries
4. **Collection Organization**: Use collections to segment knowledge domains
5. **Preview Generation**: Enable for better artifact management

## Troubleshooting

### Common Issues

**TTS Not Working**: Install Piper or pyttsx3, or use placeholder audio
**PDF Previews Missing**: Install Poppler utilities
**Web Search Failing**: Check internet connection and domain restrictions
**Out of Disk Space**: Run nightly cleanup or manually clear `/out` directory

**Voice Input Not Working**: 
- Check microphone permissions in browser
- Verify faster-whisper installation: `pip install faster-whisper`
- For OpenAI API: Set `USE_OPENAI_WHISPER_API=true` and provide API key
- Supported formats: WAV, MP3, M4A, AAC, OGG, WebM

**Chat History Missing**: 
- Check database file permissions in `data/` directory
- Verify conversation ID format (should be UUID)
- Run database migration if upgrading versions

**Integration Failures**:
- **Notion**: Verify API token and database ID permissions
- **Google Docs**: Check service account credentials and folder access
- **Obsidian**: Ensure vault path is accessible and writable
- Test connections: `python cli.py test-integrations`

### Logs and Monitoring

- **Application Logs**: Check terminal output
- **Nightly Logs**: `out/logs/YYYY-MM-DD.log`
- **Evaluation Metrics**: `out/evals/YYYY-MM-DD.json`
- **Cache Statistics**: Available via `/settings` endpoint

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

---

## 🚀 Ready to Launch! (Copy & Paste)

```bash
# Terminal 1: Start Backend
cd personal_factory && source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload

# Terminal 2: Start Modern UI
cd personal_factory && source .venv/bin/activate  
python ui/app.py

# Optional: Test all systems
pytest tests/test_smoke.py -v
```

## 🎉 **What You Get**

✅ **Premium AI Interface** - ChatGPT/Claude quality UI, completely FREE
✅ **Lightning Fast** - Instant responses with intelligent fallbacks  
✅ **Beautiful Design** - Professional Inter font, dark/light themes, smooth animations
✅ **Voice Integration** - Built-in microphone with Whisper transcription
✅ **Mobile Responsive** - Perfect on all devices
✅ **Zero API Costs** - 100% local processing, no subscription fees
✅ **Complete Privacy** - Your data never leaves your machine

🚀 **Get Started**: Open the modern interface and experience premium AI without the premium price tag!

📖 **Need Help?** Check the troubleshooting section above or run `python cli.py --help` for command-line options.

---

## ⭐ **Why Choose Personal Factory?**

| Feature | Personal Factory | ChatGPT Plus | Claude Pro | Gemini Advanced |
|---------|------------------|--------------|------------|-----------------|
| **Cost** | 🆓 **$0/month** | $20/month | $20/month | $20/month |
| **Privacy** | ✅ **100% Local** | ❌ Cloud-based | ❌ Cloud-based | ❌ Cloud-based |
| **Interface** | ✅ **Modern & Fast** | ✅ Professional | ✅ Clean | ✅ Material Design |
| **Voice Input** | ✅ **Built-in Whisper** | ✅ Available | ✅ Available | ✅ Available |
| **Export Options** | ✅ **PDF/Word/HTML+** | ❌ Limited | ❌ Limited | ❌ Limited |
| **Customization** | ✅ **Fully Open** | ❌ No access | ❌ No access | ❌ No access |
| **Data Control** | ✅ **Your Machine** | ❌ OpenAI servers | ❌ Anthropic servers | ❌ Google servers |

**Personal Factory gives you the premium AI experience you want, with the privacy and cost control you need.** 🎯