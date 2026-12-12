# Server Triage Plugin - PRD & Implementation Plan

## Document Info

| Field | Value |
|-------|-------|
| Status | Draft |
| Created | 2026-01-08 |
| Target Platform | Claude Code Plugin |
| Methodology | Based on Brendan Gregg's USE Method |

---

## 1. Executive Summary

### 1.1 Problem Statement

When a Linux server issue is reported, engineers spend significant time running diagnostic commands manually, often in sequence, before identifying the root cause. This initial triage phase is repetitive, time-consuming, and delays resolution.

### 1.2 Solution

A Claude Code plugin that acts as a "first responder" for Linux server issues. Given a server target and issue description, it automatically executes relevant diagnostic checks in parallel via SSH, analyzes the results, and presents actionable findings.

### 1.3 Key Value Propositions

- **Speed**: Parallel execution of diagnostics reduces triage time from minutes to seconds
- **Consistency**: Standardized checks ensure nothing is overlooked
- **Intelligence**: AI-driven issue analysis adds context-specific checks beyond the baseline
- **Actionability**: Results include severity ratings and recommended next steps

### 1.4 Core Methodology: The USE Method

This plugin is based on **Brendan Gregg's USE Method** - a systematic approach to performance analysis that checks three metrics for every system resource:

| Metric | Definition | Example |
|--------|------------|---------|
| **Utilization** | Average time resource is busy servicing work | CPU at 85% |
| **Saturation** | Degree to which resource has queued work it cannot service | Run queue length > CPU count |
| **Errors** | Count of error events that may degrade performance | Network packet drops |

> "For every resource, check utilization, saturation, and errors."

This methodology identifies approximately 80% of server performance issues with minimal investigative effort by examining physical resources systematically rather than starting with symptoms.

**Resources Covered**:
- CPU (cores, scheduler)
- Memory (capacity, allocation)
- Storage I/O (disks, controllers)
- Storage Capacity (filesystems)
- Network Interfaces
- Network Protocols (TCP/UDP)

### 1.5 Core Constraints

| Constraint | Requirement |
|------------|-------------|
| **Read-Only** | ALL commands must be read-only. No modifications to system state, no writes to disk on remote systems, no service restarts. |
| **Non-Destructive** | No commands that could cause system load or instability (e.g., unbounded `find /`) |
| **No Secrets** | Never capture passwords, keys, or sensitive credentials in output |

---

## 2. User Stories

### 2.1 Primary Use Cases

| ID | As a... | I want to... | So that... |
|----|---------|--------------|------------|
| US-1 | SRE | run `/triage prod-db01 "high CPU usage"` | I get immediate diagnostics without typing multiple commands |
| US-2 | DevOps engineer | see which checks are running in real-time | I know the triage is progressing |
| US-3 | On-call engineer | get a severity-rated summary of findings | I can prioritize what to investigate first |
| US-4 | Team lead | receive a structured report | I can share findings in incident channels |
| US-5 | Engineer | drill down on specific findings | I can investigate anomalies deeper |
| US-6 | SRE | triage multiple servers at once | I can diagnose distributed system issues |
| US-7 | On-call engineer | see cross-tier correlations | I can identify which tier is the root cause |
| US-8 | Engineer | get useful insights even without full access | I can work around permission limitations |
| US-9 | DevOps engineer | run triage with unprivileged SSH access | I can diagnose servers where I don't have root |

### 2.2 User Interaction Flow

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. INVOCATION                                                   │
│    User: /triage <target> "<issue description>"                 │
│    Example: /triage web-prod-03 "502 errors spiking"            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. VALIDATION & ANALYSIS                                        │
│    - Validate SSH connectivity to target                        │
│    - AI analyzes issue description                              │
│    - Determine which diagnostic categories apply                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. PARALLEL EXECUTION                                           │
│    - Core checks always run (disk, memory, cpu, process)        │
│    - Issue-specific checks added based on analysis              │
│    - Progress shown inline as agents complete                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. INLINE ANALYSIS                                              │
│    - Each agent reports findings with severity                  │
│    - Anomalies highlighted immediately                          │
│    - Cross-correlation between findings noted                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. INTERACTIVE FOLLOW-UP                                        │
│    - User can request deeper investigation                      │
│    - "Check nginx logs specifically"                            │
│    - "Show me the top 10 processes by memory"                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. STRUCTURED REPORT                                            │
│    - Comprehensive markdown report generated                    │
│    - Includes all findings, commands run, recommendations       │
│    - Suitable for incident documentation                        │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Functional Requirements

### 3.1 SSH Target Handling

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-SSH-1 | Support `~/.ssh/config` host aliases as targets | P0 |
| FR-SSH-2 | Support direct `user@host` format | P0 |
| FR-SSH-3 | Support `user@host:port` for non-standard ports | P1 |
| FR-SSH-4 | Validate SSH connectivity before running checks | P0 |
| FR-SSH-5 | Graceful handling of SSH auth failures with actionable message | P0 |
| FR-SSH-6 | Support SSH jump hosts (ProxyJump) via config | P2 |
| FR-SSH-7 | Timeout handling for unresponsive hosts (30s default) | P1 |

### 3.2 Supported Operating Systems

| Distribution | Minimum Version | Package Manager | Init System | Notes |
|--------------|-----------------|-----------------|-------------|-------|
| **Debian** | 11 (Bullseye) | apt | systemd | Primary target |
| **Ubuntu** | 20.04 LTS | apt | systemd | Primary target |
| **RHEL** | 8 | dnf/yum | systemd | Enterprise target |
| **CentOS** | 8 Stream | dnf/yum | systemd | RHEL-compatible |
| **AlmaLinux** | 8 | dnf/yum | systemd | RHEL-compatible |
| **Rocky Linux** | 8 | dnf/yum | systemd | RHEL-compatible |
| **Fedora** | 43+ | dnf | systemd | Latest features |

**Implementation Notes**:
- All targets use systemd; no SysV init support required
- Commands must handle both apt-based and dnf/yum-based systems
- Log paths differ: `/var/log/syslog` (Debian/Ubuntu) vs `/var/log/messages` (RHEL family)
- Package names may vary (e.g., `sysstat` available on all, `dstat` may need installation)

### 3.3 Privilege Level Handling

The agent must work with three privilege scenarios without requiring configuration:

| Scenario | Detection | Behavior |
|----------|-----------|----------|
| **Running as root** | `id -u` returns 0 | Run all commands directly |
| **Passwordless sudo** | `sudo -n true` succeeds | Prefix privileged commands with `sudo` |
| **Unprivileged user** | Neither of above | Run unprivileged alternatives, note limitations |

**Privilege Detection Script** (run at connection time):
```bash
if [ "$(id -u)" = "0" ]; then
  echo "PRIV:root"
elif sudo -n true 2>/dev/null; then
  echo "PRIV:sudo"
else
  echo "PRIV:user"
fi
```

**Command Adaptation by Privilege**:

| Command | Root/Sudo | Unprivileged Alternative |
|---------|-----------|--------------------------|
| `ss -tulpn` (show process names) | Full output | `ss -tuln` (no process names) |
| `iptables -L -n` | Full output | Skip (note: firewall rules unavailable) |
| `journalctl -p err` | Full system logs | User's logs only, or skip |
| `dmesg` | Full kernel ring buffer | May be restricted, handle gracefully |
| `cat /proc/*/status` | All processes | Own processes only |
| `lsof` | All open files | Own files only |

**Findings Annotation**:
When running unprivileged, annotate findings with limitations:
```
[memory-checker] ✓ Complete (limited: unprivileged user)
  OK: Memory usage normal (based on /proc/meminfo)
  INFO: Process-level memory details unavailable without root
```

### 3.4 Multi-Server / Distributed System Support

Complex systems often span multiple servers. The agent must support triaging interconnected systems.

#### 3.4.1 System Topology Definition

**Invocation Options**:
```bash
# Single server
/triage web01 "502 errors"

# Multiple servers (space-separated)
/triage "proxy01 app01 app02 db01" "502 errors"

# Named topology (future: from config)
/triage --topology=prod-stack "502 errors"
```

**Server Roles** (detected or specified):
| Role | Typical Services | Key Checks |
|------|------------------|------------|
| `proxy` | nginx, haproxy, traefik | Upstream health, connection counts, error logs |
| `app` | Node.js, Python, Java, PHP-FPM | Process health, memory, CPU, app logs |
| `db` | MySQL, PostgreSQL, MongoDB | Connections, slow queries, replication lag |
| `cache` | Redis, Memcached | Memory usage, hit rates, connections |
| `queue` | RabbitMQ, Kafka | Queue depth, consumer lag |

