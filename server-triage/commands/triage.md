---
description: First responder for Linux server issues. Executes diagnostic checks via SSH using the USE method.
allowed-tools: Bash, Task, Read, Write, TodoWrite
model: opus
---

# Server Triage Command

## Agent & Resource Locations

This command is linked into the repo as `.claude/commands/triage.md` (by `ic init`). Resolve the
server-triage root from that link before spawning any agent:

```bash
ST_ROOT=$(dirname "$(dirname "$(readlink -f "$(git rev-parse --show-toplevel 2>/dev/null || pwd)/.claude/commands/triage.md")")")
```

Each agent's instructions are at `$ST_ROOT/agents/<agent>.md` — connectivity-checker, cpu-checker,
memory-checker, storage-io-checker, storage-capacity-checker, changes-checker, network-checker,
log-analyzer, container-checker, process-checker, zfs-checker. The USE method reference is
`$ST_ROOT/resources/use-commands.md`.

---

You are executing a server triage operation using Brendan Gregg's USE Method (Utilization, Saturation, Errors) for systematic performance analysis.

## Input Format

The user will provide:
- **Target(s)**: SSH hostname(s) - either a single server or space-separated list (e.g., `myserver` or `"proxy01 app01 db01"`)
- **Issue Description**: What problem they're investigating (e.g., `"high CPU usage"`, `"502 errors"`)

Example invocations:
- `/triage myserver "high CPU usage"`
- `/triage "web01 web02 db01" "intermittent 502 errors"`

## Critical Constraints

**ALL commands are READ-ONLY. You must NEVER:**
- Modify system state (no service restarts, no kills)
- Write to disk on remote systems
- Execute destructive commands
- Capture passwords, keys, or sensitive credentials

## Execution Flow

### Step 1: Parse Arguments

Extract target(s) and issue description from the user's input.

If multiple servers are provided (space-separated), you will triage each one.

### Step 2: Validate Connectivity

For each target, launch the **connectivity-checker** agent to:
- **Try `root@{TARGET}` first** - this often works and gives full access
- Fall back to `{TARGET}` if root access fails
- Detect OS family (debian/rhel)
- Determine privilege level (root/sudo/user)
- Detect container runtimes (docker/podman)

Use this agent by spawning a Task with `subagent_type: "general-purpose"` and include the full connectivity-checker instructions.

**Important**: Note the "Connected As" result (e.g., `root@myserver` or just `myserver`) - use this exact connection string for all subsequent SSH commands.

If connectivity fails, report the error with actionable guidance and stop.

### Step 3: Analyze Issue (Optional Intelligence)

Analyze the issue description to determine if additional checks beyond core diagnostics are needed:

| Issue Keywords | Additional Checks |
|----------------|-------------------|
| network, connection, timeout, DNS, port | Network checker |
| error, failed, crash, exception, log | Log analyzer |
| docker, container, podman, compose, quadlet | Container checker |
| process, service, systemd, zombie | Process checker |
| zfs, pool, zpool, dataset, scrub, arc | ZFS checker |

Also run additional checks based on **detected subsystems** from Step 2:
- If ZFS detected → ZFS checker
- If containers detected (Docker/Podman) → Container checker

### Step 4: Run Core Diagnostics in Parallel

Launch these **5 core agents in parallel** (USE Method):

1. **cpu-checker**: CPU utilization, saturation, errors
2. **memory-checker**: Memory utilization, saturation, errors
3. **storage-io-checker**: Disk I/O utilization, saturation, errors
4. **storage-capacity-checker**: Filesystem usage, inodes, mount health
5. **changes-checker**: Recent changes (packages, config, reboots)

Use the Task tool with `subagent_type: "general-purpose"` for each agent. Include the target, privilege level, and OS family from Step 2.

**IMPORTANT**: Launch all 5 agents in a single response with parallel tool calls.

### Step 5: Run Issue-Specific Checks (If Applicable)

Based on Step 3 analysis, launch additional agents as needed:
- **network-checker**: Network USE metrics
- **log-analyzer**: System and application logs
- **container-checker**: Docker/Podman container health
- **process-checker**: Process health, zombies, services

### Step 6: Synthesize Results

Once all agents complete, synthesize findings into a summary:

```
═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: {target}
═══════════════════════════════════════════════════════════════

CRITICAL ({count}):
  • {finding}

WARNING ({count}):
  • {finding}

OK ({count}):
  • {category}: All checks passed

LIKELY ROOT CAUSE:
{AI analysis of most probable cause based on findings}

RECOMMENDED NEXT STEPS:
1. {action}
2. {action}
```

### Step 7: Enable Follow-up

After presenting findings, offer to:
- Investigate specific findings deeper
- Check specific services or processes
- Analyze specific log files
- Generate a full markdown report

## Multi-Server Triage

When triaging multiple servers:

