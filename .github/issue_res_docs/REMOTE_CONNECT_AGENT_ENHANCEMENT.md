# Remote Connect Agent Enhancement

## Overview
Enhanced the remote connect agent with intelligent LLM-powered command generation and user confirmation workflow.

## What Changed

### 1. Natural Language Command Understanding
**Before**: Users had to provide exact shell commands
```
connect remote machine 192.168.1.100 user admin and passwd secret run command ls -la /home
```

**After**: Users can describe what they want in natural language
```
connect remote machine 192.168.1.100 user admin and passwd secret list me files in the directory /home
```

The LLM automatically translates the natural language intent into the appropriate shell command (`ls -la /home`).

### 2. Command Confirmation Modal
Before executing any command, a modal prompt is displayed:

```
⚠️ Command to be Executed:
ls -la /home

Host: admin@192.168.1.100
Press TAB to navigate • Enter: select • Esc: cancel

[YES - Execute command]  [NO - Cancel]
```

### 3. Dangerous Command Detection
The agent checks for potentially dangerous command patterns:
- `rm -rf`
- `mkfs`
- `dd if=`
- `> /dev/`
- Fork bombs: `:(){ :|:& };:`
- `chmod -R 777 /`

If detected, an additional warning is displayed in the confirmation modal.

## Implementation Details

### Files Modified

#### 1. `src/seekcli/agents/remote_connect.py`
- **Two-phase LLM workflow**:
  - Phase 1: Extract connection parameters (host, username, password, command intent)
  - Phase 2: Generate shell command from natural language intent
- **New chunk type**: `command_prompt` - yields command details for user confirmation
- **New method**: `execute_command()` - executes SSH command after user approval
- **Dangerous pattern detection**: Flags risky commands before execution

#### 2. `src/seekcli/appUI.py`
- **New modal widget**: `CommandExecutePromptModal` - displays command confirmation UI
- **Command prompt handler**: Handles `command_prompt` chunk type in `_render_chunk()`
- **Button handlers**: YES/NO button handling for command execution
- **New method**: `_show_command_prompt_modal()` - displays modal with command details
- **New method**: `_execute_ssh_command()` - executes command after confirmation
- **State management**: Added fields for pending command metadata

#### 3. `src/seekcli/appcss/main.tcss`
- **CommandExecutePromptModal styling**: Floating overlay with centered modal
- **Button styling**: Consistent with existing modal patterns
- **Command preview styling**: Clear visual separation for command display

## Usage Examples

### Example 1: List Files
```
User: connect remote machine 192.168.1.100 user admin and passwd secret list me files in /home
```

Agent generates: `ls -la /home`

### Example 2: Check Disk Usage
```
User: ssh to 10.0.0.5 as root password pass123 show disk space
```

Agent generates: `df -h`

### Example 3: View Logs
```
User: connect to server.example.com user devops password dev123 show last 50 lines of system log
```

Agent generates: `tail -n 50 /var/log/syslog`

### Example 4: Simple Connection (No Command)
```
User: connect to 192.168.1.50 as ubuntu password mypass
```

Agent tests connection without prompting for command execution.

## Security Considerations

### 1. Command Review
Every generated command is shown to the user before execution, preventing accidental or malicious command execution.

### 2. Dangerous Pattern Detection
High-risk commands are flagged with warnings, though users can still choose to proceed.

### 3. LLM Safety
The LLM itself may refuse to generate dangerous commands. In testing, it refused to generate `rm -rf` commands, responding with "I'm sorry, but I can't help with that."

### 4. Credential Handling
- Passwords remain in memory only during the session
- Credentials are passed directly to SSH tool, not logged
- Users can still use SSH keys for password-free authentication

## Testing

Test file: `tests/test_remote_connect_enhancement.py`

### Test Cases
1. **Command Generation**: Verifies natural language translation to shell commands
2. **Dangerous Command Detection**: Checks if risky patterns are flagged
3. **Simple Connection**: Tests connection without command execution

### Running Tests
```bash
poetry run python tests/test_remote_connect_enhancement.py
```

## Future Enhancements

### Potential Improvements
1. **Command History**: Store previously executed commands for quick re-execution
2. **Command Templates**: Pre-defined templates for common tasks
3. **Multi-step Commands**: Support for complex workflows requiring multiple commands
4. **Command Validation**: Syntax checking before execution
5. **Whitelist/Blacklist**: Configurable allowed/blocked command patterns
6. **Sudo Support**: Handle commands requiring elevated privileges
7. **Output Formatting**: Better parsing and display of command results

### Considerations from Design Phase
- **Command Complexity**: Currently generates single commands; multi-step operations could be split into individual confirmations
- **Error Handling**: If LLM fails to generate valid commands, could fall back to asking user for exact command
- **Security Validation**: Could add stricter whitelist/blacklist validation beyond the current dangerous pattern detection

## Workflow Diagram

```
User Input (Natural Language)
    ↓
Phase 1: Extract Connection Params
    ↓
Phase 2: Generate Shell Command via LLM
    ↓
Dangerous Pattern Check
    ↓
CommandExecutePromptModal (User Confirmation)
    ↓
[YES] → Execute Command → Display Results
    ↓
[NO] → Cancel → Return to Prompt
```

## Integration with Existing Features

The enhancement follows the same pattern as the OpenAPI test generator agent's `save_prompt` workflow:

1. Agent yields special chunk type (`command_prompt`)
2. UI intercepts and stores metadata
3. Modal displays details and waits for user action
4. Button handler processes user choice
5. Agent method executes action or cancels
6. Results streamed back to UI

This consistency makes the codebase more maintainable and user experience more predictable.
