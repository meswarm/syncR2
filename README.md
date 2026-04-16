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

## Usage

```bash
mesync list --config config.example.yaml
mesync test notes --config config.example.yaml
mesync run notes --config config.example.yaml
mesync run-all --config config.example.yaml
mesync daemon --config config.example.yaml
```