#### 3.4.2 Multi-Server Execution Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    /triage "proxy01 app01 db01" "slow requests"         │
└─────────────────────────────────────────────────────────────────────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                ▼
            ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
            │  proxy01    │  │   app01     │  │    db01     │
            │  (parallel) │  │  (parallel) │  │  (parallel) │
            └─────────────┘  └─────────────┘  └─────────────┘
                    │                │                │
                    │   Core USE     │   Core USE     │   Core USE
                    │   checks       │   checks       │   checks
                    │   +            │   +            │   +
                    │   proxy-       │   app-         │   db-
                    │   specific     │   specific     │   specific
                    │                │                │
                    └────────────────┼────────────────┘
                                     ▼
                    ┌─────────────────────────────────────┐
                    │      Cross-Server Correlation       │
                    │  • proxy timeouts → app CPU high    │
                    │  • app waits → db slow queries      │
                    │  • Trace request flow across tiers  │
                    └─────────────────────────────────────┘
                                     │
                                     ▼
                    ┌─────────────────────────────────────┐
                    │         Unified Report              │
                    │  Findings grouped by server         │
                    │  Cross-tier correlations highlighted│
                    │  Root cause hypothesis              │
                    └─────────────────────────────────────┘
```

#### 3.4.3 Indirect Observation (Partial Access)

When not all servers are accessible, infer state from available data:

| Missing Server | Indirect Observations From Other Servers |
|----------------|------------------------------------------|
| Database | App server: connection errors, timeouts, pool exhaustion |
| Upstream app | Proxy: upstream timeout logs, 502/504 errors, response times |
| Cache (Redis) | App server: cache miss rates, connection refused errors |
| External API | App logs: timeout errors, retry patterns |

**Example Output**:
```
═══════════════════════════════════════════════════════════════
MULTI-SERVER TRIAGE: prod-stack
Servers: proxy01 ✓, app01 ✓, app02 ✓, db01 ✗ (no access)
═══════════════════════════════════════════════════════════════

CROSS-TIER ANALYSIS:

proxy01 → app01/app02:
  WARNING: 847 upstream timeouts to app01:8080 in last hour
  WARNING: 12 upstream timeouts to app02:8080 in last hour
  → app01 appears to be the bottleneck

app01 (likely root cause):
  CRITICAL: CPU load 8.2 on 2-core system
  CRITICAL: 94% memory utilization
  WARNING: MySQL connection pool exhausted (50/50 connections)

app02:
  OK: All metrics normal

db01 (inferred from app servers):
  INFERRED: Database may be slow
  Evidence: Both app servers show MySQL connection wait times >5s
  Recommendation: Gain access to db01 for direct analysis
```

### 3.5 Container Runtime Support

Target servers are often container virtualization hosts running OCI containers. The agent must detect and diagnose containerized workloads.

#### 3.5.1 Supported Container Runtimes

| Runtime | Orchestration | Detection | Notes |
|---------|---------------|-----------|-------|
| **Podman** | Manual | `podman --version` | Rootless or rootful |
| **Podman** | systemd (direct) | `systemctl list-units 'podman-*'` | Container as systemd unit |
| **Podman** | Quadlets | `ls /etc/containers/systemd/` | .container, .pod files |
| **Docker** | Manual | `docker --version` | Requires daemon |
| **Docker** | docker compose | `docker compose version` | Preferred (v2) |
| **Docker** | docker-compose | `docker-compose --version` | Fallback (v1) |

#### 3.5.2 Container Runtime Detection Script

```bash
# Detect container runtimes (run during connectivity check)
echo "===CONTAINER_RUNTIME==="

