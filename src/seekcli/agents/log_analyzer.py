"""Log Analyzer Agent - analyzes log files for errors and issues."""

from typing import AsyncIterator, Dict, List, Optional

from seekcli.agents.base import BaseAgent
from seekcli.providers import get_provider
from seekcli.providers.base import StreamChunk
from seekcli.tools.file_ops import FileOperationsTool
from seekcli.tools.log_parser import LogParserTool


class LogAnalyzerAgent(BaseAgent):
    """Agent for analyzing log files and identifying issues."""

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
            "Analyze log files to find errors, warnings, timeouts, and other issues. "
            "Provides summaries and insights about log patterns."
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
        ]

    async def process(
        self, user_input: str, context: Optional[Dict] = None
    ) -> AsyncIterator[StreamChunk]:
        """Process log analysis request.

        Args:
            user_input: User's log analysis request
            context: Optional context with file path

        Yields:
            StreamChunk: Streaming response with analysis
        """
        # Thinking phase
        yield StreamChunk(
            content="Analyzing log file request...",
            chunk_type="thinking",
        )

        # Extract file path from user input
        import json

        extract_prompt = f"""Extract log analysis parameters from this request:
"{user_input}"

Provide JSON response with:
- file_path: Path to log file
- patterns: Array of pattern types to search (error, warning, timeout, critical, connection)
- custom_regex: Custom regex pattern if specified (null if none)

Response:"""

        messages = [
            {
                "role": "system",
                "content": "Extract parameters as JSON only.",
            },
            {"role": "user", "content": extract_prompt},
        ]

        param_json = ""
        try:
            async for chunk in self.provider.stream_chat(
                messages=messages, temperature=0.1
            ):
                if chunk.chunk_type != "error":
                    param_json += chunk.content

            params = json.loads(param_json.strip())
            file_path = params.get("file_path")

            if not file_path:
                yield StreamChunk(
                    content="Please specify a log file path to analyze.",
                    chunk_type="error",
                    is_final=True,
                )
                return

            # Check if file exists
            yield StreamChunk(
                content=f"Checking log file: {file_path}",
                chunk_type="thinking",
            )

            file_check = await self.file_ops.execute(
                operation="exists", file_path=file_path
            )

            if not file_check.success or not file_check.output:
                yield StreamChunk(
                    content=f"Log file not found: {file_path}",
                    chunk_type="error",
                    is_final=True,
                )
                return

            # Parse log file
            yield StreamChunk(
                content="Parsing log file for patterns...",
                chunk_type="tool_call",
                metadata={"tool": "log_parser", "file": file_path},
            )

            patterns = params.get("patterns") or ["error", "warning", "timeout"]
            custom_regex = params.get("custom_regex")

            result = await self.log_parser.execute(
                file_path=file_path,
                patterns=patterns,
                custom_regex=custom_regex,
            )

            if result.success:
                yield StreamChunk(
                    content=result.output,
                    chunk_type="tool_result",
                )

                # Generate insights using LLM
                summary = result.metadata.get("summary", {})
                matches = result.metadata.get("matches", {})

                insight_prompt = f"""Analyze this log summary and provide insights:

File: {file_path}
Lines Scanned: {summary.get('lines_scanned', 0)}
Total Matches: {summary.get('total_matches', 0)}

Pattern Matches:
{json.dumps(summary.get('patterns', {}), indent=2)}

Provide:
1. Overall health assessment
2. Critical issues to address
3. Recommendations

Keep it concise and actionable."""

                insight_messages = [
                    {
                        "role": "system",
                        "content": "You are a log analysis expert. Provide concise, actionable insights.",
                    },
                    {"role": "user", "content": insight_prompt},
                ]

                yield StreamChunk(
                    content="\n\n📊 Insights:\n",
                    chunk_type="text",
                )

                async for chunk in self.provider.stream_chat(
                    messages=insight_messages, temperature=0.3
                ):
                    if chunk.chunk_type != "error":
                        yield chunk
                    else:
                        yield StreamChunk(
                            content="\nCould not generate insights.",
                            chunk_type="error",
                            is_final=True,
                        )
                        return

            else:
                yield StreamChunk(
                    content=f"Log parsing failed: {result.error}",
                    chunk_type="error",
                    is_final=True,
                )

        except json.JSONDecodeError:
            yield StreamChunk(
                content="Failed to parse log analysis parameters.",
                chunk_type="error",
                is_final=True,
            )
        except Exception as e:
            yield StreamChunk(
                content=f"Error analyzing log: {str(e)}",
                chunk_type="error",
                is_final=True,
            )
