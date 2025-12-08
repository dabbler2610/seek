#!/usr/bin/env python3
"""Quick verification that Docker sandbox is working."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from seekcli.tools.docker_sandbox import DockerSandboxTool


async def test_docker_sandbox():
    """Test basic Docker sandbox functionality."""
    print("Testing Docker Sandbox...")
    print("-" * 60)

    # Initialize tool (this will check Docker availability)
    try:
        sandbox = DockerSandboxTool()
        print("✓ Docker sandbox initialized successfully")
        print(f"  Using Docker: {sandbox._docker_cmd}")
    except RuntimeError as e:
        print(f"✗ Docker sandbox initialization failed:")
        print(f"  {e}")
        return False

    # Create a simple test
    test_script = """
import requests

def test_example():
    assert 1 + 1 == 2
    print("Test passed!")

if __name__ == "__main__":
    test_example()
"""

    requirements = "requests==2.31.0\npytest==7.4.0"

    print("\n✓ Test script prepared")
    print("\nExecuting in Docker container...")
    print("-" * 60)

    # Execute the test
    result = await sandbox.execute(
        test_script=test_script, requirements=requirements, timeout=120
    )

    print("\nExecution Result:")
    print("-" * 60)
    print(f"Success: {result.success}")
    print(f"\nOutput:\n{result.output}")
    if result.error:
        print(f"\nError:\n{result.error}")

    return result.success


def main():
    """Run the test."""
    success = asyncio.run(test_docker_sandbox())

    print("\n" + "=" * 60)
    if success:
        print("✅ Docker sandbox is working correctly!")
    else:
        print("❌ Docker sandbox test failed")
    print("=" * 60)

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
