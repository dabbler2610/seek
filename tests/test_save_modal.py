#!/usr/bin/env python3
"""Test the file save modal functionality."""

import asyncio
from seekcli.appUI import FileSaveModal


async def test_modal():
    """Test creating a FileSaveModal instance."""
    test_content = """
import pytest
import requests

def test_example():
    response = requests.get('https://api.example.com')
    assert response.status_code == 200
"""

    modal = FileSaveModal(content=test_content, default_filename="test_generated.py")

    print("✅ FileSaveModal created successfully!")
    print(f"   Content length: {len(modal.content_to_save)} bytes")
    print(f"   Default filename: {modal.default_filename}")


if __name__ == "__main__":
    asyncio.run(test_modal())
