# OWASP A03:2021 — Injection

Injection flaws are one of the most common classes and include SQL, NoSQL, OS
command, LDAP, XPath and expression-language injection. They occur when
user-supplied data is interpreted by a downstream parser (SQL engine, shell,
template engine) without separating code from data.

## Prevention summary

- Use **safe APIs** that avoid the interpreter entirely, or provide a
  parameterised interface (e.g. DB-API placeholders, subprocess argv lists).
- Apply **positive (allowlist) server-side input validation**.
- For any residual dynamic query, use **structured query building** with
  type-checked bindings, not string concatenation.
- Escape special characters using the interpreter-specific escape syntax as a
  last resort (e.g. `shlex.quote`).
- Use LIMIT and other SQL controls to reduce mass disclosure risk.

## Python-specific notes

- `sqlite3` uses `?` placeholders; `psycopg2`/`pymysql` use `%s`. Both bind
  server-side. Placeholders work for values, NOT identifiers.
- `subprocess` with an argv list and `shell=False` avoids shell interpretation
  of the arguments. `os.system` always invokes a shell.
- Template engines (Jinja2) auto-escape HTML but NOT SQL/shell — never embed
  untrusted input in a Jinja-rendered query or command.
