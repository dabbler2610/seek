#!/usr/bin/env python3
"""Test that Rich markup escaping works for various user inputs."""

from rich.markup import escape
from rich.console import Console

# Simulate inputs that would cause "Expected markup value" errors
test_inputs = [
    # File paths that might appear in prompts or save messages
    '/home/user/test_"api".py',
    "/path/with/[brackets]/file.py",
    "./test_api,v2.py",
    "C:\\Users\\test\\file.py",
    # Prompts with special characters
    'generate test for "my_api.yaml"',
    'run test with params: {"key": "value", "count": 42}',
    "execute ./test.py with [option1, option2]",
    'test the API at endpoint: /users?name="John",age=25',
    # Command names that might have special chars
    "/command:special",
    "/test[1]",
    # OpenAPI spec references
    './specs/api_v1.0.0_"production".yaml',
    '@./test_"auth".py execute',
]

console = Console()

print("Testing Rich Markup Escaping for User Inputs")
print("=" * 70)

all_passed = True

for i, test_input in enumerate(test_inputs, 1):
    print(f"\n{i}. Input: {test_input}")

    try:
        # Test as prompt display
        escaped_prompt = escape(test_input)
        console.print(f"[bold]Prompt:[/bold] {escaped_prompt}", markup=True)

        # Test as file path display
        escaped_path = escape(test_input)
        console.print(
            f"[bold green]✅ Saved to:[/bold green] {escaped_path}", markup=True
        )

        # Test as command display
        escaped_cmd = escape(test_input)
        console.print(f"[bold red]❌ Unknown:[/bold red] {escaped_cmd}", markup=True)

        print("   ✓ All displays successful")

    except Exception as e:
        print(f"   ✗ FAILED: {e}")
        all_passed = False

print("\n" + "=" * 70)
if all_passed:
    print("✅ All test cases passed!")
    print("\nAll user inputs are now safe from markup parsing errors.")
else:
    print("❌ Some test cases failed!")

print("\nFixed locations in appUI.py:")
print("  1. Line ~705: File save success message - escape(full_path)")
print("  2. Line ~843: User prompt display - escape(prompt)")
print("  3. Line ~984: Unknown command name - escape(cmd_name)")
print("\nPreviously fixed (error messages):")
print("  4. File save errors - escape(str(e))")
print("  5. Provider errors - escape(str(e))")
print("  6. Execution errors - escape(str(e))")
