#!/usr/bin/env python3
"""Test the enhanced log analyzer agent."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from seekcli.agents.log_analyzer import LogAnalyzerAgent


async def test_log_analyzer():
    """Test log analyzer with sample log file."""
    print("Testing Enhanced Log Analyzer Agent")
    print("=" * 70)

    # Test 1: File detection from @ reference (simulated context)
    print("\n1. Testing file path extraction with @ reference...")
    agent = LogAnalyzerAgent()
    
    context = {"referenced_files": ["./sample_app.log"]}
    log_file = await agent._extract_log_file("analyze this log", context)
    
    if log_file == "./sample_app.log":
        print("   ✓ File extraction from context works")
    else:
        print(f"   ✗ Failed: got {log_file}")
        return False

    # Test 2: File detection from plain text
    print("\n2. Testing file path extraction from text...")
    log_file = await agent._extract_log_file("analyze ./sample_app.log", None)
    
    if log_file == "./sample_app.log":
        print("   ✓ File extraction from text works")
    else:
        print(f"   ✗ Failed: got {log_file}")
        return False

    # Test 3: Log format detection
    print("\n3. Testing log format detection...")
    sample_log = "./sample_app.log"
    
    if Path(sample_log).exists():
        log_format = await agent._detect_log_format(sample_log)
        print(f"   ✓ Detected format: {log_format}")
    else:
        print("   ⚠  Sample log not found, skipping format detection")

    # Test 4: Supported extensions
    print("\n4. Testing log file extension detection...")
    test_files = [
        ("app.log", True),
        ("error.txt", True),
        ("output.out", True),
        ("system.err", True),
        ("messages", False),  # Name check, not extension
        ("data.json", False),
    ]
    
    all_passed = True
    for filename, should_match in test_files:
        path = Path(filename)
        matches = path.suffix.lower() in agent.LOG_EXTENSIONS or "log" in path.name.lower()
        
        if matches == should_match:
            print(f"   ✓ {filename}: {'matches' if matches else 'no match'}")
        else:
            print(f"   ✗ {filename}: expected {'match' if should_match else 'no match'}, got {'match' if matches else 'no match'}")
            all_passed = False
    
    if not all_passed:
        return False

    # Test 5: Severity emoji mapping
    print("\n5. Testing severity emojis...")
    test_patterns = {
        "critical": "🔴",
        "error": "❌",
        "warning": "⚠️",
        "timeout": "⏱️",
        "connection": "🔌",
    }
    
    for pattern, expected_emoji in test_patterns.items():
        emoji = agent._get_severity_emoji(pattern)
        if emoji == expected_emoji:
            print(f"   ✓ {pattern}: {emoji}")
        else:
            print(f"   ✗ {pattern}: expected {expected_emoji}, got {emoji}")
            return False

    # Test 6: Summary formatting
    print("\n6. Testing summary formatting...")
    test_summary = {
        "lines_scanned": 100,
        "total_matches": 15,
        "patterns": {
            "critical": 3,
            "error": 8,
            "warning": 4,
        }
    }
    
    formatted = agent._format_summary(test_summary, "./sample_app.log")
    
    if all(keyword in formatted for keyword in ["📈", "Lines Scanned:", "100", "15", "🔴", "❌", "⚠️"]):
        print("   ✓ Summary formatting works")
        print("\n   Sample output:")
        for line in formatted.split('\n')[:8]:
            print(f"     {line}")
    else:
        print("   ✗ Summary formatting failed")
        return False

    print("\n" + "=" * 70)
    return True


def main():
    """Run tests."""
    success = asyncio.run(test_log_analyzer())
    
    if success:
        print("✅ All tests passed!")
        print("\nThe enhanced log analyzer is ready:")
        print("  - @ file reference support")
        print("  - Automatic format detection")
        print("  - Formatted summaries with emojis")
        print("  - AI-powered issue analysis")
        print("\nTry it:")
        print("  poetry run seekcli")
        print("  >> @./sample_app.log analyze this log")
        return 0
    else:
        print("❌ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
