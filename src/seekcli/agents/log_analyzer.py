"""Log Analyzer Agent - analyzes log files for errors and issues."""

import re
from pathlib import Path
from typing import AsyncIterator, Dict, List, Optional

from seekcli.agents.base import BaseAgent
from seekcli.providers import get_provider
from seekcli.providers.base import StreamChunk
from seekcli.tools.file_ops import FileOperationsTool
from seekcli.tools.log_parser import LogParserTool


class LogAnalyzerAgent(BaseAgent):
    """Agent for analyzing log files and identifying issues."""

    # Standard log file extensions
    LOG_EXTENSIONS = {
        ".log",
        ".txt",
        ".out",
        ".err",
        ".access",
        ".error",
        ".debug",
        ".trace",
        ".syslog",
        ".audit",
        ".messages",
    }

    # Common log formats
    LOG_FORMATS = {
        "apache": r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}.*\[.*\].*"(GET|POST|PUT|DELETE)',
        "nginx": r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}.*\[.*\].*"(GET|POST|PUT|DELETE)',
        "syslog": r"^\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}",
        "python": r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2},\d{3}",
        "java": r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3}",
        "json": r'^\s*\{.*"level".*"message".*\}',
        "docker": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}",
        "systemd": r"^\w{3}\s+\d{2}\s+\d{2}:\d{2}:\d{2}.*systemd",
    }

    def __init__(self):
        """Initialize log analyzer agent."""
        self.provider = get_provider()
        self.log_parser = LogParserTool()
        self.file_ops = FileOperationsTool()

    @property
    def name(self) -> str:
        return "log_analyzer"

    @property
    def description(self) -> str:
        return (
            "Analyze application and system log files to find errors, warnings, and issues. "
            "Provides formatted summaries with identified problems and resolutions. "
            "Supports standard log formats (Apache, Nginx, Syslog, Python, Java, Docker, etc.)."
        )

    @property
    def keywords(self) -> List[str]:
        return [
            "log",
            "analyze log",
            "parse log",
            "error log",
            "log file",
            "check logs",
            "log analysis",
            "syslog",
            "application log",
        ]

    async def process(
        self, user_input: str, context: Optional[Dict] = None
    ) -> AsyncIterator[StreamChunk]:
        """Process log analysis request.

        Args:
            user_input: User's log analysis request (can include @ file references)
            context: Optional context with referenced_files

        Yields:
            StreamChunk: Streaming response with formatted analysis
        """
        yield StreamChunk(
            content="Analyzing log file request and extracting file path...",
            chunk_type="thinking",
        )

        # Extract log file path from @ reference or user input
        log_file_path = await self._extract_log_file(user_input, context)

        if not log_file_path:
            yield StreamChunk(
                content="No log file specified. Please use @ to reference a log file.\\n\\n"
                "Example: @./app.log analyze this log\\n"
                "Supported formats: .log, .txt, .out, .err, syslog, etc.",
                chunk_type="error",
                metadata={
                    "operation": "file_extraction",
                    "details": {"reason": "No file reference found in request"},
                },
                is_final=True,
            )
            return

        # Check if file exists
        yield StreamChunk(
            content="Checking file existence and reading metadata...",
            chunk_type="tool_call",
            metadata={
                "tool_name": "file_operations",
                "operation": "file_check",
                "details": {"file": log_file_path},
            },
        )

        file_check = await self.file_ops.execute(
            operation="exists", file_path=log_file_path
        )

        if not file_check.success or not file_check.output:
            yield StreamChunk(
                content=f"File not found: {log_file_path}",
                chunk_type="error",
                metadata={
                    "operation": "file_check",
                    "details": {"file": log_file_path, "reason": "File does not exist"},
                },
                is_final=True,
            )
            return

        # Detect log format
        log_format = await self._detect_log_format(log_file_path)

        yield StreamChunk(
            content=f"File loaded successfully. Detected format: {log_format}",
            chunk_type="tool_result",
            metadata={"status": "completed", "details": {"format": log_format}},
        )

        # Parse log file for issues
        yield StreamChunk(
            content="Scanning log file for issues...",
            chunk_type="tool_call",
            metadata={
                "tool_name": "log_parser",
                "operation": "pattern_scan",
                "details": {
                    "patterns": "error, warning, timeout, critical, connection"
                },
            },
        )

        patterns = ["error", "warning", "timeout", "critical", "connection"]
        result = await self.log_parser.execute(
            file_path=log_file_path,
            patterns=patterns,
            max_lines=5000,
        )

        if not result.success:
            yield StreamChunk(
                content=f"Log parsing failed: {result.error}",
                chunk_type="error",
                metadata={
                    "operation": "pattern_scan",
                    "details": {"error": result.error},
                },
                is_final=True,
            )
            return

        # Get summary statistics
        summary = result.metadata.get("summary", {}) if result.metadata else {}
        matches = result.metadata.get("matches", {}) if result.metadata else {}

        # Display summary statistics
        total_matches = summary.get("total_matches", 0)
        yield StreamChunk(
            content=self._format_summary(summary, log_file_path),
            chunk_type="tool_result",
            metadata={
                "status": "completed",
                "details": {
                    "total_issues": total_matches,
                    "lines_scanned": summary.get("total_lines", 0),
                },
            },
        )

        # If issues found, analyze them with LLM
        total_issues = summary.get("total_matches", 0)

        if total_issues > 0:
            yield StreamChunk(
                content="Analyzing issues and generating recommendations...",
                chunk_type="thinking",
            )

            # Prepare detailed analysis prompt
            analysis_prompt = await self._build_analysis_prompt(
                log_file_path, log_format, summary, matches
            )

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are an expert log analyst. Analyze the log issues and provide:\n"
                        "1. A brief summary of the log health\n"
                        "2. List of identified issues (with severity)\n"
                        "3. Possible causes for each issue\n"
                        "4. Recommended resolutions\n\n"
                        "Format your response clearly with headers and bullet points."
                    ),
                },
                {"role": "user", "content": analysis_prompt},
            ]

            yield StreamChunk(
                content="\n## Analysis Results\n\n",
                chunk_type="text",
            )

            # Stream the analysis
            async for chunk in self.provider.stream_chat(
                messages=messages, temperature=0.3
            ):
                if chunk.chunk_type != "error":
                    yield chunk
        else:
            yield StreamChunk(
                content="\n\n## ✅ Log Health: GOOD\n\n"
                "No errors, warnings, or critical issues detected in the scanned log entries.\n"
                "The application appears to be running normally.",
                chunk_type="text",
                is_final=True,
            )

    async def _extract_log_file(
        self, user_input: str, context: Optional[Dict]
    ) -> Optional[str]:
        """Extract log file path from context or user input.

        Args:
            user_input: User's input text
            context: Optional context with referenced_files

        Returns:
            str: Log file path or None
        """
        # First check context for @ referenced files
        if context and "referenced_files" in context:
            referenced_files = context["referenced_files"]
            for file_path in referenced_files:
                # Check if it's a log file by extension
                path = Path(file_path)
                if (
                    path.suffix.lower() in self.LOG_EXTENSIONS
                    or "log" in path.name.lower()
                ):
                    return file_path

        # If not found in context, try to extract from user input
        # Look for file paths that might be log files
        import re

        # Match file paths with log extensions
        pattern = r'["\']?([\/\w\-_.]+\.(?:log|txt|out|err))["\']?'
        matches = re.findall(pattern, user_input, re.IGNORECASE)
        if matches:
            return matches[0]

        # Look for common log file names
        common_logs = [
            "syslog",
            "messages",
            "kern.log",
            "auth.log",
            "access.log",
            "error.log",
            "app.log",
            "application.log",
        ]
        for log_name in common_logs:
            if log_name in user_input.lower():
                # Try to find the full path
                words = user_input.split()
                for word in words:
                    if log_name in word.lower():
                        return word.strip("\"',;")

        return None

    async def _detect_log_format(self, log_file_path: str) -> str:
        """Detect the format of the log file.

        Args:
            log_file_path: Path to log file

        Returns:
            str: Detected format name
        """
        try:
            # Read first few lines to detect format
            file_result = await self.file_ops.execute(
                operation="read",
                file_path=log_file_path,
            )

            if not file_result.success:
                return "unknown"

            content = file_result.output
            lines = content.split("\n")[:20]  # Check first 20 lines
            sample = "\n".join(lines)

            # Check against known formats
            for format_name, pattern in self.LOG_FORMATS.items():
                if re.search(pattern, sample, re.MULTILINE):
                    return format_name.upper()

            # Check for common keywords
            if "ERROR" in sample or "WARN" in sample:
                return "Application Log"
            elif "GET" in sample or "POST" in sample:
                return "Web Server Log"

            return "Generic Text Log"

        except Exception:
            return "unknown"

    def _format_summary(self, summary: Dict, log_file_path: str) -> str:
        """Format the log summary statistics.

        Args:
            summary: Summary dictionary from log parser
            log_file_path: Path to log file

        Returns:
            str: Formatted summary text
        """
        path = Path(log_file_path)
        lines = []

        lines.append("\n## Log Summary")
        lines.append(f"\nFile: {path.name}")
        lines.append(f"Location: {log_file_path}")
        lines.append(f"Lines Scanned: {summary.get('lines_scanned', 0)}")
        lines.append(f"Total Issues Found: {summary.get('total_matches', 0)}")

        # Pattern breakdown
        patterns = summary.get("patterns", {})
        if any(count > 0 for count in patterns.values()):
            lines.append("\nIssue Breakdown:")
            for pattern_name, count in patterns.items():
                if count > 0:
                    indicator = self._get_severity_indicator(pattern_name)
                    lines.append(f"  {indicator} {pattern_name.upper()}: {count}")

        return "\n".join(lines)

    def _get_severity_indicator(self, pattern_name: str) -> str:
        """Get status indicator for issue severity.

        Args:
            pattern_name: Name of the pattern

        Returns:
            str: Status indicator for severity
        """
        indicator_map = {
            "critical": "[CRITICAL]",
            "error": "[ERROR]",
            "warning": "[WARN]",
            "timeout": "[TIMEOUT]",
            "connection": "[CONN]",
        }
        return indicator_map.get(pattern_name.lower(), "[INFO]")

    async def _build_analysis_prompt(
        self,
        log_file_path: str,
        log_format: str,
        summary: Dict,
        matches: Dict[str, List[Dict]],
    ) -> str:
        """Build detailed analysis prompt for LLM.

        Args:
            log_file_path: Path to log file
            log_format: Detected log format
            summary: Summary statistics
            matches: Matched log entries by pattern

        Returns:
            str: Analysis prompt
        """
        path = Path(log_file_path)

        prompt_lines = [
            f"Analyze this {log_format} log file:\n",
            f"File: {path.name}",
            f"Lines Scanned: {summary.get('lines_scanned', 0)}",
            f"Total Issues: {summary.get('total_matches', 0)}\n",
            "Issue Breakdown:",
        ]

        # Add pattern counts
        patterns = summary.get("patterns", {})
        for pattern_name, count in patterns.items():
            if count > 0:
                prompt_lines.append(f"  - {pattern_name.upper()}: {count} occurrences")

        # Add sample log entries for each pattern
        prompt_lines.append("\nSample Log Entries:")

        for pattern_name, entries in matches.items():
            if entries:
                prompt_lines.append(
                    f"\n{pattern_name.upper()} samples (showing up to 5):"
                )
                for entry in entries[:5]:
                    prompt_lines.append(
                        f"  Line {entry['line_number']}: {entry['content']}"
                    )

        prompt_lines.append("\nProvide:")
        prompt_lines.append("1. Overall assessment of log health")
        prompt_lines.append("2. List of identified issues with severity levels")
        prompt_lines.append("3. Possible root causes")
        prompt_lines.append("4. Recommended actions to resolve issues")

        return "\n".join(prompt_lines)