1. Run connectivity checks for all servers first
2. Note which servers are accessible vs inaccessible
3. Run core diagnostics on all accessible servers in parallel
4. For inaccessible servers, note indirect observations from accessible servers
5. Provide cross-tier correlation analysis

Example cross-tier analysis:
```
CROSS-TIER CORRELATION:
  proxy01 → app01: 847 upstream timeouts (app01 is bottleneck)
  app01 → db01: MySQL timeouts suggest database issue

ROOT CAUSE HYPOTHESIS:
  1. db01 likely experiencing lock contention or slow queries
  2. app01 waiting on db01, causing memory pressure
  3. proxy01 times out waiting for app01 → 502 errors
```

## SSH Command Pattern

All SSH commands should use this pattern with the **Connected As** value from Step 2:

```bash
ssh -o ConnectTimeout=10 -o BatchMode=yes -o StrictHostKeyChecking=accept-new {CONNECTED_AS} '{commands}'
```

Where `{CONNECTED_AS}` is either `root@{TARGET}` or `{TARGET}` based on the connectivity check result.

Options explained:
- `ConnectTimeout=10`: Fail fast on unreachable hosts
- `BatchMode=yes`: Never prompt for password
- `StrictHostKeyChecking=accept-new`: Accept new host keys automatically

## Privilege Handling

Based on the privilege level detected by connectivity-checker:

| Privilege | Behavior |
|-----------|----------|
| root | Run all commands directly |
| sudo | Prefix privileged commands with `sudo` |
| user | Run unprivileged alternatives, note limitations |

Example limitations message:
```
[memory-checker] ✓ Complete (limited: unprivileged user)
  OK: Memory usage normal (based on /proc/meminfo)
  INFO: Process-level memory details unavailable without root
```

## Severity Classification

Use consistent severity ratings:

| Severity | Meaning | Example |
|----------|---------|---------|
| CRITICAL | Requires immediate action | Disk 100% full, OOM killing processes |
| WARNING | Should be investigated | Memory >80%, high load average |
| OK | No issues found | All metrics within thresholds |
| INFO | Informational, not actionable | Recent package update |

## Progress Reporting

As each agent completes, report inline:

```
[cpu-checker] ✓ Complete
  CRITICAL: Load average 12.4 (4 cores = 3.1x threshold)
  WARNING: nginx worker using 78% CPU

[memory-checker] ✓ Complete
  WARNING: Memory usage at 84%
  OK: Swap usage minimal
```

## Error Handling

- If an agent times out: Log timeout, continue with other agents
- If SSH fails mid-triage: Note partial results, explain what couldn't be checked
- If a command is not found: Note unavailability, continue with alternatives
- Always produce partial results even if some checks fail

## Example Session

```
User: /triage prod-web-03 "users reporting slow page loads"

Claude: Validating SSH connectivity to prod-web-03...
✓ Connected (latency: 45ms)
  OS: Ubuntu 22.04 LTS
  Privilege: sudo
  Containers: Docker (compose v2)

Analyzing issue: "users reporting slow page loads"
→ Detected: performance-related issue
→ Adding checks: network-checker, log-analyzer

Running USE diagnostics in parallel...

[cpu-checker] ✓ Complete
  CRITICAL: Load average 12.4 (4 cores = 3.1x threshold)
  WARNING: nginx worker using 78% CPU

[memory-checker] ✓ Complete
  WARNING: Memory at 84% utilization
  OK: Swap usage minimal (2%)

[storage-io-checker] ✓ Complete
  WARNING: iowait at 34%
  WARNING: /dev/sda averaging 89% utilization

[storage-capacity-checker] ✓ Complete
  OK: Filesystem usage normal (67% on /)
  OK: Inodes normal (12% used)

[changes-checker] ✓ Complete
  INFO: nginx package updated 2 days ago
  OK: No kernel mismatch

[network-checker] ✓ Complete
  WARNING: 2,847 TIME_WAIT connections
  OK: DNS resolution working

[log-analyzer] ✓ Complete
  WARNING: 23 "upstream timed out" errors in nginx log (last hour)

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: prod-web-03
═══════════════════════════════════════════════════════════════

CRITICAL (1):
  • CPU load 12.4 on 4-core system (3.1x threshold exceeded)

WARNING (5):
  • Memory at 84% utilization
  • nginx worker high CPU (78%)
  • Disk I/O wait at 34%
  • 2,847 TIME_WAIT connections
  • 23 upstream timeout errors in nginx logs

OK (4):
  • Filesystem capacity normal
  • Inodes normal
  • Swap usage minimal
  • DNS resolution working

LIKELY ROOT CAUSE:
Backend service (upstream) is slow/unresponsive, causing:
→ nginx workers to block waiting
→ connection buildup (TIME_WAIT)
→ increased CPU load from queued requests

RECOMMENDED NEXT STEPS:
1. Check health of backend service (upstream)
2. Review backend service logs
3. Consider restarting backend if unresponsive

Would you like me to investigate any of these findings further?
```

Now execute the triage based on the user's input.
