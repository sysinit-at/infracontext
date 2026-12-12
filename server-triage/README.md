# Server Triage Plugin for Claude Code

A first-responder plugin for Linux server issues. Executes diagnostic checks via SSH using **Brendan Gregg's USE Method** (Utilization, Saturation, Errors) for systematic performance analysis.

## Features

- **Parallel Diagnostics**: Run multiple checks simultaneously for fast triage
- **USE Method**: Systematic analysis of CPU, Memory, Storage I/O, Storage Capacity, and Network
- **Multi-Server Support**: Triage multiple servers at once with cross-tier correlation
- **OS-Aware**: Supports Debian/Ubuntu and RHEL/CentOS/Fedora families
- **Privilege-Aware**: Adapts commands based on root, sudo, or unprivileged access
- **Container Support**: Docker and Podman diagnostics including Quadlets
- **Change Detection**: Identifies recent system changes that may correlate with issues
- **Read-Only**: All commands are safe, read-only diagnostics

## Quick Start

```bash
# Single server triage
/triage myserver "high CPU usage"

# Multiple servers
/triage "web01 app01 db01" "502 errors"
```

## Installation

### Prerequisites

1. **SSH Access**: You need SSH key-based authentication to target servers
2. **SSH Config** (recommended): Configure hosts in `~/.ssh/config` for easy access

Example `~/.ssh/config`:
```
Host webserver
    HostName 192.168.1.100
    User admin
    IdentityFile ~/.ssh/id_ed25519

Host dbserver
    HostName 192.168.1.101
    User admin
    IdentityFile ~/.ssh/id_ed25519
```

### Installation with Infracontext