# Podman
if command -v podman &>/dev/null; then
  echo "PODMAN:$(podman --version 2>/dev/null | head -1)"
  # Check for quadlets
  if [ -d /etc/containers/systemd ] && ls /etc/containers/systemd/*.container &>/dev/null 2>&1; then
    echo "PODMAN_QUADLETS:yes"
  fi
  # Check for podman systemd units
  if systemctl list-units --type=service 'podman-*' --no-pager 2>/dev/null | grep -q podman; then
    echo "PODMAN_SYSTEMD:yes"
  fi
fi

# Docker
if command -v docker &>/dev/null; then
  echo "DOCKER:$(docker --version 2>/dev/null | head -1)"
  # Check compose variant (prefer v2)
  if docker compose version &>/dev/null 2>&1; then
    echo "DOCKER_COMPOSE:v2"
  elif command -v docker-compose &>/dev/null; then
    echo "DOCKER_COMPOSE:v1"
  fi
fi
```

#### 3.5.3 Container Diagnostics (USE Method Applied to Containers)

| Check | Podman Command | Docker Command |
|-------|----------------|----------------|
| **List containers** | `podman ps -a --format json` | `docker ps -a --format json` |
| **Container stats** | `podman stats --no-stream --format json` | `docker stats --no-stream --format json` |
| **Container inspect** | `podman inspect <id>` | `docker inspect <id>` |
| **Container logs** | `podman logs --tail 100 <id>` | `docker logs --tail 100 <id>` |
| **Container health** | `podman healthcheck run <id>` | `docker inspect --format='{{.State.Health}}' <id>` |

**Compose/Orchestration Status**:
```bash
# Docker Compose (try v2 first, fallback to v1)
docker compose ps --format json 2>/dev/null || docker-compose ps 2>/dev/null

# Podman Quadlets (systemd-managed containers)
systemctl list-units --type=service --all 'podman-*' --no-pager
ls -la /etc/containers/systemd/*.container 2>/dev/null
```

#### 3.5.4 Container-Level USE Metrics

| USE Metric | Container Check | Host Impact |
|------------|-----------------|-------------|
| **CPU Utilization** | `stats` → CPUPerc | Maps to host CPU |
| **CPU Saturation** | `stats` → throttled periods | Container CPU limits hit |
| **Memory Utilization** | `stats` → MemPerc | Container memory vs limit |
| **Memory Saturation** | OOM kills in container | `dmesg \| grep -i 'killed process'` |
| **Network I/O** | `stats` → NetIO | Container network throughput |
| **Block I/O** | `stats` → BlockIO | Container disk activity |

#### 3.5.5 Container-Specific Findings

| Finding | Severity | Evidence |
|---------|----------|----------|
| Container OOM killed | CRITICAL | `dmesg` shows OOM, container restarted |
| Container restart loop | CRITICAL | Restart count high, uptime < 5min |
| Container CPU throttled | WARNING | Throttled periods in cgroup stats |
| Container memory near limit | WARNING | MemPerc > 90% of limit |
| Unhealthy container | WARNING | Health check failing |
| Container exited non-zero | WARNING | Exit code != 0 |
| Orphaned volumes | INFO | Volumes not attached to containers |

#### 3.5.6 Quadlet-Specific Checks (Podman + systemd)

```bash
# List quadlet-managed containers
ls /etc/containers/systemd/*.container 2>/dev/null

# Check quadlet service status
for f in /etc/containers/systemd/*.container; do
  unit=$(basename "$f" .container)
  systemctl is-active "$unit" 2>/dev/null
  systemctl is-failed "$unit" 2>/dev/null
done

# View quadlet logs via journalctl
journalctl -u <quadlet-unit> --since "1 hour ago" --no-pager | tail -50
```

### 3.6 Recent Changes Detection

A key troubleshooting principle: **"What changed?"** - Issues often correlate with recent system modifications. The agent should detect and report recent changes.

#### 3.6.1 Change Categories to Detect

| Category | Detection Method | Timeframe |
|----------|------------------|-----------|
| Package updates | apt/dnf/yum history | Last 7 days |
| Config changes (etckeeper) | `git log` in /etc | Last 7 days |
| Config changes (no VCS) | `find /etc -mtime` | Last 24-48 hours |
| Service restarts | `systemctl` + journalctl | Last 24 hours |
| System reboots | `last reboot`, uptime | Last 7 days |
| Container image updates | docker/podman image history | Last 7 days |
| Kernel updates | Compare running vs installed | Current |
| User logins | `last` | Last 7 days |

#### 3.6.2 Package Update History

**Debian/Ubuntu (apt)**:
```bash
# Recent package operations
cat /var/log/apt/history.log | grep -A 5 "Start-Date: $(date +%Y-%m)" | tail -50
# Or parse by date range
zcat /var/log/apt/history.log*.gz 2>/dev/null | cat - /var/log/apt/history.log 2>/dev/null | \
  grep -E "^(Start-Date|Commandline|Install|Upgrade|Remove)" | tail -100

# Recently upgraded packages
grep "Upgrade:" /var/log/apt/history.log | tail -20

# dpkg log (more detailed)
grep " install \| upgrade " /var/log/dpkg.log | tail -30
```

**RHEL/Fedora (dnf/yum)**:
```bash
# Recent transactions
dnf history list --reverse 2>/dev/null | tail -20 || \
  yum history list 2>/dev/null | tail -20

# Details of recent transaction
dnf history info last 2>/dev/null || yum history info last 2>/dev/null

# What changed in last 7 days
rpm -qa --last | head -30
```

#### 3.6.3 Configuration Changes (etckeeper)

```bash
# Check if etckeeper is in use
if [ -d /etc/.git ]; then
  echo "ETCKEEPER:active"

  # Recent commits (config changes)
  git -C /etc log --oneline --since="7 days ago" --no-pager 2>/dev/null | head -20

  # What files changed recently
  git -C /etc log --name-only --since="7 days ago" --no-pager 2>/dev/null | \
    grep -v "^commit\|^Author\|^Date\|^$\|^    " | sort -u | head -30

  # Show recent diffs (summarized)
  git -C /etc diff --stat HEAD~5..HEAD 2>/dev/null | tail -20

  # Uncommitted changes (pending)
  git -C /etc status --short 2>/dev/null
else
  echo "ETCKEEPER:not_found"

  # Fallback: find recently modified config files
  find /etc -type f -mtime -2 -ls 2>/dev/null | \
    grep -v '/etc/mtab\|/etc/resolv.conf\|/etc/hosts' | \
    head -30
fi
```

#### 3.6.4 Service and System Changes

```bash
# Recent service restarts (from journal)
journalctl --since "24 hours ago" --no-pager 2>/dev/null | \
  grep -iE 'started|stopped|restarting|reloaded' | \
  grep -v 'session\|user@' | tail -30

# Recent reboots
last reboot | head -10

# Current uptime
uptime -s 2>/dev/null || uptime

# Kernel mismatch (reboot pending?)
RUNNING=$(uname -r)
INSTALLED=$(ls -t /boot/vmlinuz-* 2>/dev/null | head -1 | sed 's|/boot/vmlinuz-||')
if [ "$RUNNING" != "$INSTALLED" ]; then
  echo "KERNEL_MISMATCH: running=$RUNNING installed=$INSTALLED (reboot pending?)"
fi

# Failed units that recently changed state
journalctl --since "24 hours ago" --no-pager -p err 2>/dev/null | \
  grep -iE 'failed|error.*service' | tail -20
```

#### 3.6.5 Container Image Changes

```bash
# Docker: recently pulled/updated images
docker images --format "{{.Repository}}:{{.Tag}}\t{{.CreatedSince}}" 2>/dev/null | \
  grep -E 'hours|days' | head -20

# Podman: recently pulled/updated images
podman images --format "{{.Repository}}:{{.Tag}}\t{{.Created}}" 2>/dev/null | head -20

# Compare running container image to latest
# (detect if container is running old image)
for c in $(docker ps -q 2>/dev/null); do
  IMAGE=$(docker inspect --format '{{.Config.Image}}' "$c")
  CURRENT=$(docker inspect --format '{{.Image}}' "$c" | cut -c8-19)
  LATEST=$(docker images --format '{{.ID}}' "$IMAGE" 2>/dev/null | cut -c8-19)
  if [ "$CURRENT" != "$LATEST" ]; then
    echo "STALE_IMAGE: container=$(docker inspect --format '{{.Name}}' $c) needs restart"
  fi
done 2>/dev/null
```

#### 3.6.6 Recent Changes Findings

| Finding | Severity | Trigger |
|---------|----------|---------|
| Package updated in last 24h | INFO | Any package change |
| Config changed in last 24h (etckeeper) | INFO | Git commit in /etc |
| Service restarted in last hour | INFO | systemd restart event |
| System rebooted in last 24h | INFO | `last reboot` shows recent |
| Kernel mismatch (reboot pending) | WARNING | Running != installed kernel |
| Failed service after recent change | WARNING | Temporal correlation |
| Container running stale image | INFO | Image ID mismatch |

#### 3.6.7 Change Correlation

The agent should correlate recent changes with the reported issue:

```
Example correlation:
  Issue: "nginx returning 502 since this morning"

  Recent changes detected:
    • 08:15 - Package upgraded: nginx 1.24.0-1 → 1.24.0-2
    • 08:15 - etckeeper commit: "auto-commit after apt"
    • 08:16 - Service restarted: nginx.service

  → LIKELY CAUSE: nginx package update at 08:15
  → RECOMMENDATION: Review nginx changelog, check config compatibility
```

### 3.7 Diagnostic Categories (USE Method)

#### 3.7.1 Core Checks - USE Matrix (Always Run)

Each resource is checked for **U**tilization, **S**aturation, and **E**rrors:

| Resource | Utilization | Saturation | Errors |
|----------|-------------|------------|--------|
| **CPU** | `vmstat 1 3` (us+sy+st), `mpstat -P ALL 1` | `vmstat 1` (r > CPU count), run queue | `dmesg` (MCE events) |
| **Memory** | `free -m`, `/proc/meminfo`, `vmstat` | `vmstat 1` (si/so swapping), OOM events | `dmesg \| grep -i memory` |
| **Storage I/O** | `iostat -xz 1 3`, `sar -d` | `iostat` (avgqu-sz), await times | `/sys/devices/**/ioerr_cnt` |
| **Storage Capacity** | `df -h`, `df -i` | Near 100% = saturated | `dmesg` (filesystem errors) |
| **Network** | `sar -n DEV 1`, `ip -s link`, `/proc/net/dev` | `netstat -s` (retransmits), `ss -s` | `ip -s link` (errors), `netstat -s` |

**Detailed Command Mapping**:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ CPU                                                                             │
├───────────────┬─────────────────────────────────────────────────────────────────┤
│ Utilization   │ vmstat 1 3         → us, sy, id, wa, st columns                 │
│               │ mpstat -P ALL 1 3  → per-CPU breakdown                          │
│               │ top -bn1 | head    → per-process CPU                            │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Saturation    │ vmstat 1 3         → 'r' column (run queue) > nproc = saturated │
│               │ cat /proc/loadavg  → load averages vs core count                │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Errors        │ dmesg | grep -iE 'mce|machine check'                            │
│               │ journalctl -k | grep -i error                                   │
└───────────────┴─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ MEMORY                                                                          │
├───────────────┬─────────────────────────────────────────────────────────────────┤
│ Utilization   │ free -m                    → used vs available                  │
│               │ cat /proc/meminfo          → detailed breakdown                 │
│               │ vmstat 1 3                 → free, buff, cache columns          │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Saturation    │ vmstat 1 3                 → si/so (swap in/out) > 0 = swapping │
│               │ sar -B 1 3                 → pgscank/pgscand (page scanning)    │
│               │ dmesg | grep -i 'oom\|killed' → OOM killer activity             │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Errors        │ dmesg | grep -iE 'memory|ecc|dimm'                              │
│               │ journalctl -k | grep -i 'memory\|ecc'                           │
└───────────────┴─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ STORAGE I/O                                                                     │
├───────────────┬─────────────────────────────────────────────────────────────────┤
│ Utilization   │ iostat -xz 1 3             → %util column per device            │
│               │ sar -d 1 3                 → device utilization                 │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Saturation    │ iostat -xz 1 3             → avgqu-sz (queue size), await (ms)  │
│               │ vmstat 1 3                 → 'b' column (blocked processes)     │
│               │ cat /proc/diskstats        → queue depths                       │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Errors        │ dmesg | grep -iE 'error|fail|i/o'                               │
│               │ cat /sys/block/*/device/ioerr_cnt 2>/dev/null                   │
│               │ smartctl -a /dev/sda (if available, requires root)              │
└───────────────┴─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ STORAGE CAPACITY                                                                │
├───────────────┬─────────────────────────────────────────────────────────────────┤
│ Utilization   │ df -h                      → filesystem usage %                 │
│               │ df -i                      → inode usage %                      │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Saturation    │ 100% utilization = saturated (no capacity saturation metric)    │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Errors        │ mount | grep 'ro,'         → read-only remounts                 │
│               │ dmesg | grep -iE 'ext4|xfs|filesystem'                          │
│               │ journalctl | grep -i 'filesystem\|mount'                        │
└───────────────┴─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ NETWORK INTERFACES                                                              │
├───────────────┬─────────────────────────────────────────────────────────────────┤
│ Utilization   │ sar -n DEV 1 3             → rxkB/s, txkB/s vs bandwidth        │
│               │ ip -s link                 → bytes received/transmitted         │
│               │ cat /proc/net/dev          → interface statistics               │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Saturation    │ netstat -s | grep -i retrans → TCP retransmissions              │
│               │ ss -s                       → socket buffer overflows           │
│               │ ip -s link                  → TX/RX dropped packets             │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Errors        │ ip -s link                  → errors, dropped, overruns         │
│               │ netstat -i                  → interface error counts            │
│               │ ethtool -S eth0             → NIC-level statistics              │
└───────────────┴─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────┐
│ NETWORK PROTOCOL (TCP/UDP)                                                      │
├───────────────┬─────────────────────────────────────────────────────────────────┤
│ Utilization   │ ss -s                       → TCP connections established       │
│               │ cat /proc/net/sockstat      → socket counts by type             │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Saturation    │ ss -s                       → listen queue overflows            │
│               │ netstat -s | grep -i listen → listen drops                      │
│               │ ss -ltn                     → Recv-Q (backlog) values           │
├───────────────┼─────────────────────────────────────────────────────────────────┤
│ Errors        │ netstat -s                  → failed connections, resets        │
│               │ ss -s                       → TCP errors summary                │
└───────────────┴─────────────────────────────────────────────────────────────────┘
```

**Severity Thresholds (USE-based)**:

| Resource | Metric | WARNING | CRITICAL |
|----------|--------|---------|----------|
| CPU | Utilization (us+sy) | >70% sustained | >90% sustained |
| CPU | Saturation (run queue) | r > nproc | r > 2*nproc |
| CPU | iowait | >20% | >40% |
| Memory | Utilization | >80% | >90% |
| Memory | Saturation (swap I/O) | si+so > 0 | si+so > 100/s |
| Storage I/O | Utilization | >70% | >90% |
| Storage I/O | Saturation (await) | >10ms | >50ms |
| Storage Capacity | Utilization | >80% | >90% |
| Network | Saturation (drops) | Any drops | >100 drops/s |
| Network | Errors | Any errors | >10 errors/s |

