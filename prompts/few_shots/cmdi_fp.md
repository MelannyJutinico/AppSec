# Example — Command Injection, FALSE_POSITIVE

**Code:**
```python
def touch_user_file(username):
    subprocess.run(["touch", f"/tmp/{username}"], shell=False, check=True)
```

**Expected analysis:**

- `verdict`: FALSE_POSITIVE
- `confidence`: 0.85
- `severity`: LOW
- `sanitizers_found`: [
    "`subprocess.run` invoked with a list argv and `shell=False`"
  ]
- `assumptions`: [
    "the caller cannot toggle `shell=True`",
    "argument-level abuse (e.g. filenames starting with `-`) is out of scope for shell-injection triage"
  ]
- `counter_example`: Because no shell is spawned, shell metacharacters in
  `username` (`;`, `|`, `&&`, backticks, `$(...)`) are passed literally to
  `touch` as part of the filename. There is no command substitution step.
- `reasoning`: Invoking with a list and `shell=False` is the recommended safe
  pattern. The only remaining exposure is `touch` itself misinterpreting the
  filename, which is not a command-injection vulnerability.
- `owasp_refs`: ["OWASP A03:2021", "CWE-78"]
