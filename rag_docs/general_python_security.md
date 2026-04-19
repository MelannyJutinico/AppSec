# General Python web-app security notes

## Sources of attacker-controlled input in Python web apps

- Flask: `request.args`, `request.form`, `request.json`, `request.cookies`,
  `request.headers`, `request.files`.
- Django: `request.GET`, `request.POST`, `request.FILES`, `request.body`.
- FastAPI: function parameters typed with `Query`, `Body`, `Header`, `Cookie`,
  path params.
- CLI / scripts: `input()`, `sys.argv`, env vars that the user controls.

## Taint propagation

Once a value is attacker-controlled it remains attacker-controlled through:

- Variable assignment, function parameter passing, return values.
- String formatting (`f"..."`, `.format()`, `%` operator, `+` concatenation).
- Dict / list membership when keyed/indexed by untrusted input.

It is cleansed only when:

- Replaced by a constant or allowlisted value (`if x in ALLOWED: keep else use_default`).
- Coerced to a safe type that can no longer encode malicious payloads
  (e.g. `int(x)` for an integer ID — caveat: must be inside a `try/except`
  because `int("abc")` raises).
- Bound via a safe API (DB-API placeholders, subprocess argv, URL allowlist,
  HTML autoescape for XSS — not applicable to SQLi/SSRF/CMDi).

## Triage signal summary

| Pattern | Verdict |
|--|--|
| `cursor.execute(f"...")` with user input | SQLi TP |
| `cursor.execute("...?", (user,))` (static SQL) | SQLi FP |
| `requests.get(user_url)` | SSRF TP |
| `requests.get(url)` after scheme+host allowlist | SSRF FP |
| `os.system(f"... {user}")` | CMDi TP |
| `subprocess.run([...], shell=False)` | CMDi FP (shell) |
