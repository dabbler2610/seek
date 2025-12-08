#!/usr/bin/env python3
"""Test the @ symbol detection logic for file picker."""

# Test cases: (text, should_trigger, description)
test_cases = [
    ("connect with user@example.com", False, "email address"),
    ("password is P@ssw0rd", False, "password with @"),
    ("username:pass@123", False, "@ in middle of password"),
    ("check file @", True, "@ after space - should trigger"),
    ("load @", True, "@ after space - should trigger"),
    ("@ select file", True, "@ at start - should trigger"),
    ("use file @ here", True, "@ surrounded by spaces - should trigger"),
    ("admin@server", False, "@ in username"),
    ("root with password a10@Password", False, "@ in password"),
    ("ssh root@10.0.0.1", False, "@ in SSH connection string"),
    ("connect to server @ with creds", True, "@ for file picker intent"),
]

print("Testing @ Symbol Detection Logic")
print("=" * 80)
print()

passed = 0
failed = 0

for text, should_trigger, description in test_cases:
    at_pos = text.rfind("@")
    is_file_context = False

    # Check if @ is in a file context
    if at_pos > 0:
        char_before = text[at_pos - 1]
        # @ is in file context if preceded by space or start of line
        if char_before in (" ", "\n", "\t"):
            is_file_context = True
    else:
        # @ at the start is considered file context
        is_file_context = True

    # Additional check: if @ is preceded by word characters (no space),
    # it's likely part of email/password, not a file picker trigger
    if at_pos > 0 and text[at_pos - 1].isalnum():
        is_file_context = False

    result = "✅ PASS" if is_file_context == should_trigger else "❌ FAIL"
    trigger_text = "TRIGGER" if is_file_context else "NO TRIGGER"
    expected_text = "should trigger" if should_trigger else "should NOT trigger"

    if is_file_context == should_trigger:
        passed += 1
    else:
        failed += 1

    print(f"{result} | {trigger_text:12} | {expected_text:18} | {description}")
    print(f'      Text: "{text}"')
    print()

print("=" * 80)
print(f"Results: {passed} passed, {failed} failed out of {len(test_cases)} tests")
print()

if failed == 0:
    print("✅ All tests passed! The @ detection logic works correctly.")
else:
    print(f"❌ {failed} test(s) failed.")
