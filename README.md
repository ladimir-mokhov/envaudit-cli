# envaudit-cli

`envaudit-cli` compares a `.env` file against a required-key schema and reports
keys that are missing, present but empty, or absent from the schema.

```
python -m envaudit.cli .env .env.example
```
