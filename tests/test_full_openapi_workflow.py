#!/usr/bin/env python3
"""
Test the full OpenAPI test generator workflow with Docker execution.
"""

import asyncio
import sys
import os

# Ensure Docker path is set
os.environ["PATH"] = "/usr/bin:" + os.environ["PATH"]

from seekcli.agents.openapi_test_generator import OpenAPITestGeneratorAgent


async def test_full_workflow():
    """Test the complete OpenAPI test generation and execution workflow."""

    print("🧪 Full OpenAPI Test Generator Workflow Test")
    print("=" * 70)

    # Create agent
    agent = OpenAPITestGeneratorAgent()
    print("\n✓ OpenAPI Test Generator Agent initialized")

    # Simulate user input with file reference
    user_input = "generate tests for ./test_sample_api.yaml"
    print(f"\n📝 User input: {user_input}")

    print("\n🔄 Processing request (this may take a minute)...")
    print("-" * 70)

    # Process the request
    test_code = None
    server_code = None
    metadata = {}

    try:
        async for chunk in agent.process(user_input):
            # Print chunk type and first 100 chars of content
            content_preview = (
                chunk.content[:100] if len(chunk.content) > 100 else chunk.content
            )
            print(f"[{chunk.chunk_type}] {content_preview}...")

            # Capture the save_prompt metadata
            if chunk.chunk_type == "save_prompt":
                test_code = chunk.metadata.get("content", "")
                server_code = chunk.metadata.get("server_content", "")
                metadata = chunk.metadata
                print(f"\n✓ Tests generated ({len(test_code)} bytes)")
                print(f"✓ Server generated ({len(server_code)} bytes)")

    except Exception as e:
        print(f"\n❌ Error during generation: {e}")
        return False

    if not test_code or not server_code:
        print("\n❌ Failed to generate tests or server")
        return False

    print("\n" + "=" * 70)
    print("✓ Test and server generation complete!")

    # Now test execution in Docker
    print("\n🐳 Testing Docker execution...")
    print("-" * 70)

    try:
        async for chunk in agent.execute_tests_in_sandbox(
            test_code=test_code,
            server_code=server_code,
        ):
            print(f"[{chunk.chunk_type}] {chunk.content[:200]}...")

        print("\n" + "=" * 70)
        print("🎉 Full workflow test PASSED!")
        return True

    except Exception as e:
        print(f"\n❌ Error during execution: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    result = asyncio.run(test_full_workflow())
    sys.exit(0 if result else 1)
