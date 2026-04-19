# Example — SQL Injection, FALSE_POSITIVE

**Code (enclosing function):**
```python
def new_login(con, username, password):
    cur = con.cursor()
    cur.execute(
        "SELECT id FROM users WHERE username = ? AND password = ?",
        (username, password)
    )
    return cur.fetchone()
```
Source: `username = input("Username: ")`  (line 44)

**Expected analysis:**

- `verdict`: FALSE_POSITIVE
- `confidence`: 0.95
- `severity`: LOW
- `sanitizers_found`: ["DB-API parameterised query with `?` placeholders"]
- `assumptions`: [
    "sqlite3 driver binds parameters server-side, preventing SQL syntax injection at the value slots"
  ]
- `counter_example`: The `username` and `password` are bound as parameters, not
  concatenated into the SQL text. Inputs like `alice' OR '1'='1` become literal
  strings compared to the column, not executable SQL.
- `reasoning`: The SQL string is a static constant. Placeholders protect both value
  slots. No identifier is concatenated (no `ORDER BY {col}` or similar).
- `owasp_refs`: ["OWASP A03:2021", "CWE-89"]
