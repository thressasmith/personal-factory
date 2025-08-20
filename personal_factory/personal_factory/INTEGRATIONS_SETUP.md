# Auto-Push Integrations Setup

Personal Factory can automatically push your generated artifacts to Notion, Google Docs, and Obsidian. Here's how to set up each integration:

## 🔧 General Setup

Add these variables to your `.env` file:

```bash
# Enable auto-push
AUTO_PUSH_ENABLED=true

# Choose targets (comma-separated): notion,gdocs,obsidian  
AUTO_PUSH_TARGETS=notion,gdocs,obsidian
```

## 📝 Notion Integration

### Prerequisites
- Notion account
- Notion workspace where you can create integrations

### Setup Steps

1. **Create a Notion Integration**
   - Go to https://www.notion.so/my-integrations
   - Click "New integration"
   - Name it "Personal Factory"
   - Select your workspace
   - Copy the "Internal Integration Token" (starts with `secret_`)

2. **Create a Database**
   - In Notion, create a new page
   - Add a database (table)
   - Add these properties:
     - `Name` (Title)
     - `Type` (Select: BRIEF, PDF, SLIDES, etc.)
     - `Created` (Date)
     - `Source` (Rich text)
     - `Query` (Rich text) 
     - `Tags` (Multi-select)

3. **Share Database with Integration**
   - Click "Share" on your database page
   - Click "Invite" and select your "Personal Factory" integration

4. **Get Database ID**
   - Copy the database URL
   - The ID is the long string between the last `/` and `?`
   - Example: `https://notion.so/workspace/1234567890abcdef?v=...`
   - Database ID: `1234567890abcdef`

5. **Configure Environment**
```bash
NOTION_TOKEN=secret_your_actual_token_here
NOTION_DATABASE_ID=your_actual_database_id_here
```

## 📄 Google Docs Integration

### Prerequisites
- Google Cloud Platform account
- Google Drive and Google Docs access

### Setup Steps

1. **Create Google Cloud Project**
   - Go to https://console.cloud.google.com/
   - Create a new project or select existing
   - Enable APIs: Google Docs API, Google Drive API

2. **Create Service Account**
   - Go to IAM & Admin > Service Accounts
   - Click "Create Service Account"
   - Name: "personal-factory"
   - Grant "Editor" role
   - Click "Done"

3. **Generate Credentials**
   - Click on your service account
   - Go to "Keys" tab
   - Click "Add Key" > "Create New Key"
   - Choose JSON format
   - Download the credentials file

4. **Create Target Folder (Optional)**
   - Create a folder in Google Drive where artifacts will be stored
   - Copy the folder ID from the URL: `https://drive.google.com/drive/folders/FOLDER_ID_HERE`

5. **Configure Environment**
```bash
GOOGLE_CREDENTIALS_PATH=/absolute/path/to/credentials.json
GOOGLE_FOLDER_ID=your_folder_id_here_optional
```

## 🗂️ Obsidian Integration

### Prerequisites
- Obsidian installed
- An existing vault

### Setup Steps

1. **Locate Vault Path**
   - Open Obsidian
   - Go to Settings > About
   - Note the "Vault path"

2. **Configure Environment**
```bash
OBSIDIAN_VAULT_PATH=/absolute/path/to/your/vault
```

3. **How it Works**
   - Personal Factory creates a "Personal Factory" folder in your vault
   - Subfolders: `Briefs/`, `Artifacts/`, `Attachments/`
   - Creates an index note: "Factory Index.md" to track all pushes
   - Supports markdown frontmatter with metadata

## 🧪 Testing Your Setup

1. **Check Status**
```bash
curl http://localhost:8000/integrations/status
```

2. **Test All Integrations**
```bash
curl -X POST http://localhost:8000/integrations/test
```

3. **Manual Push Test**
```bash
curl -X POST http://localhost:8000/integrations/push/brief \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Push",
    "content": "This is a test from Personal Factory",
    "tags": ["test", "setup"]
  }'
```

## 🔄 How Auto-Push Works

When you generate artifacts via `/compose` or `/omni`:

1. **Auto-Tagging**: Tags are generated from your query and output types
2. **Content Extraction**: Text content is extracted from PDFs, markdown files, etc.
3. **Parallel Push**: All configured integrations receive the content simultaneously
4. **Error Handling**: Individual failures don't block other integrations
5. **Results**: Push results are included in the API response

### Example Response
```json
{
  "ok": true,
  "artifacts": [...],
  "auto_push": {
    "success": true,
    "targets_pushed": 2,
    "total_targets": 3,
    "results": {
      "notion": {
        "success": true,
        "notion_url": "https://notion.so/...",
        "duration_ms": 1250
      },
      "obsidian": {
        "success": true,
        "vault_path": "/vault/Personal Factory/Artifacts/...",
        "duration_ms": 45
      },
      "gdocs": {
        "success": false,
        "error": "API quota exceeded"
      }
    }
  }
}
```

## 🔒 Security Notes

- **Notion**: Integration tokens are scoped to specific databases
- **Google**: Service account has limited permissions, store credentials securely
- **Obsidian**: Local file system access only
- **Environment**: Never commit `.env` files to version control

## 🚨 Troubleshooting

### Notion Issues
- **403 Forbidden**: Database not shared with integration
- **404 Not Found**: Wrong database ID
- **401 Unauthorized**: Invalid token

### Google Docs Issues
- **Credentials Error**: Check file path and JSON validity
- **API Disabled**: Enable Google Docs/Drive APIs in console
- **Quota Exceeded**: Check API limits in console

### Obsidian Issues
- **Path Not Found**: Ensure vault path is absolute and accessible
- **Permission Denied**: Check file system permissions
- **Vault Locked**: Close and reopen Obsidian if files don't appear

Happy integrating! 🚀
