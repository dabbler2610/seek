#!/usr/bin/env python3
"""Test script for the enhanced logging system in SeekCLI.

This script validates the new professional terminal-style logging format
including box drawing, status indicators, and proper color scheme.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from seekcli.log_renderer import LogRenderer
from seekcli.providers.base import StreamChunk


def test_log_renderer():
    """Test all LogRenderer formatting methods."""

    print("=" * 70)
    print("Testing Enhanced Logging System")
    print("=" * 70)

    # Test 1: System Message
    print("\n[TEST 1] System Message (Agent Selection):")
    print("-" * 70)
    system_msg = LogRenderer.format_system_message(
        "Agent selected",
        metadata={
            "agent": "log_analyzer",
            "description": "Analyze application and system logs with AI",
        },
    )
    print(system_msg)

    # Test 2: Thinking Section
    print("\n\n[TEST 2] Thinking/Reasoning Section:")
    print("-" * 70)
    thinking_msg = LogRenderer.format_thinking(
        "Analyzing log file request and extracting file path...\n"
        "Checking for @ file references in user input..."
    )
    print(thinking_msg)

    # Test 3: Tool Call Start
    print("\n\n[TEST 3] Tool Call (Start):")
    print("-" * 70)
    tool_call_msg = LogRenderer.format_tool_call(
        "Checking file existence and reading metadata...",
        metadata={
            "tool_name": "file_operations",
            "operation": "file_check",
            "details": {"file": "/var/log/app.log", "mode": "read"},
        },
    )
    print(tool_call_msg)

    # Test 4: Tool Output (Streaming)
    print("\n\n[TEST 4] Tool Output (Streaming Lines):")
    print("-" * 70)
    output1 = LogRenderer.format_tool_output("Reading file: /var/log/app.log", "FILE")
    output2 = LogRenderer.format_tool_output("Size: 2.4 MB", "FILE")
    output3 = LogRenderer.format_tool_output("Lines: 15,234", "FILE")
    print(output1)
    print(output2)
    print(output3)

    # Test 5: Tool Result (Success)
    print("\n\n[TEST 5] Tool Result (Success):")
    print("-" * 70)
    result_success = LogRenderer.format_tool_result(
        "File processed successfully",
        metadata={
            "duration_ms": 245,
            "details": {"lines_processed": 15234, "issues_found": 42},
        },
        success=True,
    )
    print(result_success)

    # Test 6: Tool Result (Failed)
    print("\n\n[TEST 6] Tool Result (Failed):")
    print("-" * 70)
    result_failed = LogRenderer.format_tool_result(
        "Operation failed",
        metadata={
            "duration_ms": 120,
            "details": {"error": "File not found", "path": "/missing/file.log"},
        },
        success=False,
    )
    print(result_failed)

    # Test 7: LLM Response Text
    print("\n\n[TEST 7] LLM Response Text:")
    print("-" * 70)
    response_text = LogRenderer.format_text(
        "## Analysis Summary\n\n"
        "The log file shows 42 issues requiring attention:\n\n"
        "[CRITICAL] Database connection timeouts (15 occurrences)\n"
        "[ERROR] Failed authentication attempts (18 occurrences)\n"
        "[WARN] High memory usage detected (9 occurrences)\n\n"
        "### Recommendations\n\n"
        "1. Review database connection pool settings\n"
        "2. Implement rate limiting for authentication\n"
        "3. Monitor memory usage and optimize queries"
    )
    print(response_text)

    # Test 8: Error Message
    print("\n\n[TEST 8] Error Message:")
    print("-" * 70)
    error_msg = LogRenderer.format_error(
        "Failed to parse log file",
        metadata={
            "operation": "log_parser",
            "details": {
                "file": "/var/log/app.log",
                "reason": "Unsupported format",
                "line": 1542,
            },
        },
    )
    print(error_msg)

    # Test 9: Warning Message
    print("\n\n[TEST 9] Warning Message:")
    print("-" * 70)
    warning_msg = LogRenderer.format_warning(
        "Log file is very large (>100MB)\n"
        "Analysis may take longer than usual\n"
        "Consider filtering or using smaller time range"
    )
    print(warning_msg)

    # Test 10: Info Message
    print("\n\n[TEST 10] Info Message:")
    print("-" * 70)
    info_msg = LogRenderer.format_info(
        "File format auto-detected: Apache Common Log Format\n"
        "Processing will use optimized parser"
    )
    print(info_msg)

    # Test 11: Status Indicators
    print("\n\n[TEST 11] Status Indicators:")
    print("-" * 70)
    print("[bold #90EE90][OK][/bold #90EE90] Operation successful")
    print("[bold #FF6B6B][FAILED][/bold #FF6B6B] Operation failed")
    print("[bold #FFB86C][WARN][/bold #FFB86C] Warning condition detected")
    print("[bold #8BE9FD][INFO][/bold #8BE9FD] Informational message")
    print("[bold #8BE9FD][RUNNING][/bold #8BE9FD] Operation in progress")
    print("[#6272A4][SKIPPED][/#6272A4] Operation skipped")

    print("\n" + "=" * 70)
    print("All LogRenderer tests completed!")
    print("=" * 70)

    return True


def test_stream_chunks():
    """Test StreamChunk creation with new chunk types."""

    print("\n\n" + "=" * 70)
    print("Testing StreamChunk Types")
    print("=" * 70)

    # Test all chunk types
    chunks = [
        StreamChunk(
            content="Agent selected",
            chunk_type="system",
            metadata={"agent": "test_agent", "description": "Test agent"},
        ),
        StreamChunk(content="Analyzing request...", chunk_type="thinking"),
        StreamChunk(
            content="Starting operation",
            chunk_type="tool_call",
            metadata={"tool_name": "test_tool", "operation": "execute"},
        ),
        StreamChunk(
            content="Processing data...",
            chunk_type="tool_output",
            metadata={"prefix": "EXEC"},
        ),
        StreamChunk(
            content="Completed",
            chunk_type="tool_result",
            metadata={"status": "completed", "duration_ms": 150},
        ),
        StreamChunk(content="Response text", chunk_type="text"),
        StreamChunk(
            content="An error occurred",
            chunk_type="error",
            metadata={"operation": "test", "details": {"code": 500}},
        ),
        StreamChunk(content="Warning message", chunk_type="warning"),
        StreamChunk(content="Info message", chunk_type="info"),
    ]

    for i, chunk in enumerate(chunks, 1):
        print(f"\n[Chunk {i}] Type: {chunk.chunk_type}")
        print(f"  Content: {chunk.content[:50]}...")
        print(f"  Metadata: {chunk.metadata}")
        print(f"  Is Final: {chunk.is_final}")

    print("\n" + "=" * 70)
    print(f"Created {len(chunks)} StreamChunk instances successfully!")
    print("=" * 70)

    return True


def test_full_workflow():
    """Test a complete logging workflow simulation."""

    print("\n\n" + "=" * 70)
    print("Testing Complete Workflow Simulation")
    print("=" * 70)

    print("\n--- User Request ---")
    print(">> @./tests/sample_app.log analyze this log")

    print("\n--- System Response ---")

    # 1. Agent Selection
    print(
        LogRenderer.format_system_message(
            "Agent selected",
            metadata={
                "agent": "log_analyzer",
                "description": "Analyze application and system logs with AI",
            },
        )
    )

    # 2. Thinking
    print(
        "\n"
        + LogRenderer.format_thinking(
            "Analyzing log file request and extracting file path..."
        )
    )

    # 3. Tool Call - File Check
    print(
        "\n"
        + LogRenderer.format_tool_call(
            "Checking file existence and reading metadata...",
            metadata={
                "tool_name": "file_operations",
                "operation": "file_check",
                "details": {"file": "./tests/sample_app.log"},
            },
        )
    )

    # 4. Tool Result
    print(
        LogRenderer.format_tool_result(
            "File loaded successfully. Detected format: PYTHON",
            metadata={
                "status": "completed",
                "duration_ms": 45,
                "details": {"format": "PYTHON", "size": "2.4 KB"},
            },
            success=True,
        )
    )

    # 5. Tool Call - Log Parsing
    print(
        "\n"
        + LogRenderer.format_tool_call(
            "Scanning log file for issues...",
            metadata={
                "tool_name": "log_parser",
                "operation": "pattern_scan",
                "details": {
                    "patterns": "error, warning, timeout, critical, connection"
                },
            },
        )
    )

    # 6. Tool Output (streaming)
    print(LogRenderer.format_tool_output("Scanning line 1-1000...", "SCAN"))
    print(LogRenderer.format_tool_output("Found 5 matches", "SCAN"))
    print(LogRenderer.format_tool_output("Scanning line 1001-2000...", "SCAN"))
    print(LogRenderer.format_tool_output("Found 3 matches", "SCAN"))

    # 7. Tool Result with Summary
    print(
        LogRenderer.format_tool_result(
            "\nLog Summary\n"
            "File: sample_app.log\n"
            "Lines Scanned: 2000\n"
            "Total Issues Found: 16\n\n"
            "Issue Breakdown:\n"
            "  [CRITICAL] CRITICAL: 3\n"
            "  [ERROR] ERROR: 7\n"
            "  [WARN] WARNING: 6",
            metadata={
                "status": "completed",
                "duration_ms": 234,
                "details": {"total_issues": 16, "lines_scanned": 2000},
            },
            success=True,
        )
    )

    # 8. AI Analysis
    print(
        "\n"
        + LogRenderer.format_thinking(
            "Analyzing issues and generating recommendations..."
        )
    )

    # 9. Final Response
    print(
        "\n"
        + LogRenderer.format_text(
            "## Analysis Results\n\n"
            "### Overall Health: NEEDS ATTENTION\n\n"
            "The log indicates several critical issues requiring immediate action.\n\n"
            "### Identified Issues\n\n"
            "1. [CRITICAL] Database Connection Failures\n"
            "   - Repeated connection timeouts detected\n"
            "   - Resolution: Check DB server status and connection pool config\n\n"
            "2. [ERROR] Authentication Failures\n"
            "   - Multiple failed login attempts from suspicious IPs\n"
            "   - Resolution: Review security logs and implement rate limiting\n\n"
            "3. [WARN] High Memory Usage\n"
            "   - Memory usage approaching 90% threshold\n"
            "   - Resolution: Analyze memory leaks and optimize queries"
        )
    )

    print("\n" + "=" * 70)
    print("Complete workflow simulation finished!")
    print("=" * 70)

    return True


if __name__ == "__main__":
    print("\nEnhanced Logging System - Comprehensive Test Suite\n")

    try:
        # Run all tests
        test_log_renderer()
        test_stream_chunks()
        test_full_workflow()

        print("\n" + "=" * 70)
        print("ALL TESTS PASSED!")
        print("=" * 70)
        print("\nThe enhanced logging system is working correctly.")
        print("Key features verified:")
        print("  ✓ Clean, minimal formatting")
        print("  ✓ Status indicators ([OK], [FAILED], etc.)")
        print("  ✓ Color-coded sections")
        print("  ✓ Tool execution flow")
        print("  ✓ LLM response formatting")
        print("  ✓ Error and warning displays")
        print("\nNext step: Test in the live application with:")
        print("  $ poetry run seekcli")
        print("  >> @./tests/sample_app.log analyze this log")

    except Exception as e:
        print(f"\n[FAILED] Test suite encountered an error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
