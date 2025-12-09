# Enhanced Streaming Logging Design

## Overview

Professional, terminal-style logging format for SeekCLI that provides clear visibility into backend operations, LLM responses, and tool execution.

## Design Principles

1. **Clarity First**: Every operation should be clearly visible
2. **Professional**: Minimal emojis, standard terminal colors
3. **Thread Structure**: Visual hierarchy showing operation flow
4. **Standard Colors**: ANSI-style color scheme
5. **Detailed Context**: Show what's happening at each step

## Color Scheme (Aligned with SeekCLI Theme)

```
Success:    #90EE90  (Light Green)
Error:      #FF6B6B  (Soft Red)
Warning:    #FFB86C  (Orange)
Info:       #8BE9FD  (Cyan)
Muted:      #6272A4  (Blue-Gray)
Accent:     #FFEFD5  (Papaya Whip)
System:     #BD93F9  (Purple)
Tool:       #50FA7B  (Green)
```

## Stream Chunk Types

### Core Types
- `system` - System-level messages (agent selection, initialization)
- `thinking` - LLM reasoning/planning phase
- `tool_call` - Tool execution start
- `tool_output` - Tool execution output/logs
- `tool_result` - Tool execution completion
- `text` - LLM response content
- `error` - Error messages
- `warning` - Warning messages
- `info` - Informational messages

### Metadata Fields
```python
{
    "operation": str,      # e.g., "docker_exec", "file_read", "llm_call"
    "status": str,         # "started", "running", "completed", "failed"
    "tool_name": str,      # Name of tool being called
    "duration_ms": int,    # Operation duration
    "details": dict,       # Operation-specific details
}
```

## Log Format Examples

### 1. Agent Selection
```
┌─ AGENT SELECTED ─────────────────────────────────────────
│ Name: openapi_test_generator
│ Purpose: Generate and execute API tests from OpenAPI specs
└──────────────────────────────────────────────────────────
```

### 2. Tool Execution Start
```
┌─ TOOL CALL: docker_sandbox ──────────────────────────────
│ Operation: execute_test
│ Language: python
│ Status: Starting container...
```

### 3. Tool Output (Streaming)
```
│ [CONTAINER] Installing dependencies...
│ [CONTAINER] Collecting pytest
│ [CONTAINER] Successfully installed pytest-7.4.0
│ [CONTAINER] Running tests...
```

### 4. Tool Result
```
│ Status: PASSED
│ Duration: 2.34s
│ Tests: 5 passed, 0 failed
└──────────────────────────────────────────────────────────
```

### 5. LLM Thinking
```
┌─ REASONING ───────────────────────────────────────────────
│ Analyzing log file structure...
│ Detected format: Apache Common Log
│ Scanning for error patterns...
└──────────────────────────────────────────────────────────
```

### 6. LLM Response
```
┌─ RESPONSE ────────────────────────────────────────────────
│
│ ## Analysis Summary
│
│ The log file shows 15 critical issues requiring attention:
│
│ [CRITICAL] Database connection timeouts (5 occurrences)
│ [ERROR] Failed authentication attempts (8 occurrences)
│ [WARNING] High memory usage detected (2 occurrences)
│
│ ### Recommendations
│ ...
└──────────────────────────────────────────────────────────
```

### 7. Error Display
```
┌─ ERROR ───────────────────────────────────────────────────
│ Operation: file_read
│ File: /path/to/nonexistent.log
│ Reason: File not found
│
│ Suggestion: Check the file path and try again
└──────────────────────────────────────────────────────────
```

### 8. Multi-Step Operation
```
┌─ TOOL CALL: openapi_parser ──────────────────────────────
│ Operation: parse_spec
│ File: api-spec.yaml
│ Status: Reading file...
│ [OK] File loaded (2.4 KB)
│ Status: Parsing OpenAPI schema...
│ [OK] Found 12 endpoints
│ Status: Extracting test scenarios...
│ [OK] Generated 24 test cases
│ Duration: 0.42s
└──────────────────────────────────────────────────────────
```

## Visual Hierarchy

```
User Prompt (highlighted, distinct)
  └─ System Messages (agent selection, config)
      └─ LLM Reasoning (thinking, planning)
          └─ Tool Execution (with nested output)
              ├─ Tool Start
              ├─ Tool Output (indented, streaming)
              └─ Tool Result (success/failure)
          └─ LLM Response (final answer)
```

## Box Drawing Characters

```
Top Start:    ┌─
Vertical:     │
Bottom End:   └─
Horizontal:   ─
```

## Status Indicators

Use square brackets for status, no emojis:

```
[OK]        Success (green)
[FAILED]    Error (red)
[WARN]      Warning (orange)
[INFO]      Information (cyan)
[RUNNING]   In progress (blue)
[SKIPPED]   Skipped operation (gray)
```

## Implementation Strategy

### Phase 1: Update StreamChunk
- Add new chunk types
- Expand metadata structure
- Add operation lifecycle tracking

### Phase 2: Create Log Renderer
- Box drawing utilities
- Status formatters
- Color scheme integration
- Thread-aware rendering

### Phase 3: Update UI Components
- Enhance ResponseLoggingArea
- Add operation grouping
- Implement collapsible sections
- Stream buffering for tool output

### Phase 4: Update Agents & Tools
- Emit detailed progress chunks
- Add operation metadata
- Stream tool output properly
- Report durations and status

### Phase 5: CSS Styling
- Remove emoji-heavy styles
- Add professional borders
- Implement proper spacing
- Ensure readability

## Benefits

1. **Clear Progress Tracking**: Users see exactly what's happening
2. **Professional Appearance**: Clean, terminal-like aesthetics
3. **Easy Debugging**: Detailed operation logs help identify issues
4. **Consistent UX**: All operations follow same visual pattern
5. **Accessibility**: Text-based, no reliance on emoji rendering
6. **Scannable**: Box structure makes it easy to find information

## Future Enhancements

- Collapsible tool output sections
- Operation timing charts
- Log level filtering
- Export to file functionality
- Search within logs