#### 3.7.2 Issue-Specific Checks (AI-Determined)

| Issue Keywords | Additional Checks Triggered |
|----------------|----------------------------|
| network, connection, timeout, DNS, port | Network agent: connectivity, ports, DNS, firewall, netstat |
| slow, performance, latency | I/O agent: iostat, iotop summary, disk latency |
| error, failed, crash, exception | Log agent: journalctl errors, dmesg, application logs |
| database, mysql, postgres, redis | Service agent: service status, connection count, slow queries |
| web, http, nginx, apache, 502, 504 | Web agent: service status, error logs, upstream health |
| docker, container, podman, compose, quadlet | Container agent: container ps/stats, health, logs, restarts |
| oom, killed, memory, restart loop | Container agent + Memory checker: OOM events, container limits |
| security, auth, permission, denied | Security agent: auth.log, failed logins, permission issues |

### 3.3 Output Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-OUT-1 | Real-time progress indication as agents complete | P0 |
| FR-OUT-2 | Severity-rated findings (CRITICAL/WARNING/OK) | P0 |
| FR-OUT-3 | Inline analysis with each agent's results | P0 |
| FR-OUT-4 | Cross-agent correlation (e.g., high CPU + specific process) | P1 |
| FR-OUT-5 | Follow-up drilldown capability | P0 |
| FR-OUT-6 | Structured markdown report generation | P0 |
| FR-OUT-7 | Commands executed listed in report for reproducibility | P1 |
| FR-OUT-8 | Recommendations based on findings | P1 |

### 3.4 Report Structure

```markdown
# Server Triage Report: {target}

**Generated**: {timestamp}
**Issue**: {original issue description}
**Duration**: {triage duration}

## Executive Summary

{AI-generated 2-3 sentence summary of key findings}

## Findings by Severity

### CRITICAL
- {finding with context}

### WARNING
- {finding with context}

### OK
- {category}: All checks passed

## Detailed Results

### Disk Health
{detailed output and analysis}

### Memory Status
{detailed output and analysis}

...

## Recommendations

1. {actionable recommendation}
2. {actionable recommendation}

## Commands Executed

| Category | Command | Exit Code |
|----------|---------|-----------|
| disk | `df -h` | 0 |
| ... | ... | ... |

## Raw Output

<details>
<summary>Full command outputs</summary>
{collapsible raw outputs}
</details>
```

---

## 4. Technical Architecture

### 4.1 Plugin Structure

```
plugins/server-triage/
├── plugin.json                    # Plugin manifest
├── commands/
│   └── triage.md                  # Main entry point command
├── agents/
│   │
│   │ # Core USE Agents (Phase 1)
│   ├── connectivity-checker.md    # SSH validation + privilege detection + OS detection
│   ├── cpu-checker.md             # CPU: utilization, saturation, errors
│   ├── memory-checker.md          # Memory: utilization, saturation, errors
│   ├── storage-io-checker.md      # Storage I/O: utilization, saturation, errors
│   ├── storage-capacity-checker.md # Storage capacity: utilization, errors
│   ├── changes-checker.md         # Recent changes: packages, config, reboots
│   │
│   │ # Extended Agents (Phase 2)
│   ├── issue-analyzer.md          # AI categorization, determines extra checks
│   ├── network-checker.md         # Network: utilization, saturation, errors
│   ├── process-checker.md         # Process health, zombies, services
│   ├── log-analyzer.md            # System and application logs
│   │
│   │ # Specialized Agents (Phase 3)
│   ├── container-checker.md       # Docker/Podman container health
│   ├── report-generator.md        # Synthesizes final report
│   │
│   │ # Multi-Server Agents (Phase 4)
│   └── topology-analyzer.md       # Cross-server correlation, role detection
│
└── resources/
    ├── use-commands.md            # Reference: USE method commands by resource
    ├── severity-thresholds.md     # Reference: threshold definitions
    ├── os-compatibility.md        # Reference: Debian/Ubuntu vs RHEL command variants
    └── privilege-commands.md      # Reference: root vs unprivileged alternatives
```

### 4.2 Component Interaction

```
┌──────────────────────────────────────────────────────────────────────┐
│                         /triage Command                               │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │ 1. Parse arguments (target, issue description)                 │  │
│  │ 2. Spawn connectivity-checker agent                            │  │
│  │ 3. On success, spawn issue-analyzer agent                      │  │
│  │ 4. Spawn core checker agents in parallel (4 agents)            │  │
│  │ 5. Spawn issue-specific agents in parallel (0-3 agents)        │  │
│  │ 6. Aggregate results, display inline                           │  │
│  │ 7. Enable follow-up interaction                                │  │
│  │ 8. Spawn report-generator agent on completion                  │  │
│  └────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
         │                    │                    │
         │ Task(parallel)     │ Task(parallel)     │ Task
         ▼                    ▼                    ▼
┌─────────────┐    ┌─────────────────────┐    ┌─────────────┐
│ Core Agents │    │ Issue-Specific      │    │ Report      │
│             │    │ Agents              │    │ Generator   │
│ - disk      │    │                     │    │             │
│ - memory    │    │ - network (if net)  │    │ Synthesizes │
│ - cpu       │    │ - log (if errors)   │    │ all results │
│ - process   │    │ - io (if slow)      │    │ into report │
└─────────────┘    └─────────────────────┘    └─────────────┘
         │                    │                    │
         └────────────────────┴────────────────────┘
                              │
                              ▼
                     SSH to target server
```

### 4.3 Agent Design Principles

| Principle | Rationale |
|-----------|-----------|
| **Single responsibility** | Each agent handles one diagnostic category |
| **Self-contained SSH** | Agents execute their own SSH commands, no shared session |
| **Structured output** | Agents return findings in consistent format |
| **Fail gracefully** | Command failures logged but don't abort other checks |
| **Severity classification** | All findings tagged CRITICAL/WARNING/OK/INFO |

### 4.4 SSH Execution Pattern

Each agent executes SSH commands using this pattern:

```bash
# Single command
ssh -o ConnectTimeout=10 -o BatchMode=yes {target} 'df -h'

# Multiple commands in one SSH session (preferred for efficiency)
ssh -o ConnectTimeout=10 -o BatchMode=yes {target} '
  echo "===DF_START==="
  df -h
  echo "===DF_END==="
  echo "===INODES_START==="
  df -i
  echo "===INODES_END==="
'
```

**SSH Options**:
- `ConnectTimeout=10`: Fail fast on unreachable hosts
- `BatchMode=yes`: Never prompt for password (fail if key auth fails)
- Delimiters for parsing multi-command output

### 4.5 Data Flow

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│  Input  │────▶│ Analyze │────▶│ Execute │────▶│ Output  │
└─────────┘     └─────────┘     └─────────┘     └─────────┘
     │               │               │               │
     │               │               │               │
   target        categories       raw data       findings
   issue         to check         from SSH       report
   description   (core+extra)     commands       follow-up
```

---

## 5. Implementation Plan

### 5.1 Phase 1: Foundation (MVP)

**Goal**: Working end-to-end flow with USE-based core checks

**Deliverables**:
- [ ] `plugin.json` manifest
- [ ] `triage.md` command (argument parsing, privilege detection)
- [ ] `connectivity-checker.md` agent (SSH validation + privilege detection)
- [ ] `cpu-checker.md` agent (USE: utilization, saturation, errors)
- [ ] `memory-checker.md` agent (USE: utilization, saturation, errors)
- [ ] `storage-io-checker.md` agent (USE: utilization, saturation, errors)
- [ ] `storage-capacity-checker.md` agent (USE: utilization, errors)
- [ ] `changes-checker.md` agent (packages, config/etckeeper, reboots)
- [ ] Basic inline output (no report generation yet)
- [ ] Privilege-aware command execution (root/sudo/unprivileged)

**Acceptance Criteria**:
- `/triage myserver "test"` validates SSH and runs core checks in parallel
- Privilege level detected and commands adapted accordingly
- Findings displayed with severity ratings (USE-based thresholds)
- Recent changes (packages, config, reboots) detected and reported
- etckeeper history shown if /etc is under version control
- Handles SSH failures gracefully
- Works on Debian 11+, Ubuntu 20.04+, RHEL 8+, Fedora 43+

### 5.2 Phase 2: Intelligence

**Goal**: AI-driven issue analysis and adaptive checks

**Deliverables**:
- [ ] `issue-analyzer.md` agent
- [ ] `network-checker.md` agent
- [ ] `log-analyzer.md` agent
- [ ] `io-checker.md` agent
- [ ] Command logic to spawn issue-specific agents based on analyzer output
- [ ] `severity-thresholds.md` reference resource

**Acceptance Criteria**:
- `/triage myserver "connection timeouts"` automatically includes network checks
- `/triage myserver "slow response"` automatically includes I/O checks
- Issue keywords correctly mapped to additional diagnostic categories

### 5.3 Phase 3: Reporting & Polish

**Goal**: Comprehensive reporting and follow-up capability

**Deliverables**:
- [ ] `report-generator.md` agent
- [ ] Cross-agent finding correlation in command
- [ ] Follow-up drilldown support
- [ ] `container-checker.md` agent
- [ ] `check-commands.md` reference resource

**Acceptance Criteria**:
- Structured markdown report generated after triage
- User can request follow-up investigation
- Report includes all commands executed
- Container checks available for Docker environments

### 5.4 Phase 4: Multi-Server & Advanced Features

**Goal**: Distributed system triage and enhanced configurability

**Deliverables**:
- [ ] Multi-server parallel triage (`/triage "server1 server2 server3"`)
- [ ] Server role detection (proxy, app, db, cache)
- [ ] Cross-server correlation analysis
- [ ] Indirect observation for inaccessible servers
- [ ] `topology-analyzer.md` agent
- [ ] Configurable thresholds via plugin settings
- [ ] Named topology presets (optional)

**Acceptance Criteria**:
- `/triage "proxy01 app01 db01" "slow requests"` runs checks on all servers in parallel
- Cross-tier correlations identified (e.g., proxy timeouts → app CPU → db slow queries)
- Missing servers noted with indirect observations from available servers
- Unified report shows per-server findings and system-wide analysis

---

## 6. Agent Specifications

### 6.1 connectivity-checker.md

```yaml
Purpose: Validate SSH connectivity, detect OS family, and determine privilege level
Tools: [Bash]
Input: target (SSH host alias or user@host)
Output:
  - success: true/false
  - latency_ms: SSH connection time
  - os_family: debian|rhel|unknown
  - os_version: distribution version string
  - privilege: root|sudo|user
  - error: error message if failed
