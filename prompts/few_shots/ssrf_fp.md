# Example — SSRF, FALSE_POSITIVE

**Code:**
```python
ALLOWED = {"api.github.com", "api.gitlab.com"}

def fetch_profile(user_url):
    parsed = urlparse(user_url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED:
        raise ValueError("host not allowed")
    return requests.get(user_url).text
```

**Expected analysis:**

- `verdict`: FALSE_POSITIVE
- `confidence`: 0.9
- `severity`: LOW
- `sanitizers_found`: ["scheme allowlist (`https`)", "hostname allowlist against `ALLOWED`"]
- `assumptions`: [
    "`urlparse` correctly identifies the hostname (no URL-parsing ambiguity bypass)",
    "`ALLOWED` contains only external, non-sensitive hosts"
  ]
- `counter_example`: Any URL whose hostname is not in the allowlist raises before
  the `requests.get` call. An attacker supplying `http://169.254.169.254/` is
  rejected by the scheme check; `http://internal.corp/` is rejected by the host
  check.
- `reasoning`: The allowlist is enforced before the sink. Scheme and host are both
  checked using `urlparse`, which is the recommended approach.
- `owasp_refs`: ["OWASP A10:2021", "CWE-918"]
