#!/usr/bin/env python3
"""
Test Docker Sandbox Integration for OpenAPI Test Generator.

This script demonstrates:
1. Docker sandbox tool creation
2. Server generation from OpenAPI spec
3. Test execution in isolated container
"""

import asyncio
from seekcli.tools.docker_sandbox import DockerSandboxTool


async def test_docker_sandbox():
    """Test Docker sandbox with sample test and server."""

    # Sample Flask server
    server_code = """
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/hello', methods=['GET'])
def hello():
    return jsonify({"message": "Hello World!"}), 200

@app.route('/users', methods=['GET'])
def get_users():
    return jsonify([
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"}
    ]), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)
"""

    # Sample pytest test
    test_code = """
import pytest
import requests
import os

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

def test_hello_endpoint():
    '''Test the /hello endpoint'''
    response = requests.get(f"{BASE_URL}/hello")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["message"] == "Hello World!"

def test_users_endpoint():
    '''Test the /users endpoint'''
    response = requests.get(f"{BASE_URL}/users")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2
"""

    print("🐳 Docker Sandbox Integration Test")
    print("=" * 70)

    try:
        print("\n1. Initializing Docker sandbox tool...")
        sandbox = DockerSandboxTool()
        print("   ✅ Docker available and ready")

        print("\n2. Executing tests with server in Docker container...")
        result = await sandbox.execute(
            test_script=test_code,
            server_script=server_code,
            requirements="pytest>=7.0.0\nrequests>=2.28.0\nflask>=2.0.0\nflask-cors>=4.0.0\n",
            timeout=120,
        )

        print("\n3. Results:")
        print("-" * 70)

        if result.success:
            print("✅ TESTS PASSED!")
            print("\nOutput:")
            print(result.output)
        else:
            print("⚠️  TESTS FAILED OR ERRORS OCCURRED")
            print("\nOutput:")
            print(result.output)
            if result.error:
                print("\nError:")
                print(result.error)

        print("\n" + "=" * 70)
        print("✅ Docker sandbox test complete!")

    except RuntimeError as e:
        print(f"\n❌ Docker not available: {e}")
        print("\nPlease install Docker to use sandbox execution:")
        print("  - Linux: sudo apt-get install docker.io")
        print("  - Mac: Install Docker Desktop")
        print("  - Ensure Docker daemon is running")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")


if __name__ == "__main__":
    asyncio.run(test_docker_sandbox())
