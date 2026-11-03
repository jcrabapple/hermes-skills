# prose.sh / pico.sh rsync Notes

## Compression Issue

**Problem:** `rsync` compression is not supported on prose.sh.

**Error you'll see:**
```
error: compression is currently unsupported
rsync: connection unexpectedly closed (0 bytes received so far) [sender]
rsync error: error in rsync protocol data stream (code 12) at io.c(232) [sender=3.4.1]
```

**Solution:** Use `--no-compress` flag to disable compression:

```bash
# Correct way to upload to prose.sh
rsync -av --no-compress ~/blog/relativistic-hypercomputation.md prose.sh:/

# Or for entire directory
rsync -av --no-compress --delete ~/blog/ prose.sh:/
```

### Why This Happens

pico.sh's rsync server (Go-based) doesn't support the compression negotiation that standard rsync uses. The standard `-z` compression flag causes protocol errors.

### Best Practice

Always use `--no-compress` when uploading to prose.sh or any pico.sh service.

**Updated command pattern:**
```bash
rsync -av --no-compress [local-path] prose.sh:/
```

### Related

- pico.sh SSH access: See main SKILL.md for account setup
- prose.sh: Blog publishing service (free)
- pages.sh: Static site hosting (pico+ required for >25MB)
- tuns.sh: Reverse SSH tunnel (pico+ required)
- pipe.pico.sh: Pub/sub messaging (free)
