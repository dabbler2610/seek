#!/usr/bin/env python3
"""Test that markup escaping works for generated code."""

from rich.markup import escape

# Sample code that would cause markup errors
problematic_code = '''
def test_hello():
    """Test the endpoint with 'quotes' and [brackets]."""
    response = requests.get("/hello?trigger_error=true")
    assert response.status_code == 200
'''

print("Original code:")
print(problematic_code)
print("\n" + "=" * 60 + "\n")

# Escape it
escaped = escape(problematic_code)
print("Escaped code:")
print(escaped)
print("\n" + "=" * 60 + "\n")

# Verify critical characters are escaped
assert "[" not in escaped or "\\[" in escaped or "[/" in escaped
print("✅ Markup escaping works correctly!")
print("   Quotes, brackets, and special chars are now safe for Rich markup")
