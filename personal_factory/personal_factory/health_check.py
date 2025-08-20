#!/usr/bin/env python3
"""
Personal Factory Health Check
Comprehensive system verification for all FREE components
"""
import requests
import json
import time
from datetime import datetime

def test_health_endpoint():
    """Test the main health endpoint"""
    try:
        response = requests.get('http://localhost:8080/api/health', timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✅ Health endpoint responding")
            print(f"   Status: {data.get('status')}")
            print(f"   Cost: {data.get('cost')}")
            print(f"   Services: {len(data.get('services', {}))}")
            print(f"   Models: {data.get('models', {}).get('available', 0)}")
            return True
        else:
            print(f"❌ Health endpoint returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health endpoint failed: {e}")
        return False

def test_chat_endpoint():
    """Test the chat functionality"""
    try:
        response = requests.post('http://localhost:8080/api/chat', 
            json={'message': 'Hello, are you working?', 'model': 'auto'},
            timeout=30
        )
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print("✅ Chat endpoint working")
                print(f"   Model: {data.get('model')}")
                print(f"   Cost: {data.get('cost')}")
                print(f"   Response length: {len(data.get('response', ''))}")
                return True
            else:
                print(f"❌ Chat failed: {data.get('error')}")
                return False
        else:
            print(f"❌ Chat endpoint returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Chat endpoint failed: {e}")
        return False

def test_export_endpoint():
    """Test export functionality"""
    try:
        response = requests.get('http://localhost:8080/api/export/formats', timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✅ Export formats available")
            print(f"   Formats: {data.get('total_formats', 0)}")
            print(f"   Cost: {data.get('cost')}")
            return True
        else:
            print(f"❌ Export formats returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Export endpoint failed: {e}")
        return False

def test_tools_endpoint():
    """Test MCP tools"""
    try:
        response = requests.get('http://localhost:8080/api/tools', timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✅ Tools endpoint working")
            print(f"   Tools: {data.get('count', 0)}")
            print(f"   Cost: {data.get('cost')}")
            return True
        else:
            print(f"❌ Tools endpoint returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Tools endpoint failed: {e}")
        return False

def test_ui_serving():
    """Test UI serving"""
    try:
        response = requests.get('http://localhost:8080/', timeout=10)
        if response.status_code == 200:
            content = response.text
            if 'Personal Factory' in content and 'FREE' in content:
                print("✅ UI serving correctly")
                print(f"   Content length: {len(content)}")
                print("   Contains FREE branding: Yes")
                return True
            else:
                print("❌ UI content missing expected elements")
                return False
        else:
            print(f"❌ UI returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ UI serving failed: {e}")
        return False

def run_comprehensive_health_check():
    """Run all health checks"""
    print("🏥 PERSONAL FACTORY HEALTH CHECK")
    print("=" * 50)
    print(f"Time: {datetime.now().isoformat()}")
    print("Testing all FREE components...")
    print()
    
    tests = [
        ("Health API", test_health_endpoint),
        ("Chat API", test_chat_endpoint),
        ("Export API", test_export_endpoint),
        ("Tools API", test_tools_endpoint),
        ("UI Serving", test_ui_serving),
    ]
    
    results = {}
    for test_name, test_func in tests:
        print(f"🧪 Testing {test_name}...")
        results[test_name] = test_func()
        print()
    
    # Summary
    print("📊 HEALTH CHECK SUMMARY")
    print("=" * 30)
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    print()
    print(f"Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL SYSTEMS GO!")
        print("✅ Personal Factory is fully operational")
        print("💰 Cost: $0.00 (Everything is FREE)")
        print("🌐 Access: http://localhost:8080")
    else:
        print("⚠️  Some components need attention")
        print("Check the failed tests above")
    
    return passed == total

if __name__ == '__main__':
    import sys
    success = run_comprehensive_health_check()
    sys.exit(0 if success else 1)
