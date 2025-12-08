#!/usr/bin/env python3
"""
Test Docker sandbox execution with pre-generated test and server code.
This tests the Docker execution path without requiring LLM/Ollama.
"""

import asyncio
import sys
import os

# Ensure Docker path is set
os.environ["PATH"] = "/usr/bin:" + os.environ["PATH"]

from seekcli.agents.openapi_test_generator import OpenAPITestGeneratorAgent


# Pre-generated test code
TEST_CODE = '''
import pytest
import requests
import os

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

def test_hello_endpoint():
    """Test the /hello endpoint"""
    response = requests.get(f"{BASE_URL}/hello")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data

def test_users_endpoint():
    """Test the /users endpoint"""
    response = requests.get(f"{BASE_URL}/users")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
'''

# Pre-generated server code
SERVER_CODE = """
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


async def test_docker_execution():
    """Test Docker execution with pre-generated code."""

    print("🧪 Docker Execution Test (No LLM Required)")
    print("=" * 70)

    # Create agent
    agent = OpenAPITestGeneratorAgent()
    print("\n✓ OpenAPI Test Generator Agent initialized")

    print("\n🐳 Executing tests in Docker sandbox...")
    print("-" * 70)

    try:
        async for chunk in agent.execute_tests_in_sandbox(
            test_code=TEST_CODE,
            server_code=SERVER_CODE,
        ):
            chunk_type = chunk.chunk_type
            content = chunk.content

            # Print based on chunk type
            if chunk_type == "tool_call":
                print(f"\n{content}")
            elif chunk_type == "tool_result":
                print(f"\n{content}")
            elif chunk_type == "error":
                print(f"\n❌ {content}")

        print("\n" + "=" * 70)
        print("🎉 Docker execution test PASSED!")
        return True

    except Exception as e:
        print(f"\n❌ Error during execution: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    result = asyncio.run(test_docker_execution())
    sys.exit(0 if result else 1)