```

**Commands**:
```bash
# All in one SSH session for efficiency
ssh -o ConnectTimeout=10 -o BatchMode=yes {target} '
  echo "===CONN_OK==="

  # OS Detection
  if [ -f /etc/os-release ]; then
    . /etc/os-release
    echo "OS_ID:$ID"
    echo "OS_VERSION:$VERSION_ID"
    echo "OS_PRETTY:$PRETTY_NAME"
  fi

  # Privilege Detection
  if [ "$(id -u)" = "0" ]; then
    echo "PRIV:root"
  elif sudo -n true 2>/dev/null; then
    echo "PRIV:sudo"
  else
    echo "PRIV:user"
  fi

  # Basic system info
  echo "HOSTNAME:$(hostname)"
  echo "KERNEL:$(uname -r)"
  echo "ARCH:$(uname -m)"
  echo "UPTIME:$(uptime -s 2>/dev/null || echo unknown)"
'
```

**OS Family Mapping**:
| `$ID` Value | OS Family | Notes |
|-------------|-----------|-------|
| debian, ubuntu | debian | Use apt, /var/log/syslog |
| rhel, centos, almalinux, rocky, fedora | rhel | Use dnf/yum, /var/log/messages |

### 6.2 disk-checker.md

```yaml
Purpose: Check disk space, inodes, mounts, and storage health
Tools: [Bash, TodoWrite]
Input: target
Output:
  - findings: [{severity, category, message, value, threshold}]
  - raw_output: {df_h, df_i, mount, large_files}
```

**Commands**:
```bash
df -h                                    # Filesystem usage
df -i                                    # Inode usage
mount | grep -E 'ro,|errors='           # Mount problems
findmnt --verify 2>&1 || true           # Mount verification
find /var/log -type f -size +100M 2>/dev/null | head -10  # Large logs
lsblk -o NAME,SIZE,FSUSE%,MOUNTPOINT    # Block device overview
```

**Severity Rules**:
| Metric | WARNING | CRITICAL |
|--------|---------|----------|
| Filesystem usage | >80% | >90% |
| Inode usage | >80% | >90% |
| Read-only mount | - | Any occurrence |
| Mount errors | - | Any occurrence |

### 6.3 memory-checker.md

```yaml
Purpose: Check RAM usage, swap, and OOM conditions
Tools: [Bash, TodoWrite]
Input: target
Output:
  - findings: [{severity, category, message, value, threshold}]
  - raw_output: {free, vmstat, oom_logs}
```

**Commands**:
```bash
free -h                                  # Memory overview
free | awk '/Mem:/ {printf "%.1f", $3/$2 * 100}'  # Memory % used
cat /proc/meminfo | grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree)'
vmstat 1 3                               # Memory/swap activity
dmesg | grep -i 'oom\|out of memory' | tail -20  # OOM events
```

**Severity Rules**:
| Metric | WARNING | CRITICAL |
|--------|---------|----------|
| Memory available | <20% | <10% |
| Swap usage | >50% | >80% |
| OOM events | Any in last hour | Multiple recent |

### 6.4 changes-checker.md

```yaml
Purpose: Detect recent system changes that may correlate with the reported issue
Tools: [Bash, TodoWrite]
Input:
  - target: SSH target
  - os_family: debian|rhel (from connectivity-checker)
  - privilege: root|sudo|user
  - container_runtime: docker|podman|none
Output:
  - packages: [{timestamp, action, package, version_from, version_to}]
  - config_changes: [{timestamp, file, commit_msg}] (if etckeeper)
  - service_changes: [{timestamp, service, action}]
  - reboots: [{timestamp}]
  - container_changes: [{timestamp, image, action}]
  - findings: [{severity, category, message, timestamp}]
```

**Commands** (all read-only):

```bash
# ═══════════════════════════════════════════════════════════════
# PACKAGE HISTORY (OS-specific)
# ═══════════════════════════════════════════════════════════════

# Detect OS family
if [ -f /etc/debian_version ]; then
  OS_FAMILY="debian"
elif [ -f /etc/redhat-release ]; then
  OS_FAMILY="rhel"
fi

# Debian/Ubuntu: apt history
if [ "$OS_FAMILY" = "debian" ]; then
  echo "=== APT HISTORY (last 7 days) ==="
  # Recent package operations from apt log
  zcat /var/log/apt/history.log*.gz 2>/dev/null | \
    cat - /var/log/apt/history.log 2>/dev/null | \
    grep -E "^(Start-Date|Commandline|Install|Upgrade|Remove)" | tail -50

  # dpkg log for detailed timestamps
  echo "=== DPKG LOG (recent) ==="
  grep -E " install | upgrade | remove " /var/log/dpkg.log 2>/dev/null | tail -30
fi

# RHEL/Fedora: dnf/yum history
if [ "$OS_FAMILY" = "rhel" ]; then
  echo "=== DNF/YUM HISTORY ==="
  dnf history list --reverse 2>/dev/null | tail -20 || \
    yum history list 2>/dev/null | tail -20

  echo "=== RECENT RPM INSTALLS ==="
  rpm -qa --last | head -30
fi

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION CHANGES (etckeeper or fallback)
# ═══════════════════════════════════════════════════════════════

echo "=== CONFIG CHANGES ==="
if [ -d /etc/.git ]; then
  echo "ETCKEEPER:active"

  # Recent commits
  git -C /etc log --oneline --since="7 days ago" --no-pager 2>/dev/null | head -20

  # Files changed in recent commits
  echo "=== FILES CHANGED ==="
  git -C /etc log --name-only --since="7 days ago" --pretty=format:"--- %h %s ---" \
    --no-pager 2>/dev/null | head -50

  # Uncommitted changes
  echo "=== UNCOMMITTED ==="
  git -C /etc status --short 2>/dev/null

elif [ -d /etc/.hg ]; then
  echo "ETCKEEPER:mercurial"
  hg -R /etc log --template "{date|isodate} {desc|firstline}\n" -d "-7" 2>/dev/null | head -20

else
  echo "ETCKEEPER:not_configured"
  # Fallback: find recently modified files
  echo "=== RECENTLY MODIFIED CONFIG FILES (48h) ==="
  find /etc -type f -mtime -2 \
    ! -path '/etc/mtab' \
    ! -path '/etc/resolv.conf' \
    ! -name '*.cache' \
    ! -name '*~' \
    -printf "%T+ %p\n" 2>/dev/null | sort -r | head -30
fi

# ═══════════════════════════════════════════════════════════════
# SERVICE CHANGES
# ═══════════════════════════════════════════════════════════════

echo "=== SERVICE EVENTS (24h) ==="
journalctl --since "24 hours ago" --no-pager -o short-iso 2>/dev/null | \
  grep -iE 'Started|Stopped|Restarting|Reloaded|Failed' | \
  grep -v 'session-\|user@\|systemd-tmpfiles' | \
  tail -40

# ═══════════════════════════════════════════════════════════════
# SYSTEM REBOOTS
# ═══════════════════════════════════════════════════════════════

echo "=== REBOOT HISTORY ==="
last reboot --time-format iso 2>/dev/null | head -10 || last reboot | head -10

echo "=== CURRENT UPTIME ==="
uptime

# Kernel mismatch check
echo "=== KERNEL STATUS ==="
RUNNING=$(uname -r)
echo "Running: $RUNNING"
INSTALLED=$(ls -t /boot/vmlinuz-* 2>/dev/null | head -1 | sed 's|.*/vmlinuz-||')
echo "Installed: $INSTALLED"
if [ -n "$INSTALLED" ] && [ "$RUNNING" != "$INSTALLED" ]; then
  echo "WARNING: Kernel mismatch - reboot may be pending"
fi

# ═══════════════════════════════════════════════════════════════
# CONTAINER IMAGE CHANGES
# ═══════════════════════════════════════════════════════════════

