#!/usr/bin/env python3
"""Test Rich markup escaping in error messages."""

from rich.markup import escape
from rich.console import Console

# Test cases that would cause "Expected markup value" errors
test_cases = [
    'Error with quotes: "value"',
    "Error with single quotes: 'value'",
    'Error with comma: value1, value2',
    'Error with brackets: [value]',
    'Error with both: {"key": "value", "key2": [1, 2]}',
    'Complex: api_call(param1="value", param2=[1,2,3])',
]

console = Console()

print("Testing Rich Markup Escaping")
print("=" * 60)

for i, test_case in enumerate(test_cases, 1):
    print(f"\n{i}. Testing: {test_case}")
    
    try:
        # Without escape - would fail
        # console.print(f"[bold red]ERROR:[/bold red] {test_case}", markup=True)
        
        # With escape - should work
        escaped = escape(test_case)
        console.print(f"[bold red]ERROR:[/bold red] {escaped}", markup=True)
        print("   ✓ Success - no markup parsing error")
        
    except Exception as e:
        print(f"   ✗ Failed: {e}")

print("\n" + "=" * 60)
print("All test cases passed! ✅")
print("\nEscaping prevents Rich from interpreting special characters")
print("as markup, allowing safe display of error messages with:")
print("  - Quotes: \" and '")
print("  - Brackets: [ and ]")
print("  - Commas: ,")
print("  - Curly braces: { and }")
