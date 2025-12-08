"""Log parser tool with regex pattern matching."""

import re
from pathlib import Path
from typing import Dict, List, Optional

import aiofiles

from seekcli.tools.base import BaseTool, ToolResult


class LogParserTool(BaseTool):
    """Tool for analyzing log files with regex patterns."""

    # Common log patterns
    PATTERNS = {
        "error": r"(?i)(error|exception|failed|failure)",
        "warning": r"(?i)(warn|warning|deprecated)",
        "timeout": r"(?i)(timeout|timed out|time out)",
        "critical": r"(?i)(critical|fatal|panic)",
        "connection": r"(?i)(connection.*(?:refused|reset|closed|failed|lost))",
    }

    @property
    def name(self) -> str:
        return "log_parser"

    @property
    def description(self) -> str:
        return (
            "Parse log files and find errors, warnings, timeouts, and issues "
            "using regex patterns. Returns matched lines with context."
        )

    async def execute(
        self,
        file_path: str,
        patterns: Optional[List[str]] = None,
        custom_regex: Optional[str] = None,
        max_lines: int = 1000,
        **kwargs,
    ) -> ToolResult:
        """Parse log file and match patterns.

        Args:
            file_path: Path to log file
            patterns: List of pattern names (error, warning, timeout, etc.)
            custom_regex: Custom regex pattern to match
            max_lines: Maximum lines to read

        Returns:
            ToolResult: Matched lines and summary
        """
        try:
            path = Path(file_path).expanduser()

            if not path.exists():
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Log file not found: {file_path}",
                )

            # Build regex patterns
            regex_patterns = []
            if patterns:
                for pattern_name in patterns:
                    if pattern_name in self.PATTERNS:
                        regex_patterns.append(
                            (pattern_name, re.compile(self.PATTERNS[pattern_name]))
                        )

            if custom_regex:
                try:
                    regex_patterns.append(("custom", re.compile(custom_regex)))
                except re.error as e:
                    return ToolResult(
                        success=False,
                        output=None,
                        error=f"Invalid regex pattern: {str(e)}",
                    )

            if not regex_patterns:
                # Default to error and warning
                regex_patterns = [
                    ("error", re.compile(self.PATTERNS["error"])),
                    ("warning", re.compile(self.PATTERNS["warning"])),
                ]

            # Parse log file
            matches: Dict[str, List[Dict]] = {name: [] for name, _ in regex_patterns}
            line_count = 0

            async with aiofiles.open(path, "r") as f:
                async for line in f:
                    line_count += 1
                    if line_count > max_lines:
                        break

                    for pattern_name, pattern in regex_patterns:
                        if pattern.search(line):
                            matches[pattern_name].append(
                                {"line_number": line_count, "content": line.strip()}
                            )

            # Generate summary
            summary = {
                "file": str(path),
                "lines_scanned": line_count,
                "patterns": {name: len(matches[name]) for name, _ in regex_patterns},
                "total_matches": sum(len(m) for m in matches.values()),
            }

            # Build output
            output_lines = [
                f"Log Analysis Summary:",
                f"  File: {path.name}",
                f"  Lines Scanned: {line_count}",
                f"  Total Matches: {summary['total_matches']}",
                "",
            ]

            for pattern_name, matched_lines in matches.items():
                if matched_lines:
                    output_lines.append(
                        f"{pattern_name.upper()} ({len(matched_lines)} matches):"
                    )
                    for match in matched_lines[:10]:  # Show first 10 matches
                        output_lines.append(
                            f"  Line {match['line_number']}: {match['content']}"
                        )
                    if len(matched_lines) > 10:
                        output_lines.append(f"  ... and {len(matched_lines) - 10} more")
                    output_lines.append("")

            return ToolResult(
                success=True,
                output="\n".join(output_lines),
                metadata={"summary": summary, "matches": matches},
            )

        except Exception as e:
            return ToolResult(
                success=False, output=None, error=f"Log parsing error: {str(e)}"
            )
