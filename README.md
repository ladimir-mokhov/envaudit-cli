# envaudit-cli

`envaudit-cli` compares a `.env` file against a required-key schema and reports
keys that are missing, present but empty, or absent from the schema. The schema
can be a JSON list, a JSON object with a `required` array, or another dotenv
file such as `.env.example`.

```
python -m envaudit.cli .env .env.example
```

Exit codes: 0 when the audit passes, 1 when findings exist, 2 for unreadable or
malformed input. Pass `--json` for machine-readable output and `--quiet` to
silence a passing run.

Tests use only the standard library:

```
python -m unittest discover -s tests -t .
```
