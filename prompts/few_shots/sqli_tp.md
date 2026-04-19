# Example — SQL Injection, TRUE_POSITIVE

**Code (enclosing function):**
```python
def login(con, username, password):
    cur = con.cursor()
    sql_query = f"SELECT id FROM users WHERE username = '{username}' AND password = '{password}'"
    cur.execute(sql_query)
    return cur.fetchone()
```
Source: `username = input("Username: ")`  (line 44)

**Expected analysis:**

- `verdict`: TRUE_POSITIVE
- `confidence`: 0.97
- `severity`: CRITICAL
- `sanitizers_found`: []
- `assumptions`: ["`input()` returns attacker-controlled string"]
- `counter_example`: null
- `reasoning`: The f-string interpolates `username` directly into the SQL query, which
  is then executed as a single statement. An attacker can submit `alice' OR '1'='1`
  as the username and bypass authentication or extract data.
- `owasp_refs`: ["OWASP A03:2021", "CWE-89"]
