# USE Method Command Reference

This document provides the complete command reference for Brendan Gregg's USE Method (Utilization, Saturation, Errors) as implemented in the server-triage plugin.

## Overview

The USE Method checks three metrics for every system resource:
- **Utilization**: Average time resource is busy servicing work
- **Saturation**: Degree to which resource has queued work it cannot service
- **Errors**: Count of error events

> "For every resource, check utilization, saturation, and errors."

---

## CPU

### Utilization

| Command | Description | Key Columns |
|---------|-------------|-------------|
| `vmstat 1 3` | System-wide CPU | us, sy, id, wa, st |
| `mpstat -P ALL 1 3` | Per-CPU breakdown | %usr, %sys, %idle, %iowait |
| `top -bn1 \| head -20` | Process-level CPU | %CPU per process |
| `ps aux --sort=-%cpu \| head` | Top CPU processes | %CPU column |

**Interpretation**:
- `us + sy` = total CPU utilization
- `wa` (iowait) = CPU waiting on I/O (disk bottleneck indicator)
- `st` (steal) = CPU stolen by hypervisor (VM contention)

### Saturation

| Command | Description | Key Metrics |
|---------|-------------|-------------|
| `vmstat 1 3` | Run queue length | `r` column |
| `cat /proc/loadavg` | Load averages | 1/5/15 min averages |
| `nproc` | CPU count | For comparison |

**Interpretation**:
- `r > nproc` = CPU saturation
- Load average > 2x cores = sustained saturation

### Errors

| Command | Description |
|---------|-------------|
| `dmesg \| grep -iE 'mce\|machine.check'` | Machine Check Exceptions |
| `journalctl -k \| grep -i error` | Kernel errors |

---

## Memory

### Utilization

| Command | Description | Key Columns |
|---------|-------------|-------------|
| `free -m` | Memory overview | used, available |
| `cat /proc/meminfo` | Detailed breakdown | MemTotal, MemAvailable |
| `vmstat 1 3` | Memory activity | free, buff, cache |

**Interpretation**:
- Use MemAvailable (not MemFree) for actual available memory
- Buffers/Cache is reclaimable - not truly "used"

### Saturation

| Command | Description | Key Metrics |
|---------|-------------|-------------|
| `vmstat 1 3` | Swap activity | si (swap in), so (swap out) |
| `sar -B 1 3` | Page scanning | pgscank, pgscand |
| `dmesg \| grep -i oom` | OOM killer activity | Any OOM events |

**Interpretation**:
- `si + so > 0` = active swapping (memory pressure)
- `si + so > 100/s` = severe memory pressure
- OOM events = system ran out of memory

### Errors

| Command | Description |
|---------|-------------|
| `dmesg \| grep -iE 'memory\|ecc\|dimm'` | Hardware memory errors |
| `journalctl -k \| grep -i 'memory\|ecc'` | Alternative for restricted dmesg |

---

## Storage I/O

### Utilization

| Command | Description | Key Columns |
|---------|-------------|-------------|
| `iostat -xz 1 3` | Disk I/O stats | %util per device |
| `sar -d 1 3` | Device utilization | %util |

**Interpretation**:
- `%util > 70%` = warning
- `%util > 90%` = critical
- First iostat line is since boot - use subsequent samples

### Saturation

| Command | Description | Key Metrics |
|---------|-------------|-------------|
| `iostat -xz 1 3` | Queue and latency | avgqu-sz, await |
| `vmstat 1 3` | Blocked processes | `b` column |
| `cat /proc/diskstats` | Raw disk stats | Queue depths |

**Interpretation**:
- `avgqu-sz > 2` = warning
- `await > 10ms` = warning, `> 50ms` = critical
- `b > 0` (sustained) = processes blocked on I/O

### Errors

| Command | Description |
|---------|-------------|
| `dmesg \| grep -iE 'error\|fail\|i/o'` | Disk I/O errors |
| `cat /sys/block/*/device/ioerr_cnt` | Device error counts |
| `smartctl -H /dev/sda` | SMART health (requires root) |

---

## Storage Capacity

### Utilization

| Command | Description | Key Columns |
|---------|-------------|-------------|
| `df -h` | Filesystem usage | Use% |
| `df -i` | Inode usage | IUse% |

**Interpretation**:
- `> 80%` = warning
- `> 90%` = critical
- 100% = immediate action required

### Errors

| Command | Description |
|---------|-------------|
| `mount \| grep 'ro,'` | Read-only remounts |
| `dmesg \| grep -iE 'ext4\|xfs\|filesystem'` | Filesystem errors |
| `findmnt --verify` | Mount consistency |

