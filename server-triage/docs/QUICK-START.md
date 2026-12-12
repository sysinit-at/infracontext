# Quick Start Guide

Get started with the Server Triage plugin in 5 minutes.

## Step 1: Verify SSH Access

Before using the plugin, ensure you can SSH to your target server:

```bash
ssh myserver 'echo "Connection successful"'
```

If this fails, set up SSH key authentication first:

```bash
# Generate key if you don't have one
ssh-keygen -t ed25519

# Copy to server
ssh-copy-id user@myserver
```

## Step 2: Configure SSH Hosts (Recommended)

Add your servers to `~/.ssh/config` for easy access:

```
Host myserver
    HostName 192.168.1.100
    User admin
    IdentityFile ~/.ssh/id_ed25519
```

Now you can use `myserver` as the target instead of `admin@192.168.1.100`.

## Step 3: Run Your First Triage

```bash
/triage myserver "health check"
```

You'll see:
1. Connectivity validation
2. OS and privilege detection
3. Parallel diagnostic checks
4. Summary with findings

## Step 4: Interpret Results

Results are rated by severity:

- **CRITICAL** - Fix immediately (e.g., disk full, OOM)
- **WARNING** - Investigate soon (e.g., high memory usage)
- **OK** - No issues
- **INFO** - Context information

## Common Use Cases

### Routine Health Check
```bash
/triage prod-server "daily health check"
```

### Investigating Slowness
```bash
/triage app-server "users reporting slow page loads"
```

### After an Outage
```bash
/triage db-server "database was unreachable, checking what happened"
```

### Container Problems
```bash
/triage docker-host "containers keep restarting"
```

### Multi-Server Issues
```bash
/triage "web01 web02 db01" "intermittent errors across the stack"
```

## Next Steps

- Read the full [README.md](../README.md) for detailed documentation
- Check [EXAMPLES.md](./EXAMPLES.md) for more usage scenarios
- Review [use-commands.md](../resources/use-commands.md) for the USE method reference
