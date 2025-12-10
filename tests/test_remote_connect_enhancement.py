"""Test remote connect agent enhancements with LLM command generation."""

import asyncio
from seekcli.agents.remote_connect import RemoteConnectAgent
from seekcli.providers.base import StreamChunk


async def test_command_generation():
    """Test that the agent generates commands from natural language."""
    agent = RemoteConnectAgent()

    # Test with natural language command request
    user_input = "connect remote machine 192.168.1.100 user testuser and passwd testpass list me files in the directory /home"

    print("Testing remote connect agent with natural language command...")
    print(f"Input: {user_input}\n")

    chunks = []
    async for chunk in agent.process(user_input):
        chunks.append(chunk)
        print(f"[{chunk.chunk_type}] {chunk.content[:100] if chunk.content else ''}")

        if chunk.chunk_type == "command_prompt":
            print("\n✓ Command prompt received!")
            print(f"  Command: {chunk.metadata.get('command', '')}")
            print(f"  Host: {chunk.metadata.get('host', '')}")
            print(f"  Username: {chunk.metadata.get('username', '')}")
            print(f"  Is Dangerous: {chunk.metadata.get('is_dangerous', False)}")
            break

    # Verify command_prompt was received
    command_prompts = [c for c in chunks if c.chunk_type == "command_prompt"]
    assert len(command_prompts) > 0, "Should receive command_prompt chunk"

    cmd_metadata = command_prompts[0].metadata
    assert cmd_metadata.get("command"), "Should have generated command"
    assert cmd_metadata.get("host") == "192.168.1.100", "Should extract correct host"
    assert cmd_metadata.get("username") == "testuser", "Should extract correct username"

    print("\n✓ All assertions passed!")
    print(f"\nGenerated command: {cmd_metadata.get('command')}")


async def test_dangerous_command_detection():
    """Test that dangerous commands are flagged."""
    agent = RemoteConnectAgent()

    # Test with a potentially dangerous request
    user_input = "connect to 10.0.0.1 as admin password secret123 and remove all files recursively"

    print("\nTesting dangerous command detection...")
    print(f"Input: {user_input}\n")

    async for chunk in agent.process(user_input):
        print(f"[{chunk.chunk_type}] {chunk.content[:100] if chunk.content else ''}")

        if chunk.chunk_type == "command_prompt":
            print("\n✓ Command prompt received!")
            print(f"  Command: {chunk.metadata.get('command', '')}")
            print(f"  Is Dangerous: {chunk.metadata.get('is_dangerous', False)}")

            # This should ideally detect dangerous patterns
            command = chunk.metadata.get("command", "")
            is_dangerous = chunk.metadata.get("is_dangerous", False)

            if "rm -rf" in command:
                print("  ⚠️  WARNING: Dangerous command detected!")
                assert is_dangerous, "Dangerous command should be flagged"

            break

    print("\n✓ Dangerous command detection test completed!")


async def test_simple_connection():
    """Test simple connection without command."""
    agent = RemoteConnectAgent()

    user_input = "connect to 192.168.1.50 as ubuntu password mypass"

    print("\nTesting simple connection (no command)...")
    print(f"Input: {user_input}\n")

    has_connection_test = False
    async for chunk in agent.process(user_input):
        print(f"[{chunk.chunk_type}] {chunk.content[:100] if chunk.content else ''}")

        if (
            chunk.chunk_type == "tool_call"
            and "Testing SSH connection" in chunk.content
        ):
            has_connection_test = True
            break

    # For simple connections, should test connection, not prompt for command
    assert has_connection_test, "Should test connection when no command intent"

    print("\n✓ Simple connection test passed!")


if __name__ == "__main__":
    print("=" * 80)
    print("Remote Connect Agent Enhancement Tests")
    print("=" * 80 + "\n")

    try:
        asyncio.run(test_command_generation())
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback

        traceback.print_exc()

    try:
        asyncio.run(test_dangerous_command_detection())
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback

        traceback.print_exc()

    try:
        asyncio.run(test_simple_connection())
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback

        traceback.print_exc()

    print("\n" + "=" * 80)
    print("Tests completed!")
    print("=" * 80)
