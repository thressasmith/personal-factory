#!/usr/bin/env python3
"""
Personal Factory Startup Script
Ensures all FREE services are ready and starts the application
"""
import subprocess
import time
import requests
import os
import sys
from pathlib import Path

def check_ollama():
    """Check if Ollama is running and has models"""
    try:
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            models = result.stdout.strip()
            if models and 'NAME' in models:
                print("✅ Ollama is running with models")
                return True
            else:
                print("⚠️  Ollama running but no models found")
                return "no_models"
        else:
            print("❌ Ollama not responding")
            return False
    except subprocess.TimeoutExpired:
        print("❌ Ollama check timed out")
        return False
    except FileNotFoundError:
        print("❌ Ollama not installed")
        return False

def start_ollama():
    """Start Ollama service"""
    try:
        print("🚀 Starting Ollama service...")
        subprocess.Popen(['ollama', 'serve'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(5)
        return check_ollama()
    except Exception as e:
        print(f"❌ Failed to start Ollama: {e}")
        return False

def pull_default_model():
    """Pull a small default model"""
    try:
        print("📥 Pulling default model (llama3.2:1b)...")
        result = subprocess.run(['ollama', 'pull', 'llama3.2:1b'], timeout=300)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print("⚠️  Model pull timed out, but may continue in background")
        return True
    except Exception as e:
        print(f"❌ Failed to pull model: {e}")
        return False

def check_python_dependencies():
    """Check if required Python packages are installed"""
    required_packages = [
        'flask', 'flask-cors', 'flask-socketio', 'faster-whisper',
        'ollama', 'reportlab', 'openpyxl', 'python-pptx', 'matplotlib'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ Missing packages: {', '.join(missing)}")
        print("Install with: pip install " + " ".join(missing))
        return False
    else:
        print("✅ All Python dependencies available")
        return True

def test_application_health():
    """Test if the application is healthy"""
    max_retries = 10
    ports_to_try = [3000, 8080, 8000]  # Try main.py port first, then startup expected port, then fastapi port
    
    for port in ports_to_try:
        print(f"🔍 Checking application on port {port}...")
        for i in range(max_retries):
            try:
                response = requests.get(f'http://localhost:{port}/api/health', timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    print(f"✅ Application healthy on port {port}: {data.get('status', 'unknown')}")
                    print(f"💰 Cost: {data.get('cost', 'FREE')}")
                    return port
            except requests.exceptions.RequestException:
                if i < max_retries - 1:
                    print(f"⏳ Waiting for application to start on port {port}... ({i+1}/{max_retries})")
                    time.sleep(1)
                else:
                    print(f"❌ Port {port} not responding")
                    break
    return False

def start_personal_factory():
    """Complete startup sequence"""
    print("=" * 60)
    print("🚀 PERSONAL FACTORY - FREE AI ASSISTANT STARTUP")
    print("=" * 60)
    print("✅ NO PAID APIS OR SERVICES")
    print("✅ COMPLETELY FREE AND LOCAL")
    print("✅ UNLIMITED USAGE - $0.00 COST")
    print("=" * 60)
    
    # Check Python dependencies
    if not check_python_dependencies():
        return False
    
    # Check/start Ollama
    ollama_status = check_ollama()
    if ollama_status == False:
        if not start_ollama():
            print("⚠️  Ollama unavailable - app will use mock models")
    elif ollama_status == "no_models":
        if not pull_default_model():
            print("⚠️  No models available - app will use mock responses")
    
    # Start the application
    print("🌐 Starting Personal Factory web application...")
    app_process = subprocess.Popen([
        sys.executable, 'main.py'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Wait a moment for startup
    time.sleep(3)
    
    # Test health
    active_port = test_application_health()
    if active_port:
        print("=" * 60)
        print("🎉 PERSONAL FACTORY READY!")
        print(f"🌐 Open: http://localhost:{active_port}")
        print("💻 All services: FREE")
        print("🤖 Models: LOCAL/FREE")
        print("📊 Export: FREE")
        print("🎤 Voice: FREE")
        print("=" * 60)
        
        # Keep the process running
        try:
            app_process.wait()
        except KeyboardInterrupt:
            print("\n🛑 Shutting down Personal Factory...")
            app_process.terminate()
            return True
    else:
        print("❌ Startup failed - check logs")
        app_process.terminate()
        return False

def quick_test():
    """Quick test of core functionality"""
    print("\n🧪 Running quick tests...")
    
    # Try to detect which port the app is running on
    ports_to_try = [3000, 8080, 8000]
    active_port = None
    
    for port in ports_to_try:
        try:
            response = requests.get(f"http://localhost:{port}/api/health", timeout=2)
            if response.status_code == 200:
                active_port = port
                print(f"🔍 Found application running on port {port}")
                break
        except:
            continue
    
    if not active_port:
        print("❌ No application found on common ports (3000, 8080, 8000)")
        return
    
    tests = [
        ("Health Check", f"http://localhost:{active_port}/api/health"),
        ("Models", f"http://localhost:{active_port}/api/tools"),
        ("Export Formats", f"http://localhost:{active_port}/api/export/formats")
    ]
    
    for test_name, url in tests:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                print(f"✅ {test_name}: OK")
            else:
                print(f"❌ {test_name}: {response.status_code}")
        except Exception as e:
            print(f"❌ {test_name}: {e}")

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        quick_test()
    else:
        start_personal_factory()
