"""OpenAPI parser tool."""

import json
from pathlib import Path
from typing import Dict, List, Optional

import aiofiles
import yaml

from seekcli.tools.base import BaseTool, ToolResult


class OpenAPIParserTool(BaseTool):
    """Tool for parsing OpenAPI/Swagger specifications."""

    @property
    def name(self) -> str:
        return "openapi_parser"

    @property
    def description(self) -> str:
        return (
            "Parse OpenAPI/Swagger specifications and extract API endpoints, "
            "methods, parameters, and schemas for test generation."
        )

    async def execute(
        self, file_path: str, extract: str = "all", **kwargs
    ) -> ToolResult:
        """Parse OpenAPI specification file.

        Args:
            file_path: Path to OpenAPI spec (JSON or YAML)
            extract: What to extract (all, paths, schemas, info)

        Returns:
            ToolResult: Parsed spec data
        """
        try:
            path = Path(file_path).expanduser()

            if not path.exists():
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"OpenAPI file not found: {file_path}",
                )

            # Read file
            async with aiofiles.open(path, "r") as f:
                content = await f.read()

            # Parse based on file extension
            if path.suffix.lower() in [".yaml", ".yml"]:
                spec = yaml.safe_load(content)
            elif path.suffix.lower() == ".json":
                spec = json.loads(content)
            else:
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Unsupported file format: {path.suffix}",
                )

            # Validate basic structure
            if not isinstance(spec, dict):
                return ToolResult(
                    success=False,
                    output=None,
                    error="Invalid OpenAPI specification format",
                )

            # Extract requested data
            result_data = {}

            if extract in ["all", "info"]:
                result_data["info"] = spec.get("info", {})

            if extract in ["all", "paths"]:
                paths = spec.get("paths", {})
                endpoints = []

                for path, methods in paths.items():
                    for method, details in methods.items():
                        if method in ["get", "post", "put", "delete", "patch"]:
                            endpoints.append(
                                {
                                    "path": path,
                                    "method": method.upper(),
                                    "summary": details.get("summary", ""),
                                    "parameters": details.get("parameters", []),
                                    "requestBody": details.get("requestBody", {}),
                                    "responses": details.get("responses", {}),
                                }
                            )

                result_data["endpoints"] = endpoints
                result_data["endpoint_count"] = len(endpoints)

            if extract in ["all", "schemas"]:
                components = spec.get("components", {})
                schemas = components.get("schemas", {})
                result_data["schemas"] = schemas
                result_data["schema_count"] = len(schemas)

            # Generate summary
            summary_lines = [
                "OpenAPI Specification Summary:",
                f"  Title: {spec.get('info', {}).get('title', 'N/A')}",
                f"  Version: {spec.get('info', {}).get('version', 'N/A')}",
            ]

            if "endpoint_count" in result_data:
                summary_lines.append(f"  Endpoints: {result_data['endpoint_count']}")

            if "schema_count" in result_data:
                summary_lines.append(f"  Schemas: {result_data['schema_count']}")

            return ToolResult(
                success=True,
                output="\n".join(summary_lines),
                metadata=result_data,
            )

        except yaml.YAMLError as e:
            return ToolResult(
                success=False, output=None, error=f"YAML parse error: {str(e)}"
            )
        except json.JSONDecodeError as e:
            return ToolResult(
                success=False, output=None, error=f"JSON parse error: {str(e)}"
            )
        except Exception as e:
            return ToolResult(
                success=False, output=None, error=f"OpenAPI parsing error: {str(e)}"
            )
