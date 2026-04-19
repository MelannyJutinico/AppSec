# SQL Injection (CWE-89 / OWASP A03:2021)

SQL Injection occurs when untrusted input becomes part of the SQL text a database
parses and executes. In Python it typically surfaces through `cursor.execute(...)`
when the query is built via string concatenation or f-strings.

## The safe pattern: parameterised queries

DB-API 2.0 drivers expose placeholders (`?` in `sqlite3`, `%s` in `psycopg2`,
`pymysql`). The driver binds the value server-side so no SQL parsing can be
influenced by the input:

```python
cur.execute("SELECT id FROM users WHERE username = ? AND password = ?", (u, p))
```

Anything submitted as `u`/`p` is a literal value compared to the column. Payloads
like `alice' OR '1'='1` become the literal string, not executable SQL.

## The unsafe pattern: f-strings / concatenation

```python
sql = f"SELECT id FROM users WHERE username = '{u}' AND password = '{p}'"
cur.execute(sql)
```

The attacker submits `alice' --` or `' OR 1=1 --` and the query becomes
`SELECT id FROM users WHERE username = 'alice' --...`, bypassing auth.

## Subtlety: identifiers vs values

Placeholders only bind **values**. Identifiers (table names, column names) cannot
be bound. The following is still injection:

```python
cur.execute(f"SELECT * FROM users ORDER BY {col}", ())
```

Safe patterns require an explicit allowlist of identifiers:

```python
ALLOWED_COLS = {"id", "username", "created_at"}
if col not in ALLOWED_COLS:
    raise ValueError("invalid column")
cur.execute(f"SELECT * FROM users ORDER BY {col}")
```

## Heuristics for triage

- Any `f"..."`, `"" + var`, or `"%s" % var` passed to `execute` is SQL Injection.
- `execute(query_str, (param,))` with a static `query_str` is safe at the value
  slots.
- ORM calls (`session.execute(text("SELECT ..."), ...)` with `bindparams`) follow
  the same rules — raw text concatenation is still injection.
