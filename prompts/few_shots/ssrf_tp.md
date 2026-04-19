# Example — SSRF, TRUE_POSITIVE

**Code:**
```python
def fetch_profile(url):
    response = requests.get(url)
    return response.text
```
Source: `url` is taken from `request.args["url"]`.

**Expected analysis:**

- `verdict`: TRUE_POSITIVE
- `confidence`: 0.9
- `severity`: HIGH
- `sanitizers_found`: []
- `assumptions`: [
    "`url` is attacker-controlled from the HTTP query string",
    "the server has network access to internal endpoints"
  ]
- `counter_example`: null
- `reasoning`: `requests.get(url)` issues an HTTP request to whatever URL the attacker
  supplies. Classic SSRF: the attacker can pivot to internal services
  (169.254.169.254, localhost:*, internal hostnames) and exfiltrate data or abuse
  cloud metadata.
- `owasp_refs`: ["OWASP A10:2021", "CWE-918"]
