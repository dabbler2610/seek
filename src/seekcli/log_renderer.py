"""Logging renderer utilities for clean terminal-style output."""

from typing import Optional, Dict
from rich.markup import escape


class LogRenderer:
    """Renders streaming logs in a clean, minimal terminal style."""

    # Unified color scheme - professional gray/white tones
    COLOR_HEADER = "bold #FFFFFF"  # White for all headers
    COLOR_CONTENT = "#CCCCCC"  # Light gray for content (dimmed but visible)
    COLOR_SUCCESS = "bold #90EE90"  # Light Green (status only)
    COLOR_ERROR = "bold #FF6B6B"  # Soft Red (status only)
    COLOR_MUTED = "#888888"  # Dim gray for secondary text

    @staticmethod
    def format_system_message(content: str, metadata: Optional[Dict] = None) -> str:
        """Format a system-level message (agent selection)."""
        if metadata:
            agent = metadata.get("agent", "")
            desc = metadata.get("description", "")
            # Use friendly name
            friendly_name = LogRenderer._get_friendly_agent_name(agent)
            return f"[{LogRenderer.COLOR_HEADER}]AGENT SELECTED[/{LogRenderer.COLOR_HEADER}]\n  [{LogRenderer.COLOR_CONTENT}]Name: {escape(friendly_name)}\n  Purpose: {escape(desc)}[/{LogRenderer.COLOR_CONTENT}]\n"
        return f"[{LogRenderer.COLOR_HEADER}]{escape(content)}[/{LogRenderer.COLOR_HEADER}]\n"

    @staticmethod
    def _get_friendly_agent_name(backend_name: str) -> str:
        """Convert backend agent names to friendly display names."""
        name_map = {
            "remote_connect": "Remote Exec",
            "openapi_test_generator": "API Tester",
            "log_analyzer": "Log Analyzer",
            "general": "General",
        }
        return name_map.get(backend_name, backend_name)

    @staticmethod
    def format_thinking(content: str) -> str:
        """Format LLM thinking/reasoning section."""
        return f"[{LogRenderer.COLOR_HEADER}]REASONING[/{LogRenderer.COLOR_HEADER}]\n  [{LogRenderer.COLOR_CONTENT}]{escape(content)}[/{LogRenderer.COLOR_CONTENT}]\n"

    @staticmethod
    def format_tool_call(content: str, metadata: Optional[Dict] = None) -> str:
        """Format tool call start section."""
        tool_name = metadata.get("tool_name", "UNKNOWN") if metadata else "UNKNOWN"
        lines = [
            f"[{LogRenderer.COLOR_HEADER}]TOOL CALL: {tool_name.upper()}[/{LogRenderer.COLOR_HEADER}]"
        ]

        content_lines = []
        if metadata:
            if metadata.get("operation"):
                content_lines.append(f"Operation: {escape(metadata['operation'])}")
            if metadata.get("details"):
                for key, value in metadata["details"].items():
                    content_lines.append(f"{key.title()}: {escape(str(value))}")

        if content.strip():
            content_lines.append(escape(content))

        if content_lines:
            lines.append(
                f"  [{LogRenderer.COLOR_CONTENT}]"
                + "\n  ".join(content_lines)
                + f"[/{LogRenderer.COLOR_CONTENT}]"
            )

        return "\n".join(lines) + "\n"

    @staticmethod
    def format_tool_output(content: str, prefix: str = "OUTPUT") -> str:
        """Format tool output line (streaming)."""
        escaped_content = escape(content)
        return f"    [{LogRenderer.COLOR_CONTENT}]{escaped_content}[/{LogRenderer.COLOR_CONTENT}]"

    @staticmethod
    def format_tool_result(
        content: str, metadata: Optional[Dict] = None, success: bool = True
    ) -> str:
        """Format tool execution result."""
        color = LogRenderer.COLOR_SUCCESS if success else LogRenderer.COLOR_ERROR
        status_text = "OK" if success else "FAILED"

        content_lines = [f"Status: [{color}][{status_text}][/{color}]"]

        if metadata:
            if metadata.get("duration_ms"):
                duration_s = metadata["duration_ms"] / 1000
                content_lines.append(f"Duration: {duration_s:.2f}s")
            if metadata.get("details"):
                for key, value in metadata["details"].items():
                    content_lines.append(f"{key.title()}: {escape(str(value))}")

        if content and content.strip():
            content_lines.append(escape(content))

        return (
            "  ["
            + LogRenderer.COLOR_CONTENT
            + "]"
            + "\n  ".join(content_lines)
            + "[/"
            + LogRenderer.COLOR_CONTENT
            + "]\n"
        )

    @staticmethod
    def format_text(content: str) -> str:
        """Format LLM response text."""
        return f"[{LogRenderer.COLOR_HEADER}]RESPONSE[/{LogRenderer.COLOR_HEADER}]\n  [{LogRenderer.COLOR_CONTENT}]{content}[/{LogRenderer.COLOR_CONTENT}]\n"

    @staticmethod
    def format_error(content: str, metadata: Optional[Dict] = None) -> str:
        """Format error message."""
        lines = [f"[{LogRenderer.COLOR_ERROR}]ERROR[/{LogRenderer.COLOR_ERROR}]"]

        content_lines = []
        if metadata:
            if metadata.get("operation"):
                content_lines.append(f"Operation: {escape(metadata['operation'])}")
            if metadata.get("details"):
                for key, value in metadata["details"].items():
                    content_lines.append(f"{key.title()}: {escape(str(value))}")

        content_lines.append(escape(content))
        lines.append(
            f"  [{LogRenderer.COLOR_CONTENT}]"
            + "\n  ".join(content_lines)
            + f"[/{LogRenderer.COLOR_CONTENT}]"
        )
        return "\n".join(lines) + "\n"

    @staticmethod
    def format_warning(content: str) -> str:
        """Format warning message."""
        return f"[{LogRenderer.COLOR_HEADER}]WARNING[/{LogRenderer.COLOR_HEADER}]\n  [{LogRenderer.COLOR_CONTENT}]{escape(content)}[/{LogRenderer.COLOR_CONTENT}]\n"

    @staticmethod
    def format_info(content: str) -> str:
        """Format informational message."""
        return f"[{LogRenderer.COLOR_HEADER}]INFO[/{LogRenderer.COLOR_HEADER}]\n  [{LogRenderer.COLOR_CONTENT}]{escape(content)}[/{LogRenderer.COLOR_CONTENT}]\n"
