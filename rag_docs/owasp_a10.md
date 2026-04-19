# OWASP A10:2021 — Server-Side Request Forgery (SSRF)

Category introduced in 2021. Impact depends on internal network topology but
generally ranges from information disclosure to full pivoting into protected
zones.

## Prevention

- Sanitize and **validate all client-supplied input data** (scheme, hostname,
  path).
- Enforce allowlists of destinations at the URL layer (scheme + hostname).
- Do not send raw responses to clients. Disable HTTP redirections where possible.
- Segment networks; the service performing outbound HTTP should not have direct
  access to cloud metadata endpoints.

## Python specifics

- `requests.get(url, allow_redirects=False)` + scheme/host allowlist is a solid
  defense-in-depth approach.
- Consider using dedicated libraries for webhook/outbound HTTP that enforce
  safety (e.g. `requests-futures` with a custom DNS resolver, or a proxy that
  blocks private ranges).
- Be wary of URL parsers disagreeing: validate with `urllib.parse.urlparse` and
  re-assemble with `urlunparse` to avoid parser-differential bypasses.