Install [Infracontext](https://github.com/sysinit-at/infracontext#installation), then run
`ic init` in your environment repository. It links the bundled `/triage` command for Claude Code.
Verify that the command appears in `/help`.

## Usage

### Basic Syntax

```
/triage <target> "<issue description>"
```

- **target**: SSH hostname (from ~/.ssh/config) or `user@host` format
- **issue description**: Brief description of the problem you're investigating

### Examples

```bash
# Health check
/triage prod-web-01 "routine health check"

# Performance issue
/triage db-master "queries running slow since yesterday"

# Network problems
/triage api-server "connection timeouts to external services"

# Container issues
/triage docker-host "containers keep restarting"

# Multi-server investigation
/triage "lb01 app01 app02 db01" "intermittent 502 errors"
```

### What Happens During Triage

1. **Connectivity Check**: Validates SSH access, detects OS and privilege level
2. **Issue Analysis**: AI analyzes your description to determine relevant checks
3. **Core Diagnostics** (always run):
   - CPU utilization, saturation, and errors
   - Memory utilization, saturation, and errors
   - Storage I/O utilization, saturation, and errors
   - Storage capacity (filesystems and inodes)
   - Recent changes (packages, config, reboots)
4. **Issue-Specific Checks** (based on your description):
   - Network diagnostics
   - Log analysis
   - Container health
   - Process inspection
5. **Summary**: Severity-rated findings with recommendations

### Understanding the Output

The triage produces findings rated by severity:

| Severity | Meaning | Action Required |
|----------|---------|-----------------|
| **CRITICAL** | Immediate attention needed | Investigate immediately |
| **WARNING** | Should be investigated | Schedule investigation |
| **OK** | No issues found | No action needed |
| **INFO** | Informational | For context only |

Example output:
```
═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: prod-web-03
═══════════════════════════════════════════════════════════════

CRITICAL (1):
  • CPU load 12.4 on 4-core system (3.1x threshold exceeded)

WARNING (3):
  • Memory at 84% utilization
  • Disk I/O wait at 34%
  • 23 upstream timeout errors in nginx logs

OK (2):
  • Filesystem capacity normal (67%)
  • No OOM events detected

LIKELY ROOT CAUSE:
Backend service is slow/unresponsive, causing nginx workers to block
and CPU load to spike from queued requests.

RECOMMENDED NEXT STEPS:
1. Check health of backend service
2. Review backend service logs
3. Consider restarting backend if unresponsive
```

## Diagnostic Categories

### Core Checks (Always Run)

#### CPU (USE Method)
- **Utilization**: Overall CPU usage (user + system time)
- **Saturation**: Run queue length, load averages vs core count
- **Errors**: Machine Check Exceptions (MCE)

Thresholds:
| Metric | OK | WARNING | CRITICAL |
|--------|-----|---------|----------|
| Utilization | <70% | 70-90% | >90% |
| I/O Wait | <20% | 20-40% | >40% |
| Load (1m) | < cores | > 2x cores | > 4x cores |

#### Memory (USE Method)
- **Utilization**: Memory used vs available
- **Saturation**: Swap activity (si/so), OOM events
- **Errors**: ECC/hardware memory errors

Thresholds:
| Metric | OK | WARNING | CRITICAL |
|--------|-----|---------|----------|
| Available | >20% | 10-20% | <10% |
| Swap Used | <50% | 50-80% | >80% |
| OOM Events | 0 | any | multiple |

#### Storage I/O (USE Method)
- **Utilization**: Disk busy percentage
- **Saturation**: Queue depth, await times
- **Errors**: I/O errors, SMART status

Thresholds:
| Metric | OK | WARNING | CRITICAL |
|--------|-----|---------|----------|
| %Util | <70% | 70-90% | >90% |
| Await | <10ms | 10-50ms | >50ms |

#### Storage Capacity
- Filesystem usage percentage
- Inode usage percentage
- Mount health (read-only mounts)

Thresholds:
| Metric | OK | WARNING | CRITICAL |
|--------|-----|---------|----------|
| Used | <80% | 80-90% | >90% |
| Inodes | <80% | 80-90% | >90% |

#### Recent Changes
- Package updates (apt/dnf history)
- Configuration changes (etckeeper if available)
- Service restarts
- System reboots
- Kernel mismatches

### Issue-Specific Checks

These run automatically based on keywords in your issue description:

| Keywords | Additional Checks |
|----------|-------------------|
| network, timeout, connection, DNS | Network checker |
| error, failed, crash, exception | Log analyzer |
| docker, container, podman | Container checker |
| process, zombie, service | Process checker |

## Multi-Server Triage

When investigating distributed system issues, triage multiple servers at once:

```bash
/triage "proxy01 app01 app02 db01" "slow response times"
```

### Cross-Tier Correlation

The plugin correlates findings across servers to identify the root cause:

```
CROSS-TIER ANALYSIS:

proxy01 → app01/app02:
  WARNING: 847 upstream timeouts to app01:8080 in last hour
  OK: 12 upstream timeouts to app02:8080 in last hour
  → app01 appears to be the bottleneck

app01 (likely root cause):
  CRITICAL: CPU load 8.2 on 2-core system
  CRITICAL: 94% memory utilization
  WARNING: MySQL connection pool exhausted

app02:
  OK: All metrics normal

db01 (inferred from app servers):
  INFERRED: Database may be slow
  Evidence: Both app servers show MySQL connection wait times >5s
```

### Partial Access

If some servers are inaccessible, the plugin infers their state from available data:

```
Servers: proxy01 ✓, app01 ✓, db01 ✗ (no access)

db01 (inferred):
  Evidence: app01 shows MySQL timeouts
  Recommendation: Gain access to db01 for direct analysis
```

## Container Diagnostics

### Supported Runtimes

| Runtime | Detection | Features |
|---------|-----------|----------|
| Docker | `docker --version` | ps, stats, logs, compose |
| Podman | `podman --version` | ps, stats, logs, quadlets |

### Container Checks

- Container status (running, exited, restarting)
- Resource usage (CPU%, Memory%)
- Health check status
- Restart counts
- OOM kills
- Recent logs from problem containers

### Quadlet Support (Podman + systemd)

For Podman quadlets, the plugin checks:
- `/etc/containers/systemd/*.container` files
- Corresponding systemd service status
- Service logs via journalctl

## Privilege Levels

The plugin adapts to your access level:

| Level | Detection | Behavior |
|-------|-----------|----------|
| **root** | `id -u` = 0 | Full access to all commands |
| **sudo** | `sudo -n true` works | Prefixes privileged commands with sudo |
| **user** | Neither of above | Uses unprivileged alternatives |

### Unprivileged Limitations

When running as unprivileged user:

| Command | Full Access | Unprivileged |
|---------|-------------|--------------|
| `ss -tulpn` | Shows process names | No process names |
| `dmesg` | Full kernel buffer | May be restricted |
| `journalctl` | All system logs | User's logs only |
| Container commands | All containers | Own containers only |

The plugin notes these limitations in its output:
```
[memory-checker] ✓ Complete (limited: unprivileged user)
  OK: Memory usage normal (based on /proc/meminfo)
  INFO: Process-level memory details unavailable without root
```

## Supported Operating Systems

| Distribution | Minimum Version | Notes |
|--------------|-----------------|-------|
| Debian | 11 (Bullseye) | Primary target |
| Ubuntu | 20.04 LTS | Primary target |
| RHEL | 8 | Enterprise target |
| CentOS Stream | 8 | RHEL-compatible |
| AlmaLinux | 8 | RHEL-compatible |
| Rocky Linux | 8 | RHEL-compatible |
| Fedora | 38+ | Latest features |

### OS-Specific Behavior

| Feature | Debian/Ubuntu | RHEL/CentOS |
|---------|---------------|-------------|
| Package history | `/var/log/apt/history.log` | `dnf history` |
| System log | `/var/log/syslog` | `/var/log/messages` |
| Package manager | apt | dnf/yum |

## Follow-up Investigation

After the initial triage, you can request deeper investigation:

```
User: /triage webserver "slow responses"
[... triage output ...]

User: Check the nginx logs specifically

User: Show me the top 10 processes by memory

User: What's using all the disk I/O?
```

## Generating Reports

Request a full markdown report for documentation:

```
User: Generate a report from this triage
```

The report includes:
- Executive summary
- All findings by severity
- USE metrics tables
- Commands executed
- Recommendations
- Raw output (collapsible)

## Safety & Security

### Read-Only Guarantee

**All commands are read-only.** The plugin will NEVER:
- Modify system state
- Restart services
- Kill processes
- Write to disk on remote systems
- Execute destructive commands

### Sensitive Data

The plugin avoids capturing:
- Passwords or keys
- Environment variables with secrets
- Full configuration files that might contain credentials

### SSH Security

- Uses `BatchMode=yes` to prevent password prompts
- Respects your `~/.ssh/config` settings
- Supports SSH jump hosts via ProxyJump
- 10-second connection timeout

## Troubleshooting

### "Permission denied" on SSH

Ensure your SSH key is authorized:
```bash
ssh-copy-id user@server
```

Or verify your key is added to ssh-agent:
```bash
ssh-add -l
```

### "Command not found" errors

Some diagnostic tools may not be installed. The plugin gracefully handles missing tools and uses alternatives when available.

Common packages to install for full functionality:
```bash
# Debian/Ubuntu
apt install sysstat procps net-tools

# RHEL/CentOS
dnf install sysstat procps-ng net-tools
```

### Timeout errors

If connections are slow:
1. Check network connectivity to the server
2. Verify the server isn't overloaded
3. Check for firewall rules blocking SSH

### Container commands fail

Ensure you have access to the container runtime:
- Docker: User must be in `docker` group or use sudo
- Podman: Works rootless for your own containers

## Reference

### USE Method Resources

- [Brendan Gregg's USE Method](https://www.brendangregg.com/usemethod.html)
- [Linux Performance Checklist](https://www.brendangregg.com/USEmethod/use-linux.html)

### Plugin Files

```
server-triage/
├── .claude-plugin/plugin.json   # Plugin manifest
├── commands/triage.md           # Main /triage command
├── agents/                      # Diagnostic agents
│   ├── connectivity-checker.md
│   ├── cpu-checker.md
│   ├── memory-checker.md
│   ├── storage-io-checker.md
│   ├── storage-capacity-checker.md
│   ├── changes-checker.md
│   ├── network-checker.md
│   ├── log-analyzer.md
│   ├── process-checker.md
│   ├── container-checker.md
│   ├── issue-analyzer.md
│   └── report-generator.md
├── resources/
│   └── use-commands.md          # USE method reference
└── docs/
    └── server-triage-prd.md     # Product requirements
```

## License

MIT License - See LICENSE file for details.

## Contributing

Contributions welcome! Please ensure all diagnostic commands remain read-only.
