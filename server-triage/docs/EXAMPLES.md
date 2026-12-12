# Usage Examples

Real-world examples of using the Server Triage plugin.

## Table of Contents

1. [Basic Health Check](#basic-health-check)
2. [High CPU Investigation](#high-cpu-investigation)
3. [Memory Issues](#memory-issues)
4. [Disk Space Problems](#disk-space-problems)
5. [Network Connectivity Issues](#network-connectivity-issues)
6. [Container Troubleshooting](#container-troubleshooting)
7. [Multi-Server Web Stack](#multi-server-web-stack)
8. [Database Performance](#database-performance)
9. [After a Reboot](#after-a-reboot)
10. [Security Incident](#security-incident)

---

## Basic Health Check

**Scenario**: Routine check to ensure a server is healthy.

```bash
/triage prod-web-01 "routine health check"
```

**Expected Output**:
```
✓ Connected to prod-web-01
  OS: Ubuntu 22.04 LTS
  Privilege: sudo
  Uptime: 45 days

[cpu-checker] ✓ Complete
  OK: Load average 0.5 on 4-core system
  OK: No CPU saturation

[memory-checker] ✓ Complete
  OK: Memory usage 45% (3.2GB available)
  OK: No swap activity

[storage-capacity-checker] ✓ Complete
  OK: Root filesystem 62% used
  OK: Inodes 8% used

[storage-io-checker] ✓ Complete
  OK: Disk utilization 5%
  OK: No I/O wait

[changes-checker] ✓ Complete
  INFO: 3 package updates in last 7 days
  OK: No kernel mismatch

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: prod-web-01
═══════════════════════════════════════════════════════════════

CRITICAL (0): None
WARNING (0): None
OK (5): All systems healthy

Server is operating normally.
```

---

## High CPU Investigation

**Scenario**: Users report the application is slow, and you suspect CPU issues.

```bash
/triage app-server "application slow, suspected high CPU"
```

**Expected Output**:
```
[cpu-checker] ✓ Complete
  CRITICAL: Load average 12.4 on 2-core system (6.2x cores)
  WARNING: CPU utilization 94% (us: 85%, sy: 9%)
  OK: No iowait issues

Top CPU Consumers:
  PID 1234  java      87% CPU  /opt/myapp/app.jar
  PID 5678  nginx     5% CPU   nginx: worker process

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: app-server
═══════════════════════════════════════════════════════════════

CRITICAL (1):
  • CPU load 12.4 on 2-core system (6.2x threshold)

WARNING (1):
  • java process using 87% CPU

LIKELY ROOT CAUSE:
Java application (PID 1234) is consuming excessive CPU, causing
system-wide saturation.

RECOMMENDED NEXT STEPS:
1. Check Java application logs for errors or stuck threads
2. Consider taking a thread dump: kill -3 1234
3. Check if application is under unusual load
4. Consider temporary restart if application is unresponsive
```

**Follow-up**:
```
User: Show me the java process details

Claude: [Runs additional diagnostics on the java process]
  PID: 1234
  Command: java -Xmx4g -jar /opt/myapp/app.jar
  Threads: 847 (high - possible thread pool exhaustion)
  Memory: 3.8GB RSS
  Running for: 12 days
```

---

## Memory Issues

**Scenario**: Application crashed with OOM, investigating the cause.

```bash
/triage app-server "application crashed with out of memory error"
```

**Expected Output**:
```
[memory-checker] ✓ Complete
  CRITICAL: Memory usage 94% (only 480MB available)
  CRITICAL: 2 OOM killer events in last hour
  WARNING: Swap usage 78%

OOM Events:
  Jan 8 14:32:15 - Killed process 4521 (java) total-vm:8GB
  Jan 8 14:35:02 - Killed process 4890 (java) total-vm:8GB

Top Memory Consumers:
  PID 5123  java      4.2GB  /opt/myapp/app.jar
  PID 2341  mysqld    1.8GB  /usr/sbin/mysqld
  PID 890   redis     512MB  redis-server

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: app-server
═══════════════════════════════════════════════════════════════

CRITICAL (2):
  • 2 OOM killer events in last hour
  • Memory usage at 94%

WARNING (1):
  • Swap usage 78% (system is thrashing)

LIKELY ROOT CAUSE:
System ran out of memory. Java application was killed by OOM
killer twice. Total memory consumers exceed available RAM.

RECOMMENDED NEXT STEPS:
1. Review Java heap settings (-Xmx value)
2. Check for memory leaks in application
3. Consider adding more RAM or reducing memory limits
4. Investigate why mysqld is using 1.8GB
```

---

## Disk Space Problems

**Scenario**: Application failing to write files.

```bash
/triage file-server "cannot write files, disk full errors"
```

**Expected Output**:
```
[storage-capacity-checker] ✓ Complete
  CRITICAL: Root filesystem 100% used (0 bytes available)
  WARNING: /var/log at 95%
  OK: Inodes 12% used

Large Files Found:
  15GB  /var/log/myapp/application.log
  8GB   /var/log/myapp/application.log.1
  4GB   /tmp/core.1234

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: file-server
═══════════════════════════════════════════════════════════════

CRITICAL (1):
  • Root filesystem 100% full - no space available

WARNING (1):
  • /var/log at 95%

Large files identified:
  • /var/log/myapp/application.log (15GB) - actively growing
  • /tmp/core.1234 (4GB) - core dump from crash

RECOMMENDED NEXT STEPS:
1. IMMEDIATE: Clear space - consider removing core dump
   rm /tmp/core.1234  (recovers 4GB)
2. Rotate application log immediately
   logrotate -f /etc/logrotate.d/myapp
3. Investigate why application.log grew so large
4. Configure log rotation if not already set up
```

---

## Network Connectivity Issues

**Scenario**: Application cannot reach external API.

```bash
/triage api-server "connection timeouts to external services"
```

**Expected Output**:
```
[network-checker] ✓ Complete
  CRITICAL: DNS resolution failing for external domains
  WARNING: 2,847 TIME_WAIT connections
  OK: No packet drops on interfaces

DNS Check:
  google.com: FAILED (timeout)
  8.8.8.8 ping: SUCCESS (45ms)

Connection States:
  ESTABLISHED: 234
  TIME_WAIT: 2,847
  CLOSE_WAIT: 12

[log-analyzer] ✓ Complete
  WARNING: 156 "connection timed out" in application log (last hour)
  WARNING: 23 DNS resolution failures

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: api-server
═══════════════════════════════════════════════════════════════

CRITICAL (1):
  • DNS resolution failing for external domains

WARNING (2):
  • 2,847 TIME_WAIT connections (connection exhaustion risk)
  • 156 connection timeout errors in logs

LIKELY ROOT CAUSE:
DNS resolution is failing. Can reach IPs directly (8.8.8.8 works)
but cannot resolve domain names.

RECOMMENDED NEXT STEPS:
1. Check /etc/resolv.conf for DNS server configuration
2. Test DNS servers directly: dig @<dns-server> google.com
3. Check if local DNS server is down
4. Consider adding backup DNS servers (8.8.8.8, 1.1.1.1)
```

---

## Container Troubleshooting

**Scenario**: Docker containers keep restarting.

```bash
/triage docker-host "containers keep restarting"
```

**Expected Output**:
```
[container-checker] ✓ Complete
  Docker: 24.0.5, Compose v2

  CRITICAL: Container "api" in restart loop (15 restarts)
  CRITICAL: Container "worker" OOM killed
  WARNING: Container "cache" unhealthy

Container Status:
  NAME      STATUS              RESTARTS  HEALTH
  api       Up 30s (restarting) 15        unhealthy
  worker    Exited (137)        8         -
  db        Up 2 hours          0         healthy
  cache     Up 2 hours          0         unhealthy

Container "api" logs (last 10 lines):
  Error: Cannot connect to database
  Error: Connection refused to db:5432
  Exiting with code 1

Container "worker" OOM:
  Killed by OOM killer - exceeded 512MB limit

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: docker-host
═══════════════════════════════════════════════════════════════

CRITICAL (2):
  • Container "api" restart loop (15 restarts)
  • Container "worker" OOM killed (hit 512MB limit)

WARNING (1):
  • Container "cache" health check failing

LIKELY ROOT CAUSE:
Multiple issues:
1. "api" cannot connect to database (check db connectivity)
2. "worker" needs more memory (increase limit from 512MB)
3. "cache" health check needs investigation

RECOMMENDED NEXT STEPS:
1. Check database container connectivity
2. Increase worker memory limit in docker-compose.yml
3. Check cache container logs: docker logs cache
```

---

## Multi-Server Web Stack

**Scenario**: Intermittent 502 errors on a web application.

```bash
/triage "lb01 app01 app02 db01" "intermittent 502 errors"
```

**Expected Output**:
```
Validating SSH connectivity to 4 servers...
  ✓ lb01    (Ubuntu 22.04, sudo, 23ms)
  ✓ app01   (Ubuntu 22.04, sudo, 31ms)
  ✓ app02   (Ubuntu 22.04, sudo, 28ms)
  ✓ db01    (Ubuntu 22.04, sudo, 35ms)

Running USE diagnostics on all servers in parallel...

[lb01] ✓ Complete
  OK: CPU, Memory, Storage normal
  WARNING: 847 upstream timeouts to app01 in last hour
  OK: 12 upstream timeouts to app02

[app01] ✓ Complete
  CRITICAL: CPU load 8.2 on 2-core system
  WARNING: Memory at 91%
  WARNING: 234 database connection timeouts

[app02] ✓ Complete
  OK: All metrics normal

[db01] ✓ Complete
  WARNING: High disk I/O (85% utilization)
  WARNING: 45 slow queries in last hour
  OK: CPU and Memory normal

═══════════════════════════════════════════════════════════════
MULTI-SERVER TRIAGE SUMMARY
═══════════════════════════════════════════════════════════════

CROSS-TIER CORRELATION:

lb01 → app servers:
  app01: 847 upstream timeouts (BOTTLENECK)
  app02: 12 upstream timeouts (healthy)

app01 → db01:
  234 database connection timeouts
  → app01 is waiting on db01

db01 analysis:
  45 slow queries identified
  Disk I/O at 85% - likely cause of slow queries

REQUEST FLOW ANALYSIS:
  lb01 → app01 → db01 (bottleneck chain)
  lb01 → app02 → db01 (healthy)

ROOT CAUSE HYPOTHESIS:
1. db01 has slow queries due to disk I/O saturation
2. app01 backs up waiting for db01 responses
3. app01 memory fills with queued requests
4. lb01 times out waiting for app01 → 502 errors
5. app02 is less affected (different query patterns?)

RECOMMENDED NEXT STEPS:
1. IMMEDIATE: Investigate slow queries on db01
   Check: SELECT * FROM pg_stat_activity WHERE state = 'active'
2. Review disk I/O on db01 - consider SSD or query optimization
3. Consider temporarily routing more traffic to app02
4. Add circuit breaker in app01 for database timeouts
```

---

## Database Performance

**Scenario**: Database queries are slow.

```bash
/triage db-master "queries taking 10+ seconds"
```

**Expected Output**:
```
[storage-io-checker] ✓ Complete
  WARNING: Disk utilization 89%
  WARNING: Average wait time 45ms
  OK: No I/O errors

[memory-checker] ✓ Complete
  WARNING: Memory at 85%
  INFO: PostgreSQL shared_buffers using 4GB

[changes-checker] ✓ Complete
  INFO: postgresql-15 upgraded 2 days ago
  INFO: pg_hba.conf modified yesterday

[log-analyzer] ✓ Complete
  WARNING: 127 "duration: XXXXms" slow query logs (last hour)
  INFO: Most frequent slow query: SELECT * FROM orders WHERE...

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: db-master
═══════════════════════════════════════════════════════════════

WARNING (4):
  • Disk I/O utilization 89% with 45ms await
  • Memory at 85%
  • 127 slow queries in last hour
  • PostgreSQL upgraded 2 days ago

INFO:
  • pg_hba.conf changed yesterday

CORRELATION:
PostgreSQL was upgraded 2 days ago. Slow queries may be due to:
1. Query planner statistics need refresh (ANALYZE)
2. Configuration changes reset during upgrade
3. Disk I/O suggests possible missing indexes

RECOMMENDED NEXT STEPS:
1. Run ANALYZE on frequently queried tables
2. Check query plans: EXPLAIN ANALYZE SELECT...
3. Verify postgresql.conf settings match pre-upgrade
4. Consider adding indexes for slow query patterns
5. Review disk - SSD would significantly improve performance
```

---

## After a Reboot

**Scenario**: Server rebooted unexpectedly, investigating why.

```bash
/triage prod-server "server rebooted unexpectedly overnight"
```

**Expected Output**:
```
[changes-checker] ✓ Complete
  INFO: System rebooted at 2024-01-08 03:15:02
  INFO: Previous uptime was 45 days
  WARNING: Kernel panic detected in previous boot

[log-analyzer] ✓ Complete
  CRITICAL: Kernel panic before reboot
    "Kernel panic - not syncing: Out of memory and no killable processes"
  WARNING: OOM killer active for 10 minutes before panic

[memory-checker] ✓ Complete
  OK: Current memory usage 34% (server just rebooted)

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: prod-server
═══════════════════════════════════════════════════════════════

CRITICAL (1):
  • Kernel panic due to OOM condition

Timeline Reconstruction:
  03:05 - OOM killer started killing processes
  03:10 - Multiple processes killed, system unstable
  03:15 - Kernel panic - no killable processes left
  03:15 - System rebooted

LIKELY ROOT CAUSE:
Memory exhaustion led to kernel panic. OOM killer couldn't
free enough memory by killing processes.

RECOMMENDED NEXT STEPS:
1. Review memory trends before the incident (monitoring)
2. Identify which processes were consuming memory
3. Consider adding swap space as safety buffer
4. Review application memory limits
5. Set up alerting for memory thresholds
```

---

## Security Incident

**Scenario**: Suspected unauthorized access.

```bash
/triage compromised-server "suspected unauthorized access"
```

**Expected Output**:
```
[log-analyzer] ✓ Complete
  WARNING: 1,247 failed SSH login attempts (last 24h)
  WARNING: 3 successful logins from unusual IP: 45.33.32.156
  INFO: Last login from known IP: 192.168.1.50

[changes-checker] ✓ Complete
  WARNING: /etc/passwd modified 6 hours ago
  WARNING: New user "backup2" created
  INFO: 5 packages installed 6 hours ago

[process-checker] ✓ Complete
  WARNING: Unusual process: /tmp/.hidden/miner
  WARNING: Process "miner" using 95% CPU

[network-checker] ✓ Complete
  WARNING: Outbound connection to 185.xx.xx.xx:4444
  WARNING: Unusual listening port: 0.0.0.0:31337

═══════════════════════════════════════════════════════════════
TRIAGE SUMMARY: compromised-server
═══════════════════════════════════════════════════════════════

CRITICAL SECURITY FINDINGS:

Authentication:
  • 1,247 failed SSH attempts (brute force detected)
  • 3 successful logins from suspicious IP 45.33.32.156

System Changes (6 hours ago):
  • New user "backup2" created
  • /etc/passwd modified
  • 5 packages installed

Suspicious Activity:
  • Cryptocurrency miner running from /tmp/.hidden/
  • Outbound connection to known malicious IP
  • Backdoor port 31337 listening

IMMEDIATE ACTIONS REQUIRED:
1. ISOLATE: Disconnect server from network immediately
2. PRESERVE: Do not delete files - preserve for forensics
3. INVESTIGATE:
   - Review /var/log/auth.log for full attack timeline
   - Check crontabs for persistence mechanisms
   - Examine /tmp/.hidden/ directory
4. REMEDIATE:
   - Remove unauthorized user "backup2"
   - Kill miner process and remove files
   - Block suspicious IPs at firewall
5. RECOVER:
   - Consider rebuilding server from known-good backup
   - Change all credentials that were on this server
   - Review other servers for similar compromise
```

---

## Tips for Effective Triage

1. **Be specific**: "slow response times" is better than just "slow"
2. **Include timeframes**: "started yesterday" helps correlate with changes
3. **Mention services**: "nginx errors" triggers relevant log checks
4. **Multi-server for distributed issues**: Include all tiers
5. **Follow up**: Ask for deeper investigation on specific findings
