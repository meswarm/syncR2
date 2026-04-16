# Mesync

Mesync is a thin Python wrapper around `rclone` for config-driven backups to R2.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Example config

See `config.example.yaml`.

## Commands

- `mesync list --config config.yaml`
- `mesync test notes --config config.yaml`
- `mesync run notes --config config.yaml`
- `mesync run-all --config config.yaml`
- `mesync daemon --config config.yaml`
