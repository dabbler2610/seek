#!/usr/bin/env python3
"""
Comprehensive Test Suite for Docker Sandbox Feature
Runs all tests and generates a summary report.
"""

import asyncio
import sys
import os

# Ensure Docker path is set
os.environ["PATH"] = "/usr/bin:" + os.environ["PATH"]

from seekcli.tools.docker_sandbox import DockerSandboxTool


async def run_all_tests():
    """Run all Docker sandbox tests and report results."""

    print("\n" + "=" * 80)
    print(" " * 20 + "DOCKER SANDBOX COMPREHENSIVE TEST SUITE")
    print("=" * 80)

    results = []

    # Test 1: Docker Availability
    print("\n[TEST 1] Docker Availability Check")
    print("-" * 80)
    try:
        tool = DockerSandboxTool()
        print("✅ PASS: Docker is available and accessible")
        results.append(("Docker Availability", True, None))
    except Exception as e:
        print(f"❌ FAIL: {e}")
        results.append(("Docker Availability", False, str(e)))
        return results  # Can't continue without Docker

    # Test 2: Simple Container Execution
    print("\n[TEST 2] Simple Container Execution")
    print("-" * 80)
    try:
        simple_test = 'print("Hello from Docker!")'
        simple_server = """
from flask import Flask
app = Flask(__name__)
@app.route('/test')
def test():
    return "OK"
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
"""
        result = await tool.execute(
            test_script=simple_test, server_script=simple_server, timeout=60
        )
        if result.success:
            print(f"✅ PASS: Container executed successfully")
            print(f"   Output preview: {result.output[:100]}...")
            results.append(("Simple Container Execution", True, None))
        else:
            print(f"❌ FAIL: {result.error}")
            results.append(("Simple Container Execution", False, result.error))
    except Exception as e:
        print(f"❌ FAIL: {e}")
        results.append(("Simple Container Execution", False, str(e)))

    # Test 3: API Test with Server
    print("\n[TEST 3] API Test with Flask Server")
    print("-" * 80)
    try:
        api_test = """
import pytest
import requests

def test_api():
    response = requests.get("http://localhost:8000/api")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
"""
        api_server = """
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/api')
def api():
    return jsonify({"status": "ok", "message": "API working"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)
"""
        result = await tool.execute(
            test_script=api_test, server_script=api_server, timeout=90
        )
        if result.success and "1 passed" in result.output:
            print("✅ PASS: API test passed with Flask server")
            results.append(("API Test with Server", True, None))
        else:
            print(f"❌ FAIL: Test did not pass")
            print(f"   Output: {result.output[:200]}...")
            results.append(("API Test with Server", False, "Test did not pass"))
    except Exception as e:
        print(f"❌ FAIL: {e}")
        results.append(("API Test with Server", False, str(e)))

    # Test 4: Multiple Endpoints
    print("\n[TEST 4] Multiple Endpoints Test")
    print("-" * 80)
    try:
        multi_test = """
import pytest
import requests

def test_hello():
    response = requests.get("http://localhost:8000/hello")
    assert response.status_code == 200

def test_users():
    response = requests.get("http://localhost:8000/users")
    assert response.status_code == 200

def test_status():
    response = requests.get("http://localhost:8000/status")
    assert response.status_code == 200
"""
        multi_server = """
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/hello')
def hello():
    return jsonify({"message": "Hello!"})

@app.route('/users')
def users():
    return jsonify([{"id": 1}, {"id": 2}])

@app.route('/status')
def status():
    return jsonify({"status": "healthy"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)
"""
        result = await tool.execute(
            test_script=multi_test, server_script=multi_server, timeout=90
        )
        if result.success and "3 passed" in result.output:
            print("✅ PASS: All 3 endpoint tests passed")
            results.append(("Multiple Endpoints Test", True, None))
        else:
            print(f"⚠️  PARTIAL: Some tests may have failed")
            print(f"   Output: {result.output[:200]}...")
            results.append(
                ("Multiple Endpoints Test", result.success, result.error or "Partial")
            )
    except Exception as e:
        print(f"❌ FAIL: {e}")
        results.append(("Multiple Endpoints Test", False, str(e)))

    # Test 5: OpenAPI Agent Integration
    print("\n[TEST 5] OpenAPI Agent Integration")
    print("-" * 80)
    try:
        from seekcli.agents.openapi_test_generator import OpenAPITestGeneratorAgent

        agent = OpenAPITestGeneratorAgent()

        test_code = """
import requests
def test_integration():
    response = requests.get("http://localhost:8000/test")
    assert response.status_code == 200
"""
        server_code = """
from flask import Flask
from flask_cors import CORS
app = Flask(__name__)
CORS(app)
@app.route('/test')
def test():
    return "OK"
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
"""

        success_found = False
        async for chunk in agent.execute_tests_in_sandbox(test_code, server_code):
            if chunk.chunk_type == "tool_result" and "passed" in chunk.content.lower():
                success_found = True

        if success_found:
            print("✅ PASS: OpenAPI agent execution works")
            results.append(("OpenAPI Agent Integration", True, None))
        else:
            print("⚠️  WARNING: Could not verify test pass")
            results.append(("OpenAPI Agent Integration", False, "Could not verify"))
    except Exception as e:
        print(f"❌ FAIL: {e}")
        results.append(("OpenAPI Agent Integration", False, str(e)))

    return results


def print_summary(results):
    """Print test summary."""
    print("\n" + "=" * 80)
    print(" " * 30 + "TEST SUMMARY")
    print("=" * 80)

    passed = sum(1 for _, success, _ in results if success)
    total = len(results)

    print(f"\n{'Test Name':<40} {'Result':<15} {'Details'}")
    print("-" * 80)

    for name, success, error in results:
        status = "✅ PASS" if success else "❌ FAIL"
        details = "" if not error else f"{error[:30]}..."
        print(f"{name:<40} {status:<15} {details}")

    print("-" * 80)
    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Docker sandbox is fully functional!")
        return True
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    results = asyncio.run(run_all_tests())
    success = print_summary(results)
    sys.exit(0 if success else 1)