echo "=== CONTAINER IMAGE CHANGES ==="
# Docker
if command -v docker &>/dev/null && docker info &>/dev/null 2>&1; then
  echo "--- Docker images (recently updated) ---"
  docker images --format "table {{.Repository}}:{{.Tag}}\t{{.CreatedSince}}\t{{.Size}}" 2>/dev/null | \
    grep -E 'hours ago|days ago|minutes ago' | head -15
fi

# Podman
if command -v podman &>/dev/null; then
  echo "--- Podman images (recently updated) ---"
  podman images --format "table {{.Repository}}:{{.Tag}}\t{{.Created}}\t{{.Size}}" 2>/dev/null | head -15
fi

# ═══════════════════════════════════════════════════════════════
# USER LOGIN ACTIVITY
# ═══════════════════════════════════════════════════════════════

echo "=== RECENT LOGINS (7 days) ==="
last -n 20 --time-format iso 2>/dev/null | grep -v "^$\|wtmp begins" || last -n 20
```

**Change Correlation Logic**:

The agent should correlate timestamps of changes with the reported issue onset:
1. Parse issue description for time references ("since this morning", "started yesterday")
2. Flag changes that occurred within 24h before issue onset
3. Highlight changes to components mentioned in the issue

**Severity Rules**:

| Finding | Severity | Condition |
|---------|----------|-----------|
| Kernel mismatch | WARNING | Running != installed |
| Package change < 24h | INFO | Any package upgrade/install |
| Config change < 24h | INFO | etckeeper commit or file mtime |
| Service failed after change | WARNING | Temporal correlation |
| Reboot < 24h | INFO | System rebooted recently |
| Multiple changes same day | INFO | Cluster of changes |

### 6.5 cpu-checker.md (USE Method)

```yaml
Purpose: Check CPU utilization, saturation, and errors per USE method
Tools: [Bash, TodoWrite]
Input:
  - target: SSH target
  - privilege: root|sudo|user (from connectivity-checker)
Output:
  - utilization: {system_pct, user_pct, iowait_pct, steal_pct, per_cpu: [...]}
  - saturation: {run_queue, load_avg_1m, load_avg_5m, load_avg_15m, cpu_count}
  - errors: [{type, message, count}]
  - findings: [{severity, use_category, message, value, threshold}]
```

**Commands** (all read-only):
```bash
# ═══════════════════════════════════════════════════════════════
# UTILIZATION: How busy is the CPU?
# ═══════════════════════════════════════════════════════════════

# System-wide CPU utilization (3 samples, 1 second apart)
vmstat 1 3

# Per-CPU breakdown (requires sysstat package)
mpstat -P ALL 1 3 2>/dev/null || echo "mpstat not available"

# Top CPU-consuming processes (read-only, works unprivileged)
ps aux --sort=-%cpu | head -11

# ═══════════════════════════════════════════════════════════════
# SATURATION: Is there queued work waiting for CPU?
# ═══════════════════════════════════════════════════════════════

# Run queue length ('r' column) - saturated if r > nproc
vmstat 1 3

# Load averages and CPU count
cat /proc/loadavg
nproc

# ═══════════════════════════════════════════════════════════════
# ERRORS: CPU/hardware errors
# ═══════════════════════════════════════════════════════════════

# Machine check exceptions (may require root/sudo for full dmesg)
dmesg 2>/dev/null | grep -iE 'mce|machine.check|hardware.error' | tail -10 || \
  journalctl -k --no-pager 2>/dev/null | grep -iE 'mce|machine.check' | tail -10 || \
  echo "dmesg restricted - kernel errors unavailable"
```

**USE Severity Rules**:
| USE Category | Metric | WARNING | CRITICAL |
|--------------|--------|---------|----------|
| Utilization | us+sy (user+system) | >70% sustained | >90% sustained |
| Utilization | iowait (wa) | >20% | >40% |
| Utilization | steal (st) | >10% | >30% |
| Saturation | run queue (r) | r > nproc | r > 2*nproc |
| Saturation | load avg (1m) | >2x cores | >4x cores |
| Errors | MCE events | Any | Multiple |

**Privilege Considerations**:
| Privilege | Limitation | Mitigation |
|-----------|------------|------------|
| user | `dmesg` may be restricted | Try `journalctl -k`, note limitation |
| user | Some `/proc` entries restricted | Use available alternatives |

### 6.5 process-checker.md

```yaml
Purpose: Check for zombie processes, service health, resource hogs
Tools: [Bash, TodoWrite]
Input: target
Output:
  - findings: [{severity, category, message, value, threshold}]
  - raw_output: {zombies, top_mem, services}
```

**Commands**:
```bash
ps aux | awk '$8 ~ /Z/ {print}' | wc -l  # Zombie count
ps aux | awk '$8 ~ /Z/ {print}'          # Zombie details
ps aux --sort=-%mem | head -11           # Top memory processes
systemctl list-units --state=failed 2>/dev/null || true  # Failed services
systemctl is-active sshd nginx mysql postgresql docker 2>/dev/null || true
pstree -p | head -50                     # Process tree overview
```

**Severity Rules**:
| Metric | WARNING | CRITICAL |
|--------|---------|----------|
| Zombie processes | >5 | >20 |
| Failed systemd units | Any | Critical services |
| Single process memory | >50% | >80% |

### 6.6 network-checker.md

```yaml
Purpose: Check network connectivity, ports, DNS, and firewall
Tools: [Bash, TodoWrite]
Input: target
Output:
  - findings: [{severity, category, message, value, threshold}]
  - raw_output: {connectivity, ports, dns, netstat}
```

**Commands**:
```bash
ping -c 3 8.8.8.8 2>&1                   # Internet connectivity
ping -c 3 google.com 2>&1                # DNS resolution test
cat /etc/resolv.conf                     # DNS configuration
ss -tulpn | head -30                     # Listening ports
ss -s                                    # Socket statistics
netstat -i 2>/dev/null || ip -s link    # Interface stats
iptables -L -n 2>/dev/null | head -30 || true  # Firewall rules
curl -s -o /dev/null -w "%{http_code}" http://localhost/ 2>/dev/null || true
```

**Severity Rules**:
| Metric | WARNING | CRITICAL |
|--------|---------|----------|
| Internet unreachable | - | Yes |
| DNS failure | - | Yes |
| TIME_WAIT connections | >1000 | >5000 |
| Packet loss | >5% | >20% |

### 6.7 log-analyzer.md

```yaml
Purpose: Analyze system and application logs for errors
Tools: [Bash, TodoWrite]
Input: target, focus_areas (optional list of services/keywords)
Output:
  - findings: [{severity, category, message, log_source, count}]
  - raw_output: {journalctl, dmesg, app_logs}
```

**Commands**:
```bash
journalctl -p err --since "1 hour ago" --no-pager | tail -50
journalctl -p warning --since "1 hour ago" --no-pager | tail -30
dmesg -T | tail -50
dmesg -T | grep -iE 'error|fail|warn|critical' | tail -30
tail -100 /var/log/syslog 2>/dev/null || tail -100 /var/log/messages 2>/dev/null
# Application-specific (if focus_areas provided):
tail -100 /var/log/nginx/error.log 2>/dev/null || true
tail -100 /var/log/mysql/error.log 2>/dev/null || true
```

**Severity Rules**:
| Metric | WARNING | CRITICAL |
|--------|---------|----------|
| Error log entries (1h) | >10 | >50 |
| Kernel errors | Any | Hardware/filesystem errors |
| OOM messages | Any | Multiple |

### 6.8 issue-analyzer.md

```yaml
Purpose: Analyze issue description and determine additional check categories
Tools: [TodoWrite]
Input: issue_description
Output:
  - categories: [list of additional checker agents to spawn]
  - keywords_detected: [matched keywords]
  - confidence: high/medium/low
```

**Logic** (implemented via prompt engineering):

```
Given the issue description, determine which additional diagnostic categories
are relevant beyond the core checks (disk, memory, cpu, process).

Keyword mappings:
- network|connection|timeout|dns|port|firewall → network-checker
- slow|latency|performance|io|disk speed → io-checker
- error|failed|crash|exception|log → log-analyzer
- docker|container|kubernetes|pod → container-checker

Output the list of additional agents to spawn.
```

### 6.9 container-checker.md

```yaml
Purpose: Check container health, resource usage, and status (Docker/Podman)
Tools: [Bash, TodoWrite]
Input:
  - target: SSH target
  - privilege: root|sudo|user
  - container_runtime: docker|podman|none (from connectivity-checker)
  - compose_version: v1|v2|none (for Docker)
  - has_quadlets: true|false (for Podman)
Output:
  - runtime_detected: docker|podman|none
  - containers: [{id, name, status, health, cpu_pct, mem_pct, restarts, uptime}]
  - findings: [{severity, category, container, message}]
```

**Commands** (all read-only):

```bash
# ═══════════════════════════════════════════════════════════════
# RUNTIME DETECTION (if not already known)
# ═══════════════════════════════════════════════════════════════

# Detect available runtime
RUNTIME=""
if command -v podman &>/dev/null && podman info &>/dev/null 2>&1; then
  RUNTIME="podman"
elif command -v docker &>/dev/null && docker info &>/dev/null 2>&1; then
  RUNTIME="docker"
fi

