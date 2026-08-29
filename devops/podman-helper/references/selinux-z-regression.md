# SELinux `:Z` Regression After Image Updates

## The Pattern

A container runs fine for weeks with bind mounts and no `:Z` label. You pull a
newer image (same tag, e.g., `:latest`), recreate the container with the same
`podman run` command, and it crashes with:

```
Error: mkdir /root/.ollama/models: permission denied
```

Or:

```
touch: cannot touch '/data/file': Permission denied
```

The host directory permissions are correct (e.g., 777 or 755 with matching
UID). Running `podman run --rm --entrypoint /bin/sh <image> -c "touch /mount/file"`
confirms the container can't write — even though `getenforce` shows Enforcing.

## Root Cause

The new image ships with different internal directory ownership or a tighter
SELinux context on the mount-point directory. In rootless podman, UID 0 inside
the container maps to the host user, so POSIX permissions aren't the issue —
SELinux is. The old image's context happened to be permissive for that path;
the new image's is not.

## Fix

Append `:Z` to every bind mount when recreating:

```bash
# Before (worked with old image, fails with new):
-v /host/data:/container/data

# After (works with both):
-v /host/data:/container/data:Z
```

`:Z` relabels the host directory for exclusive use by this container. Use `:z`
(shared) if multiple containers need the same volume.

## Real Example — Ollama on Aurora/Fedora

Host: Aurora (Fedora Immutable), SELinux enforcing.

Old image `docker.io/ollama/ollama:latest` had no issue with:
```
-v ~/projects/Promptly/data/ollama:/root/.ollama
```

After a pull brought a newer `:latest`, the same mount failed. The host
directory was 777 and owned by the host user — the fix was adding `:Z`:
```
-v ~/projects/Promptly/data/ollama:/root/.ollama:Z
```

Same pattern applies when moving from any tag to a newer build of the same tag.
