# Log Analyzer Agent - Enhanced Features

## Overview

The Log Analyzer agent now supports advanced log analysis with file references using `@`, automatic format detection, and formatted output with issues and resolutions.

## Features

### ✨ New Capabilities

1. **@ File Reference Support**
   - Reference log files directly using `@` symbol
   - Auto-detection of log files by extension
   - Works like the OpenAPI agent file reference

2. **Automatic Format Detection**
   - Apache/Nginx access logs
   - Syslog format
   - Python application logs
   - Java/Spring Boot logs
   - Docker container logs
   - Systemd journal logs
   - JSON structured logs
   - Generic text logs

3. **Comprehensive Issue Detection**
   - Errors (ERROR, Exception, Failed)
   - Warnings (WARN, WARNING, Deprecated)
   - Timeouts (timeout, timed out)
   - Critical issues (CRITICAL, FATAL, PANIC)
   - Connection problems (connection refused/reset/failed)

4. **Formatted Output**
   - Summary statistics with emojis
   - Issue breakdown by severity
   - AI-generated analysis with:
     - Overall health assessment
     - Identified issues with severity
     - Possible root causes
     - Recommended resolutions

## Usage

### Basic Usage with @ Reference

```
>> @./tests/sample_app.log analyze this log
```

or

```
>> @./var/log/syslog check for errors
```

### Without @ (will try to extract from text)

```
>> analyze ./application.log for issues
```

### Keywords

The agent activates on these keywords:
- `log`
- `analyze log`
- `parse log`
- `error log`
- `log file`
- `check logs`
- `log analysis`
- `syslog`
- `application log`

## Supported Log File Extensions

- `.log` - Standard log files
- `.txt` - Text log files
- `.out` - Output logs
- `.err` - Error logs
- `.access` - Access logs
- `.error` - Error logs
- `.debug` - Debug logs
- `.trace` - Trace logs
- `.syslog` - Syslog files
- `.audit` - Audit logs
- `.messages` - Message logs

## Output Format

### 1. File Information
```
📖 Reading log file: /path/to/file.log
✅ File loaded
📋 Detected format: PYTHON
```

### 2. Summary Statistics
```
## 📈 Log Summary

**File:** `app.log`
**Location:** `./sample_app.log`
**Lines Scanned:** 500
**Total Issues Found:** 15

**Issue Breakdown:**
  🔴 CRITICAL: 3
  ❌ ERROR: 8
  ⚠️  WARNING: 4
```

### 3. AI Analysis Results
```
## 📊 Analysis Results

### Overall Health: DEGRADED

The log shows multiple critical issues requiring immediate attention...

### Identified Issues

1. **Database Connection Failures** (Severity: HIGH)
   - Cause: Network timeout or database server overload
   - Resolution: Check database server status, verify network connectivity...

2. **Payment Gateway Errors** (Severity: HIGH)
   - Cause: External service unavailability
   - Resolution: Implement retry logic with exponential backoff...

3. **Disk Space Critical** (Severity: CRITICAL)
   - Cause: Insufficient storage space
   - Resolution: Clean up old log files, increase disk capacity...
```

## Example Workflows

### 1. Analyze Application Logs

```
>> @./app.log analyze this log
```

**Result**: Full analysis with issues and recommendations

### 2. Check System Logs

```
>> @/var/log/syslog check for errors
```

**Result**: System-level issues and suggested fixes

### 3. Monitor Production Logs

```
>> @./production.log what issues are in this log?
```

**Result**: Production issues with severity and resolutions

### 4. Analyze Docker Logs

```
>> @./docker-container.log analyze
```

**Result**: Container-specific issues with recommendations

## Sample Log Analysis

Given the sample log file (`sample_app.log`), the analysis will show:

**Issues Found:**
- 🔴 3 Critical issues (security threats, disk space)
- ❌ 7 Error issues (database, API, payment failures)
- ⚠️  6 Warning issues (performance, retries, memory)

**Analysis Includes:**
- Database connection timeout pattern
- Payment gateway failures
- Security breach attempts
- Disk space exhaustion
- Memory pressure warnings
- API performance issues

**Recommendations:**
- Fix database connection pool configuration
- Implement payment retry mechanism
- Enhance security monitoring
- Set up disk space alerts
- Optimize memory usage
- Add API rate limiting

## Advanced Features

### Pattern Detection

The agent automatically scans for:
- Exception stack traces
- Connection failures
- Timeout patterns
- Authentication failures
- Resource exhaustion
- Performance degradation

### Smart Grouping

Similar issues are grouped together:
- Multiple database errors → Connection pool issue
- Repeated timeouts → Network or performance problem
- Failed logins → Potential security threat

### Context-Aware Recommendations

Resolutions are tailored to:
- Detected log format (application vs system)
- Issue severity and frequency
- Related issues (cascading failures)
- Best practices for the platform

## Comparison: Old vs New

### Old Behavior
```
>> analyze ./app.log

Output:
- Raw pattern matches
- Basic counts
- Generic insights
- No format detection
```

### New Behavior
```
>> @./app.log analyze

Output:
- 📋 Format detected: PYTHON
- 📈 Formatted summary with emojis
- 🔍 Grouped issues by severity
- 💡 Specific root causes
- ✅ Actionable resolutions
- 🤖 AI-powered analysis
```

## Benefits

1. **Faster Diagnosis**: Immediate identification of issues
2. **Better Understanding**: Format-aware analysis
3. **Actionable Insights**: Specific resolution steps
4. **Consistent Experience**: Works like other agents (@reference)
5. **Production Ready**: Handles large log files (5000 lines)
6. **Format Agnostic**: Works with any text-based logs

## Tips

1. **Use @ for file selection**: Just like OpenAPI agent
2. **Check recent logs first**: Most relevant for current issues
3. **Review all severities**: Warnings can indicate future problems
4. **Follow recommendations**: AI suggestions are context-aware
5. **Combine with monitoring**: Use for incident response

## Troubleshooting

### No file specified error
Make sure to use `@` to reference the log file:
```
❌ analyze logs
✅ @./app.log analyze
```

### File not found
Verify the path is correct:
```
✅ @./sample_app.log analyze          # Relative path
✅ @/var/log/syslog analyze           # Absolute path
```

### No issues found
```
## ✅ Log Health: GOOD

No errors, warnings, or critical issues detected.
The application appears to be running normally.
```

## Future Enhancements

Planned features:
- Real-time log tailing
- Multi-file analysis
- Custom pattern definitions
- Historical trend analysis
- Alert threshold configuration
- Export analysis reports

## Examples

### Test with Sample Log

```bash
# Terminal
$ poetry run seekcli

# In the app
>> @./tests/sample_app.log analyze this log
```

You'll see:
- Format detected: Application Log
- 16 issues found
- Breakdown: 3 critical, 7 errors, 6 warnings
- Detailed analysis with causes and fixes

### Production Use Case

```
>> @/var/log/application/prod-api.log check for errors
```

Identifies:
- Production incidents
- Performance bottlenecks
- Security threats
- Resource issues
- With specific action items

---

The enhanced log analyzer transforms raw log files into actionable intelligence with AI-powered analysis and formatted recommendations! 🚀