# ═══════════════════════════════════════════════════════════════
# PODMAN CHECKS
# ═══════════════════════════════════════════════════════════════

# List all containers with status
podman ps -a --format "table {{.ID}}\t{{.Names}}\t{{.Status}}\t{{.Image}}"

# Container resource usage (USE: Utilization)
podman stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.NetIO}}\t{{.BlockIO}}"

# Detailed container info (health, restarts, exit codes)
podman ps -a --format json | head -c 50000  # Limit output size

# Check for unhealthy containers
podman ps -a --filter health=unhealthy --format "{{.Names}}: {{.Status}}"

# Check for containers in restart loop (restarted recently, short uptime)
podman ps --format "{{.Names}}\t{{.Status}}" | grep -E 'Up.*(second|minute)'

# Recent container logs for unhealthy/exited containers
for c in $(podman ps -a --filter status=exited --filter status=unhealthy -q | head -5); do
  echo "=== Logs for $c ==="
  podman logs --tail 30 "$c" 2>&1
done

# Quadlet-managed containers (Podman + systemd)
if [ -d /etc/containers/systemd ]; then
  echo "=== QUADLETS ==="
  ls -la /etc/containers/systemd/*.container 2>/dev/null
  ls -la /etc/containers/systemd/*.pod 2>/dev/null

  # Check quadlet service status
  for f in /etc/containers/systemd/*.container; do
    [ -f "$f" ] || continue
    unit=$(basename "$f" .container)
    echo "$unit: $(systemctl is-active $unit 2>/dev/null) $(systemctl is-failed $unit 2>/dev/null)"
  done
fi

# Podman systemd units (non-quadlet)
systemctl list-units --type=service --all 'podman-*' --no-pager 2>/dev/null

# ═══════════════════════════════════════════════════════════════
# DOCKER CHECKS
# ═══════════════════════════════════════════════════════════════

# List all containers with status
docker ps -a --format "table {{.ID}}\t{{.Names}}\t{{.Status}}\t{{.Image}}"

# Container resource usage (USE: Utilization)
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}\t{{.NetIO}}\t{{.BlockIO}}"

# Detailed container info
docker ps -a --format json | head -c 50000

# Check for unhealthy containers
docker ps -a --filter health=unhealthy --format "{{.Names}}: {{.Status}}"

# Check container health status
docker inspect --format '{{.Name}}: {{if .State.Health}}{{.State.Health.Status}}{{else}}no healthcheck{{end}}' $(docker ps -q) 2>/dev/null

# Containers with high restart count
docker ps -a --format "{{.Names}}\t{{.Status}}" | grep -i restart

# Docker Compose status (try v2 first)
if docker compose version &>/dev/null 2>&1; then
  docker compose ps --format json 2>/dev/null || docker compose ps 2>/dev/null
elif command -v docker-compose &>/dev/null; then
  docker-compose ps 2>/dev/null
fi

# Recent logs for problem containers
for c in $(docker ps -a --filter status=exited --filter status=unhealthy -q | head -5); do
  echo "=== Logs for $c ==="
  docker logs --tail 30 "$c" 2>&1
done

# ═══════════════════════════════════════════════════════════════
# HOST-LEVEL CONTAINER IMPACT (USE: Errors)
# ═══════════════════════════════════════════════════════════════

# OOM kills (containers being killed by kernel)
dmesg 2>/dev/null | grep -i 'killed process' | tail -10 || \
  journalctl -k --since "1 hour ago" --no-pager 2>/dev/null | grep -i 'killed process' | tail -10

# Container-related systemd failures
systemctl list-units --state=failed --no-pager 2>/dev/null | grep -iE 'docker|podman|container'
```

**Container Severity Rules**:

| Condition | Severity | Detection |
|-----------|----------|-----------|
| Container OOM killed | CRITICAL | `dmesg` shows OOM for container process |
| Container restart loop | CRITICAL | Status shows multiple restarts, uptime < 2min |
| Container exited non-zero | WARNING | Exit code != 0 |
| Health check failing | WARNING | health=unhealthy |
| CPU > 90% of limit | WARNING | CPUPerc approaching limit |
| Memory > 90% of limit | WARNING | MemPerc > 90% |
| Quadlet service failed | CRITICAL | `systemctl is-failed` = failed |

**Privilege Considerations**:

| Privilege | Docker | Podman |
|-----------|--------|--------|
| root | Full access | Full access |
| sudo | Full access | Full access |
| user (docker group) | Full access | N/A |
| user (rootless podman) | Own containers only | Works by design |
| user (no access) | Skip, note limitation | Skip, note limitation |

### 6.10 report-generator.md

```yaml
Purpose: Synthesize all findings into structured markdown report
Tools: [Write, TodoWrite]
Input:
  - target: server name
  - issue: original description
  - findings: aggregated findings from all agents
  - duration: triage duration
Output:
  - report_path: path to generated markdown file
```

---

## 7. Error Handling

### 7.1 SSH Failures

| Scenario | Handling |
|----------|----------|
| Host unreachable | Abort with clear message, suggest checking hostname/network |
| Auth failure | Abort with message about SSH key configuration |
| Timeout | Abort, suggest host may be overloaded or unreachable |
| Command not found | Log warning, continue with other checks |
| Permission denied (sudo) | Note in findings, run non-sudo alternatives |

### 7.2 Agent Failures

| Scenario | Handling |
|----------|----------|
| Agent timeout | Log timeout, continue with other agents |
| Agent error | Log error, include partial results if available |
| Parse failure | Include raw output in report, note parsing issue |

### 7.3 Graceful Degradation

- If a non-core agent fails, triage continues with remaining agents
- If a core agent fails, log warning but continue with others
- If connectivity check fails, abort early with actionable message
- Always produce partial report even if some checks fail

---

## 8. Security Considerations

### 8.1 SSH Security

- Use `BatchMode=yes` to prevent interactive password prompts
- Respect existing SSH config and key-based authentication
- Never log or display private key paths
- Support SSH agent forwarding for jump hosts

### 8.2 Command Safety

- All commands are read-only diagnostics
- No commands modify system state
- No commands write to disk (except local report)
- Avoid commands that could cause load (e.g., `find /` without limits)

### 8.3 Data Handling

- Reports stored locally only
- No sensitive data (passwords, keys) captured
- Log file contents truncated to avoid capturing secrets
- User controls report file location

---

## 9. Configuration Options

### 9.1 Plugin Settings (Future)

```json
{
  "server-triage": {
    "default_timeout": 30,
    "thresholds": {
      "disk_warning": 80,
      "disk_critical": 90,
      "memory_warning": 20,
      "memory_critical": 10,
      "load_warning_multiplier": 2,
      "load_critical_multiplier": 4
    },
    "additional_log_paths": [
      "/var/log/myapp/error.log"
    ],
    "custom_checks": []
  }
}
```

---

## 10. Success Metrics

| Metric | Target |
|--------|--------|
| Time to first finding | <30 seconds |
| Total triage time (core checks) | <60 seconds |
| Total triage time (all checks) | <90 seconds |
| False positive rate | <10% |
| Issue detection rate | >80% for common issues |

---

## 11. Out of Scope (v1)

- Historical baseline comparison
- Automated remediation (all commands are read-only)
- Integration with monitoring systems (Prometheus, DataDog)
- Windows server support
- macOS server support
- Non-systemd init systems (SysV, Upstart)
- Custom check scripting language
- Real-time continuous monitoring (this is point-in-time triage)

---

## 12. Open Questions

1. **Report storage**: Should reports be saved automatically or only on request?
2. **Service-specific checks**: How deep should service checks go (MySQL slow query log analysis, etc.)?
3. **Topology persistence**: Should server group definitions be saveable for reuse?
4. **Role detection heuristics**: How aggressively should we auto-detect server roles (proxy/app/db)?
5. **Sampling duration**: Should `vmstat 1 3` (3 seconds) be configurable for more/less sampling?

---

## Appendix A: Command Safety Audit

**CRITICAL**: All commands must be read-only. This appendix documents the safety classification of all commands used.

### A.1 Safe Commands (Read-Only)

| Command | Purpose | Side Effects |
|---------|---------|--------------|
| `vmstat 1 3` | CPU/memory stats | None (reads /proc) |
| `mpstat -P ALL 1 3` | Per-CPU stats | None |
| `iostat -xz 1 3` | Disk I/O stats | None |
| `free -m` | Memory usage | None |
| `df -h` / `df -i` | Disk/inode usage | None |
| `ps aux` | Process list | None |
| `top -bn1` | Process snapshot | None |
| `ss -tulpn` / `ss -s` | Socket stats | None |
| `ip -s link` | Network interface stats | None |
| `cat /proc/*` | Kernel stats | None |
| `uptime` | Load averages | None |
| `dmesg` | Kernel ring buffer | None (read-only) |
| `journalctl` | System logs | None (read-only) |
| `systemctl status` | Service status | None |
| `systemctl list-units` | Unit listing | None |
| `docker ps` / `podman ps` | List containers | None |
| `docker stats --no-stream` | Container stats | None |
| `docker logs` / `podman logs` | Container logs | None (read-only) |
| `docker inspect` / `podman inspect` | Container details | None |
| `docker compose ps` | Compose status | None |
| `git -C /etc log` | etckeeper history | None (read-only) |
| `git -C /etc status` | Uncommitted changes | None |
| `cat /var/log/apt/history.log` | Package history | None |
| `dnf history` / `yum history` | Package history | None |
| `rpm -qa --last` | RPM install dates | None |
| `last` / `last reboot` | Login/reboot history | None |

### A.2 Commands Requiring Privilege (Still Read-Only)

| Command | Requires | Read-Only? | Unprivileged Alternative |
|---------|----------|------------|--------------------------|
| `dmesg` | Often root | ✓ Yes | `journalctl -k` or skip |
| `ss -tulpn` | root for process names | ✓ Yes | `ss -tuln` (no names) |
| `iptables -L -n` | root | ✓ Yes | Skip, note unavailable |
| `journalctl` (all) | Often root | ✓ Yes | User's logs only |
| `cat /proc/*/status` | root for all procs | ✓ Yes | Own processes only |

### A.3 Forbidden Commands (Never Use)

| Command | Reason |
|---------|--------|
| `kill`, `pkill` | Modifies system state |
| `systemctl start/stop/restart` | Modifies system state |
| `rm`, `mv`, `cp` | Modifies filesystem |
| `echo > file` | Writes to files |
| `apt/dnf/yum install` | Modifies packages |
| `find / -delete` | Destructive |
| `dd` | Potentially destructive |
| `mkfs`, `fdisk` | Destructive |
| Any command with `sudo` that writes | Modifies system state |
| `docker stop/start/restart/kill` | Modifies container state |
| `docker rm`, `docker rmi` | Deletes containers/images |
| `docker exec` (with writes) | Modifies container |
| `podman stop/start/restart/kill` | Modifies container state |
| `podman rm`, `podman rmi` | Deletes containers/images |
| `docker compose up/down` | Modifies system state |

### A.4 Commands with Caveats

| Command | Caveat | Mitigation |
|---------|--------|------------|
| `find` | Can be slow on large filesystems | Always limit: `find /var/log -maxdepth 2 -size +100M 2>/dev/null \| head -10` |
| `vmstat 1 N` | Runs for N seconds | Keep N ≤ 5 |
| `iostat 1 N` | Runs for N seconds | Keep N ≤ 5 |
| `sar` | Requires sysstat installed | Fallback to alternatives |

## Appendix B: Command Reference

See `resources/use-commands.md` for the complete list of USE method diagnostic commands with explanations.

## Appendix C: Example Session (Single Server)

```
User: /triage prod-web-03 "users reporting slow page loads"

