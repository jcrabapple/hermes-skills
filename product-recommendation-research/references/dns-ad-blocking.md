# DNS ad-blocking: hosted vs self-hosted

Depth for comparing DNS-filtering products (Control D, NextDNS, AdGuard DNS, and self-hosted equivalents) and for deciding where a self-hosted resolver lives.

## Verify prices against the vendor's own page

- Third-party pricing writeups are unreliable here: competitors publish comparison blogs with each other's limits (often stale or inflated), and SEO aggregator sites invent numbers. Only vendor pricing pages count. The vendor page may render blank to a text extractor (JavaScript app); fall back to the checkout/license page or an official short-link rather than a third-party table.
- Trust the official FAQ on the pricing page for plan structure (free tier, refund policy) when the price table itself fails to extract.

## Hosted comparison (prices re-verify each time)

| | NextDNS Pro | AdGuard DNS Personal | Control D |
|---|---|---|---|
| Price | ~$1.99/mo or ~$19.90/yr | ~$2.49/mo or ~$29.88/yr (+VAT where applicable) | ~$30/yr mid tier, ~$60/yr top |
| Queries | Unlimited | ~10M/mo | Unlimited |
| Devices / policies | Unlimited devices and configs | ~20 devices, 5 servers, ~1,000 rules | Unlimited |
| Free tier | ~300k queries/mo, then unblocked resolution | ~300k/mo, 5 devices | Free public resolvers only, no dashboard |
| Transports | DoH, DoT, DoQ, HTTP/3 | DoH, DoT, DoQ, DNSCrypt, PQC | DoH, DoT, DoQ |
| Jurisdiction | US, log region selectable (US/EU/CH/UK) or off | Cyprus (EU/GDPR), logging optional | Canada, no-log default |

Differentiators: NextDNS wins on CNAME uncloaking (blocks trackers hiding behind first-party CNAMEs, which pure list-matching misses), per-device profiles, and the deepest third-party blocklists (OISD, Hagezi, StevenBlack); no service-level toggles or geo-proxy, community-only support. AdGuard DNS wins on maintained filter syntax, parental categories/schedules, real email support, EU jurisdiction. Control D is unique in per-service proxy redirection; instability has been a recurring user complaint (check recent community reports before recommending it as the stability pick).

Business-shaped options (DNSFilter, Cisco Umbrella, Cloudflare Gateway, CleanBrowsing) are per-seat or parental-filter products: wrong fit for a home network, mention only to dismiss.

## Self-hosted comparators

All four block identically with the same lists; differences are resolution model, policy mapping, and how fast you can diagnose a blocked domain.

- **AdGuard Home** — default pick. Single Go binary, ~30-80MB RAM, DoH/DoT/DoQ/DNSCrypt in both directions, per-client rules, DHCP, DNS rewrites, reads AdGuard filter syntax (richer than hosts files). No recursion (pair with Unbound on 127.0.0.1:5335), no native multi-instance sync (third-party sync tool exists). Watch versioning: after the 1.0 reset, minor releases may break compatibility; run stable, not beta, on the box the household depends on.
- **Pi-hole v6** — biggest community and documentation. v6 folded the web server and REST API into pihole-FTL and dropped lighttpd/PHP, but still serves no DoH/DoT to clients: needs dnscrypt-proxy or cloudflared, plus Unbound for recursion.
- **Technitium** — pick only when the user wants to own DNS: recursive + authoritative, DNSSEC signing, split-horizon, clustering, multi-network DHCP. Advanced Blocking app does per-subnet policy but does NOT read the lists on the main Blocking settings page; re-enter them. Dense UI, .NET, ~150-300MB.
- **Blocky** — Go, YAML, stateless, no web UI (REST/CLI), Prometheus metrics, Redis sync. Right for git-tracked config and no dashboard; wrong when a non-technical household member needs to allow a domain.

## Where a self-hosted resolver lives

Recon before answering (read-only, cheap, and it converts a generic opinion into a concrete one):

- Measure RTT from the user's home network: `ping -c 6 -q <candidate>` and compare to 1.1.1.1. Under ~10ms, the 'DNS over the internet is slow' objection evaporates; also `whois`/ipinfo the IP for city and provider so the answer states the physical distance.
- Check the host for port 53/853 conflicts: `ss -lntup | grep -E ':53|:853'`, whether systemd-resolved's stub is loopback-only, and whether /etc/resolv.conf is a stub symlink or a plain file pointing at a provider resolver.
- Ask the remote peer (if one exists) for RAM/CPU headroom, running containers and their published ports, firewalld state, and what binds 80/443. Read-only, change-nothing framing.

Rules that survive any specific host:

- **Never hand clients two resolvers with different policies.** DHCP-leased fallbacks are queried in parallel, so a strict+loose pair leaks everything the strict one blocks. Failover belongs in the router (try primary, fall back on failure), which is a different mechanism and does not leak.
- **Do not open port 53 to the internet.** A public 53 on a VPS gets scanned and abused for amplification even though a filtering forwarder is not a full open resolver. Restrict 53 by source IP or serve LAN/roaming via DoH/DoT only.
- **Front DoH through an existing reverse proxy that already owns 443.** Bind the filter's DoH listener to 127.0.0.1 and add one proxy-host route; no new ports, TLS already handled. Set the filter's trusted_proxies to the proxy address or every client appears as the proxy in the query log and per-client rules stop matching.
- **Android Private DNS needs DoT on 853 with a valid cert for a hostname.** An HTTP reverse-proxy tunnel cannot serve it. If 853 is fussy (firewalld port, cert file permissions under SELinux, port-label binding), DoH alone covers Android via dedicated apps (AdGuard, Intra, RethinkDNS) and desktops via browser secure-DNS settings.
- **State the failure coupling plainly.** Putting DNS on a box that reboots for maintenance or runs other workloads means the household loses name resolution when that box hiccups; a router-level fallback resolver degrades to unfiltered instead of dead. If the user only wants LAN filtering, a local always-on box wins; the remote host's case is roaming DoH/DoT plus one shared policy.
- A single hosted upstream behind a self-hosted filter is fine, but do not chain two filtering layers (filter -> hosted filter): the query log stops telling the truth. Pick one policy engine; the other hop is unfiltered.
