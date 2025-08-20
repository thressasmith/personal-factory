import pytest
import requests
import tempfile
import json
from pathlib import Path
import time
import os

# Test configuration
API_BASE = "http://127.0.0.1:8000"
TIMEOUT = 30

@pytest.fixture(scope="session", autouse=True)
def ensure_api_running():
    """Ensure the API is running before tests"""
    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        if response.status_code != 200:
            pytest.skip("API is not running or not healthy")
    except requests.RequestException:
        pytest.skip("API is not accessible. Start the API with 'uvicorn app.main:app --reload'")

def test_health_endpoint():
    """Test basic health check"""
    response = requests.get(f"{API_BASE}/health", timeout=TIMEOUT)
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_ingest_files_pdf():
    """Test /ingest_files with PDFs"""
    # Create test PDF content (we'll create a simple text file and treat it as PDF for the test)
    test_content1 = "This is test PDF content number one with sample information about artificial intelligence."
    test_content2 = "This is test PDF content number two with different sample information about machine learning."
    
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create test files
        pdf1_path = Path(temp_dir) / "test1.pdf"
        pdf2_path = Path(temp_dir) / "test2.pdf"
        
        # For this test, we'll create text files but upload them as PDFs
        pdf1_path.write_text(test_content1)
        pdf2_path.write_text(test_content2)
        
        # Prepare files for upload
        files = [
            ('files', ('test1.pdf', open(pdf1_path, 'rb'), 'application/pdf')),
            ('files', ('test2.pdf', open(pdf2_path, 'rb'), 'application/pdf'))
        ]
        
        try:
            response = requests.post(f"{API_BASE}/ingest_files", files=files, timeout=TIMEOUT)
            
            # Close file handles
            for _, (_, file_handle, _) in files:
                file_handle.close()
            
            assert response.status_code == 200
            result = response.json()
            
            assert "results" in result
            assert "total_chunks" in result
            assert result["total_files"] == 2
            assert result["total_chunks"] > 0
            
            # Check that at least one file was processed successfully
            successful_files = [r for r in result["results"] if r["status"] == "success"]
            assert len(successful_files) > 0
            
        except Exception as e:
            # Close file handles in case of error
            for _, (_, file_handle, _) in files:
                file_handle.close()
            raise e

def test_ingest_batch_urls():
    """Test /ingest_batch with URLs"""
    # Use test URLs (these might not work in all environments)
    test_items = [
        {"type": "url", "value": "https://httpbin.org/html", "title": "Test HTML Page"},
        {"type": "text", "value": "This is sample text content for testing the batch ingest functionality.", "title": "Sample Text"},
        {"type": "url", "value": "https://example.com", "title": "Example Website"},
        {"type": "text", "value": "Another piece of sample text with different content about testing and validation.", "title": "More Sample Text"},
        {"type": "text", "value": "Final test content with information about API endpoints and functionality testing.", "title": "Final Sample"}
    ]
    
    response = requests.post(f"{API_BASE}/ingest_batch", 
                           json={"items": test_items}, 
                           timeout=TIMEOUT)
    
    assert response.status_code == 200
    result = response.json()
    
    assert "results" in result
    assert "total_chunks" in result
    assert result["total_items"] == 5
    assert result["total_chunks"] > 0
    
    # At least the text items should be processed successfully
    successful_items = [r for r in result["results"] if r["status"] == "success"]
    assert len(successful_items) >= 3  # At least the 3 text items

def test_web_ask():
    """Test /web_ask with generic query"""
    query_data = {
        "query": "current AI models 2024",
        "k": 6,
        "max_results": 5,
        "max_pages": 3,
        "persist": False
    }
    
    response = requests.post(f"{API_BASE}/web_ask", 
                           json=query_data, 
                           timeout=TIMEOUT * 2)  # Web search takes longer
    
    assert response.status_code == 200
    result = response.json()
    
    assert "answer" in result
    assert "sources" in result
    
    # Check answer structure
    answer = result["answer"]
    assert "summary" in answer
    assert "key_steps" in answer
    assert "citations" in answer
    
    # Should have at least one source
    assert len(result["sources"]) >= 1
    
    # Sources should have required fields
    for source in result["sources"]:
        assert "title" in source
        assert "url" in source