---

## Network Interfaces

### Utilization

| Command | Description | Key Columns |
|---------|-------------|-------------|
| `sar -n DEV 1 3` | Network traffic | rxkB/s, txkB/s |
| `ip -s link` | Interface stats | RX/TX bytes |
| `cat /proc/net/dev` | Raw interface stats | All counters |

### Saturation

| Command | Description | Key Metrics |
|---------|-------------|-------------|
| `netstat -s \| grep -i retrans` | TCP retransmissions | Segment retransmits |
| `ss -s` | Socket summary | Overflows, drops |
| `ip -s link` | Interface drops | TX/RX dropped |

**Interpretation**:
- Any drops = warning
- Retransmit rate > 1% = warning
- Retransmit rate > 5% = critical

### Errors

| Command | Description |
|---------|-------------|
| `ip -s link` | Interface errors | errors, dropped, overruns |
| `netstat -i` | Interface error counts | Err columns |
| `ethtool -S eth0` | NIC-level statistics | Detailed counters |

---

## Network Protocol (TCP/UDP)

### Utilization

| Command | Description | Key Metrics |
|---------|-------------|-------------|
| `ss -s` | TCP connections | established count |
| `cat /proc/net/sockstat` | Socket counts | By type |

### Saturation

| Command | Description | Key Metrics |
|---------|-------------|-------------|
| `ss -s` | Listen queue | overflow count |
| `netstat -s \| grep -i listen` | Listen drops | Drops |
| `ss -ltn` | Backlog status | Recv-Q column |

**Interpretation**:
- Non-zero Recv-Q on listening socket = backlog building
- Listen overflows = application can't accept fast enough

### Errors

| Command | Description |
|---------|-------------|
| `netstat -s` | Protocol errors | Failed connections, resets |
| `ss -s` | TCP error summary | Reset counts |

---

## Severity Thresholds

### CPU

| Metric | OK | WARNING | CRITICAL |
|--------|-------|---------|----------|
| Utilization (us+sy) | <70% | 70-90% | >90% |
| I/O Wait | <20% | 20-40% | >40% |
| Steal | <10% | 10-30% | >30% |
| Run Queue | r ≤ cores | r > cores | r > 2x cores |
| Load (1m) | < cores | > 2x cores | > 4x cores |

### Memory

| Metric | OK | WARNING | CRITICAL |
|--------|-------|---------|----------|
| Available | >20% | 10-20% | <10% |
| Swap Used | <50% | 50-80% | >80% |
| Swap I/O | 0 | >0 | >100/s |
| OOM Events | 0 | any | multiple |

### Storage I/O

| Metric | OK | WARNING | CRITICAL |
|--------|-------|---------|----------|
| %Util | <70% | 70-90% | >90% |
| Queue (avgqu-sz) | <2 | 2-10 | >10 |
| Latency (await) | <10ms | 10-50ms | >50ms |

### Storage Capacity

| Metric | OK | WARNING | CRITICAL |
|--------|-------|---------|----------|
| Filesystem | <80% | 80-90% | >90% |
| Inodes | <80% | 80-90% | >90% |

### Network

| Metric | OK | WARNING | CRITICAL |
|--------|-------|---------|----------|
| Drops | 0 | any | >100/s |
| Errors | 0 | any | >10/s |
| Retransmits | <1% | 1-5% | >5% |
| TIME_WAIT | <1000 | 1000-5000 | >5000 |

---

## Command Availability by Privilege

| Command | root | sudo | user |
|---------|------|------|------|
| vmstat, free, df | ✓ | ✓ | ✓ |
| iostat, mpstat, sar | ✓ | ✓ | ✓ |
| ps, top | ✓ | ✓ | ✓ |
| ss -tuln | ✓ | ✓ | ✓ |
| ss -tulpn (process names) | ✓ | ✓ | ✗ |
| dmesg | ✓ | ✓ | varies |
| journalctl (all) | ✓ | ✓ | user only |
| iptables -L | ✓ | ✓ | ✗ |
| smartctl | ✓ | ✓ | ✗ |
| lsof | ✓ | ✓ | own files |

---

## References

- [Brendan Gregg's USE Method](https://www.brendangregg.com/usemethod.html)
- [Linux Performance](https://www.brendangregg.com/linuxperf.html)
- [USE Method: Linux Performance Checklist](https://www.brendangregg.com/USEmethod/use-linux.html)
