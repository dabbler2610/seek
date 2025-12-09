# Log Analyzer - Quick Start Guide

## Basic Usage

### Analyze a log file
```
>> @./tests/sample_app.log analyze this log
```

### Alternative syntax
```
>> @/var/log/syslog check for errors
>> @./application.log what issues are here?
>> @./error.log analyze
```

## What You Get

### 1. File Information
- ✅ File loaded
- 📋 Format detected (Python, Apache, Syslog, etc.)

### 2. Summary Statistics
```
📈 Log Summary
├─ File: sample_app.log
├─ Lines Scanned: 500
├─ Total Issues: 15
└─ Breakdown:
   ├─ 🔴 CRITICAL: 3
   ├─ ❌ ERROR: 8
   └─ ⚠️  WARNING: 4
```

### 3. AI Analysis
- Overall health assessment
- List of specific issues with severity
- Root cause analysis
- Recommended resolutions

## Supported Log Types

- **Application Logs**: Python, Java, Node.js, .NET
- **Web Server Logs**: Apache, Nginx
- **System Logs**: Syslog, Systemd, Kernel
- **Container Logs**: Docker, Kubernetes
- **Generic**: Any text-based log file

## File Extensions Recognized

`.log` `.txt` `.out` `.err` `.access` `.error` `.debug` `.trace` `.syslog` `.audit` `.messages`

## What It Detects

| Type | Keywords | Emoji |
|------|----------|-------|
| Critical | CRITICAL, FATAL, PANIC | 🔴 |
| Error | ERROR, Exception, Failed | ❌ |
| Warning | WARN, WARNING, Deprecated | ⚠️ |
| Timeout | timeout, timed out | ⏱️ |
| Connection | connection refused/reset/failed | 🔌 |

## Example Output

```
🔍 Analyzing log file request...
📖 Reading log file: ./sample_app.log
✅ File loaded
📋 Detected format: PYTHON

🔎 Scanning for errors, warnings, and issues...

## 📈 Log Summary

**File:** `sample_app.log`
**Lines Scanned:** 30
**Total Issues Found:** 16

**Issue Breakdown:**
  🔴 CRITICAL: 3
  ❌ ERROR: 7
  ⚠️  WARNING: 6

🤖 Analyzing issues and generating recommendations...

## 📊 Analysis Results

### Overall Health: NEEDS ATTENTION

The log indicates several critical issues...

### Identified Issues

1. **Database Connection Failures** (Severity: HIGH)
   - Errors show repeated connection timeouts
   - Likely causes: Network issues or DB overload
   - Resolution: Check DB server status, review connection pool config

2. **Disk Space Critical** (Severity: CRITICAL)
   - System has only 2% disk space remaining
   - Immediate action required
   - Resolution: Clean up old logs, increase storage capacity

3. **Security Threats Detected** (Severity: CRITICAL)
   - Multiple failed login attempts from suspicious IPs
   - Potential brute force attack
   - Resolution: Review security logs, implement rate limiting
```

## Tips

1. **Use @ for files**: Works just like OpenAPI agent
2. **Check regularly**: Proactive monitoring prevents issues
3. **Act on CRITICAL**: Highest priority issues
4. **Follow AI suggestions**: Context-aware recommendations
5. **Review patterns**: Repeated errors indicate systemic issues

## Quick Test

```bash
# Start the app
poetry run seekcli

# Analyze sample log
>> @./tests/sample_app.log analyze this log
```

Expected: Full analysis with 16 issues found (3 critical, 7 errors, 6 warnings)

---

**New in this version:**
- ✨ @ file reference support
- 🔍 Automatic format detection
- 📊 Formatted output with emojis
- 🤖 AI-powered issue analysis
- ✅ Actionable resolutions