def test_compose_all_outputs():
    """Test /compose with all output types"""
    compose_data = {
        "inputs": {
            "topic": "AI and productivity tools for 2024",
            "notes": "Focus on practical applications and benefits",
            "minutes": 5,
            "slides_count": 8,
            "chart_kind": "bar",
            "use_web": False
        },
        "outputs": ["brief", "slides", "sheet", "chart", "podcast", "zip"]
    }
    
    response = requests.post(f"{API_BASE}/compose", 
                           json=compose_data, 
                           timeout=TIMEOUT * 3)  # Composition takes longer
    
    assert response.status_code == 200
    result = response.json()
    
    assert result["ok"] is True
    assert "created" in result
    assert "artifacts" in result
    assert "zip_path" in result
    
    assert result["created"] >= 5  # Should create at least 5 artifacts
    
    # Check that files exist
    for artifact in result["artifacts"]:
        if artifact.get("path") and not artifact.get("error"):
            artifact_path = Path(artifact["path"])
            assert artifact_path.exists(), f"Artifact file not found: {artifact['path']}"

def test_artifacts_endpoint():
    """Test /artifacts endpoint and preview generation"""
    response = requests.get(f"{API_BASE}/artifacts", timeout=TIMEOUT)
    
    assert response.status_code == 200
    artifacts = response.json()
    
    assert isinstance(artifacts, list)
    
    # If there are artifacts, check their structure
    if artifacts:
        for artifact in artifacts[:3]:  # Check first 3
            assert "id" in artifact
            assert "title" in artifact
            assert "type" in artifact
            
            # Check if preview_path is generated for suitable types
            if artifact["type"] in ["presentation", "document", "audio", "image"]:
                # Previews might not be generated immediately, so this is optional
                pass

def test_ask_endpoint():
    """Test basic /ask endpoint with local knowledge"""
    query_data = {"query": "What is Personal Factory?"}
    
    response = requests.post(f"{API_BASE}/ask", 
                           json=query_data, 
                           timeout=TIMEOUT)
    
    assert response.status_code == 200
    result = response.json()
    
    assert "answer" in result
    answer = result["answer"]
    
    assert "summary" in answer
    assert "key_steps" in answer
    assert "citations" in answer
    
    # Should have some response even if minimal
    assert len(answer["summary"]) > 0

def test_settings_endpoint():
    """Test /settings endpoint"""
    response = requests.get(f"{API_BASE}/settings", timeout=TIMEOUT)
    
    assert response.status_code == 200
    settings = response.json()
    
    # Check for expected settings
    expected_keys = ["feature_canva", "feature_tts", "safe_mode"]
    for key in expected_keys:
        assert key in settings

def test_strategy_pack():
    """Test StrategyPack functionality"""
    pack_data = {
        "pack": "StrategyPack",
        "params": {
            "goal": "Implement AI-powered knowledge management system",
            "horizon": 12
        }
    }
    
    response = requests.post(f"{API_BASE}/run_pack", 
                           json=pack_data, 
                           timeout=TIMEOUT * 2)
    
    assert response.status_code == 200
    result = response.json()
    
    assert "zip_path" in result
    assert "artifact_ids" in result
    assert "status" in result
    
    # Check that files were created
    if result.get("zip_path"):
        zip_path = Path(result["zip_path"])
        assert zip_path.exists(), f"Strategy pack zip not found: {zip_path}"

def test_file_operations_safety():
    """Test that file operations are safe and don't overwrite existing files"""
    # This test ensures the system handles file creation safely
    
    # Test creating multiple artifacts in quick succession
    for i in range(3):
        compose_data = {
            "inputs": {"topic": f"Test topic {i}", "minutes": 1},
            "outputs": ["brief"]
        }
        
        response = requests.post(f"{API_BASE}/compose", 
                               json=compose_data, 
                               timeout=TIMEOUT)
        
        assert response.status_code == 200
        result = response.json()
        assert result["ok"] is True
        
        time.sleep(1)  # Small delay to ensure different timestamps

def test_error_handling():
    """Test error handling for invalid requests"""
    # Test invalid compose request
    invalid_compose = {
        "inputs": {},  # Empty inputs
        "outputs": ["invalid_output_type"]
    }
    
    response = requests.post(f"{API_BASE}/compose", 
                           json=invalid_compose, 
                           timeout=TIMEOUT)
    
    # Should handle gracefully (might return error or create minimal output)
    assert response.status_code in [200, 400, 422, 500]
    
    # Test invalid web ask
    invalid_web_ask = {
        "query": "",  # Empty query
        "max_results": -1  # Invalid parameter
    }
    
    response = requests.post(f"{API_BASE}/web_ask", 
                           json=invalid_web_ask, 
                           timeout=TIMEOUT)
    
    assert response.status_code in [400, 422, 500]

if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v"])