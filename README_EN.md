[![语言-中文](https://img.shields.io/badge/语言-中文-green)](README.md)
[![Language-English](https://img.shields.io/badge/Language-English-blue)](README_EN.md)
![License](https://img.shields.io/badge/license-MIT-blue)

# Mesync (CLI: `syncR2`)

> A small Python CLI that reads YAML config and invokes `rclone` to sync local directories to S3-compatible object storage (e.g. Cloudflare R2).

It helps you keep **repeatable, reviewable** backup/sync commands: config stays in files; you can run jobs manually, run all enabled jobs once, or use a simple in-process daemon loop.

## Tech Stack

| Category | Technology |
|----------|------------|
| Language | Python 3.11+ |
| CLI | Typer |
| Sync engine | rclone (install and configure remotes separately) |
| Config | YAML (PyYAML) |

## Getting Started

### Prerequisites

- Python >= 3.11
- [rclone](https://rclone.org/) installed and a remote configured for your bucket (e.g. R2 via S3 API)

### Installation (editable / dev)

```bash
git clone https://github.com/OWNER/REPO.git
cd REPO
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Replace `OWNER/REPO` with your GitHub path. For a global command without activating a venv, consider `pipx install --editable ".[dev]"` so `syncR2` is on your PATH.

### Configuration

1. Copy the example and edit paths/remotes (**do not** commit secrets or machine-specific paths to a public repo):

```bash
cp config.example.yaml config.yaml
# Edit config.yaml: local_dir, remote, backup_dir, interval, etc.
```

`config.yaml` and `config.local.yaml` are listed in `.gitignore`. Double-check before `git push`.

2. `global.max_parallel` must be `1` for now (parallel execution is not implemented yet).

### Running Locally

```bash
# If ./config.yaml exists in the current working directory, --config can be omitted
syncR2 list
syncR2 test <job-name>
syncR2 run <job-name>
syncR2 run-all
syncR2 daemon
```

Or pass a file explicitly:

```bash
syncR2 list --config config.example.yaml
```

Before a real sync, set `global.dry_run: true` in a temporary config to validate behavior.

## Project Structure

```text
.
├── src/mesync/          # Package: config, rclone argv builder, runner, scheduler, CLI
├── tests/               # pytest
├── config.example.yaml  # Example config (placeholder paths, safe to publish)
├── docs/                # Design / plan notes
├── pyproject.toml
├── LICENSE
└── README.md / README_EN.md
```

## Usage (summary)

- **list**: print job names, enabled flag, interval.
- **test**: verify `rclone` binary and that `local_dir` exists.
- **run / run-all**: run `rclone sync` (per-job log files under `global.log_dir`).
- **daemon**: periodic scheduling in-process; for production you may still wrap with systemd or similar.

## Troubleshooting

- **AccessDenied**: verify bucket/prefix and credentials for the remote.
- **Local directory does not exist**: fix `local_dir` or create the folder.
- **rclone binary not found**: install rclone or set `global.rclone_bin`.

## Contributing

1. Fork the repository  
2. Create a branch (`git checkout -b feat/your-feature`)  
3. Commit (`git commit -m 'feat: ...'`)  
4. Push and open a Pull Request  

## License

MIT — see [LICENSE](LICENSE).