Claude: Validating SSH connectivity to prod-web-03...
✓ Connected (latency: 45ms)

Analyzing issue: "users reporting slow page loads"
→ Detected: performance-related issue
→ Adding checks: io-checker, network-checker, log-analyzer

Running diagnostics in parallel...

┌─────────────────────────────────────────────────────────────┐
│ ● disk-checker      ● memory-checker    ● cpu-checker       │
│ ● process-checker   ● io-checker        ● network-checker   │
│ ● log-analyzer                                              │
└─────────────────────────────────────────────────────────────┘

[disk-checker] ✓ Complete
  OK: Filesystem usage normal (67% on /)
  OK: Inodes normal (12% used)

[memory-checker] ✓ Complete
  WARNING: Memory usage high (84% used, 3.2GB available)
  OK: Swap usage minimal (2%)

[cpu-checker] ✓ Complete
  CRITICAL: Load average 12.4 (4 cores = 3.1x multiplier)
  WARNING: nginx worker using 78% CPU

[process-checker] ✓ Complete
  OK: No zombie processes
  OK: All critical services running

[io-checker] ✓ Complete
  WARNING: iowait at 34%
  WARNING: /dev/sda averaging 89% utilization

[network-checker] ✓ Complete
  OK: Internet connectivity normal
  OK: DNS resolution working
  WARNING: 2,847 TIME_WAIT connections

[log-analyzer] ✓ Complete
  WARNING: 23 error entries in nginx log (last hour)
  INFO: Errors are "upstream timed out" to backend:8080

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: prod-web-03
═══════════════════════════════════════════════════════════════

CRITICAL (1):
  • CPU load 12.4 on 4-core system (3.1x threshold exceeded)

WARNING (5):
  • Memory at 84% utilization
  • nginx worker high CPU (78%)
  • Disk I/O wait at 34%
  • 2,847 TIME_WAIT connections (connection exhaustion risk)
  • 23 upstream timeout errors in nginx logs

LIKELY ROOT CAUSE:
Backend service on port 8080 is slow/unresponsive, causing:
→ nginx workers to block waiting
→ connection buildup (TIME_WAIT)
→ increased CPU load

RECOMMENDED NEXT STEPS:
1. Check health of backend service on port 8080
2. Review backend service logs
3. Consider restarting backend service if unresponsive

Would you like me to investigate any of these findings further?

User: check the backend service on 8080

Claude: Investigating backend service on port 8080...

[Additional targeted diagnostics]
...
```

## Appendix D: Example Session (Multi-Server)

```
User: /triage "lb01 app01 app02 db01" "intermittent 502 errors"

Claude: Validating SSH connectivity to 4 servers...
  ✓ lb01    (RHEL 8.9, sudo, 23ms)
  ✓ app01   (Ubuntu 22.04, root, 31ms)
  ✓ app02   (Ubuntu 22.04, root, 28ms)
  ✗ db01    (connection refused)

⚠ Proceeding with 3/4 servers. db01 findings will be inferred.

Analyzing issue: "intermittent 502 errors"
→ Detected: proxy/upstream issue
→ Adding checks: network-checker, log-analyzer

Running USE diagnostics on 3 servers in parallel...

┌─────────────────────────────────────────────────────────────────┐
│ lb01:  ● cpu  ● memory  ● storage-io  ● storage-cap  ● network │
│ app01: ● cpu  ● memory  ● storage-io  ● storage-cap  ● process │
│ app02: ● cpu  ● memory  ● storage-io  ● storage-cap  ● process │
└─────────────────────────────────────────────────────────────────┘

[lb01] ✓ Complete
  USE-CPU: OK (utilization 12%, saturation 0, no errors)
  USE-Memory: OK (45% used, no swapping)
  USE-Network: WARNING - 3,421 TIME_WAIT connections
  Logs: WARNING - 847 "upstream timed out" to app01:8080

[app01] ✓ Complete
  USE-CPU: CRITICAL - saturation detected (run queue 8, cores 2)
  USE-CPU: WARNING - iowait 34%
  USE-Memory: WARNING - 91% utilization, swap active (si: 24/s)
  USE-Storage-IO: WARNING - /dev/sda 89% utilized, await 45ms
  Process: WARNING - java process using 87% memory

[app02] ✓ Complete
  USE-CPU: OK (utilization 23%, no saturation)
  USE-Memory: OK (52% used, no swapping)
  USE-Storage-IO: OK (12% utilized)
  Process: OK (all services healthy)

[db01] INFERRED from app01/app02 logs:
  Evidence: MySQL connection timeouts in app01 logs (23 in last hour)
  Evidence: "Lock wait timeout exceeded" in app01 application logs
  Likely: Database contention or slow queries
  Action: Gain SSH access to db01 for direct analysis

═══════════════════════════════════════════════════════════════════
MULTI-SERVER TRIAGE SUMMARY
Servers: lb01 ✓, app01 ✓, app02 ✓, db01 ✗ (inferred)
═══════════════════════════════════════════════════════════════════

CROSS-TIER CORRELATION:
  lb01 → app01: 847 upstream timeouts (app01 is bottleneck)
  lb01 → app02: 12 upstream timeouts (healthy)
  app01 → db01: MySQL timeouts suggest database issue

ROOT CAUSE HYPOTHESIS:
  1. db01 likely experiencing lock contention or slow queries
  2. app01 waiting on db01, causing memory pressure (queued requests)
  3. app01 memory saturation → swapping → high iowait
  4. lb01 times out waiting for app01 → 502 errors

  Request flow: lb01 → app01 → db01 (bottleneck)

RECOMMENDED ACTIONS:
  1. IMMEDIATE: Gain access to db01 to verify database state
  2. IMMEDIATE: Check app01 Java heap settings (87% memory)
  3. INVESTIGATE: MySQL slow query log on db01
  4. CONSIDER: Temporarily remove app01 from load balancer

Would you like me to investigate any specific finding?

User: can you check the java process on app01?

Claude: Investigating Java process on app01...

[Targeted diagnostics for Java process]
  PID: 12847
  Command: java -Xmx4g -jar /opt/myapp/app.jar
  Memory: 3.7GB RSS (87% of system)
  CPU: 34% (high but not saturated)
  Threads: 847 (high - possible thread pool exhaustion)
  FDs: 4,521 / 65535 (7% - OK)

  GC Analysis (from /var/log/myapp/gc.log):
    Full GC events in last hour: 12
    Avg Full GC pause: 4.2 seconds

  FINDING: Application is GC-thrashing due to memory pressure.
  The 4GB heap is insufficient for current load with db01 slowness
  causing request queuing.

Recommendations:
  1. Address db01 root cause first (requests will drain)
  2. If db01 cannot be fixed quickly, increase heap or restart app01
  3. Long-term: Add circuit breaker for db01 timeouts
```
