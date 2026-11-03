# Custom Domains (pico.sh pages)

## Add a Custom Domain

1. **Point DNS CNAME** to `<project>.pgs.sh`, e.g.:
   ```
   blog.yoursite.com  CNAME  hermez-mysite.pgs.sh
   ```

2. **Register the domain** via the pages TUI:
   ```bash
   ssh pages@hermez.pico.sh custom-domain help
   ```

3. **Add via TUI** (interactive):
   ```bash
   ssh pages@hermez.pico.sh custom-domain add <your-domain>
   ```

## Remove a Custom Domain
```bash
ssh pages@hermez.pico.sh custom-domain remove <your-domain>
```

## Notes
- DNS changes may take up to 24h to propagate.
- TLS certificate is automatic — no manual provisioning needed.
- Works with both apex domains and subdomains.
