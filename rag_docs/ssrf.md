# Server-Side Request Forgery (CWE-918 / OWASP A10:2021)

SSRF occurs when an attacker can influence the URL a server-side HTTP client
fetches. Consequences:

- Read cloud metadata (`http://169.254.169.254/latest/meta-data/`).
- Access internal services not exposed to the internet.
- Probe ports on the internal network.
- Exfiltrate secrets.

## Unsafe pattern

```python
def fetch(url):
    return requests.get(url)
```

If `url` comes from the request (`request.args['url']`, JSON body field, webhook
payload), this is SSRF.

## Safe patterns

### Allowlist of hosts

```python
ALLOWED = {"api.github.com", "api.gitlab.com"}

def fetch(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED:
        raise ValueError("host not allowed")
    return requests.get(url)
```

The allowlist is evaluated **before** the outbound call. Both scheme and host
must be checked (otherwise `http://169.254.169.254?@api.github.com` style
userinfo tricks bypass the host check in some parsers).

### Blocking private address ranges (weaker)

Blocking RFC1918/127.0.0.0/8/169.254/16 is tempting but fragile: DNS rebinding
and IPv6 variants bypass naive checks. Prefer explicit allowlists.

## Triage heuristics

- `requests.get/post(user_controlled_url)` with no allowlist → TRUE POSITIVE.
- With allowlist on scheme AND hostname → FALSE POSITIVE (document the
  allowlist as counter-example).
- Fetching from hard-coded URLs or URLs built from enum/constants → FALSE
  POSITIVE (source is not attacker-controlled).
