# Mesync

Mesync is a thin Python wrapper around `rclone` for config-driven backups to R2.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Example config

See `config.example.yaml`. For machine-specific paths, remotes, or other private tweaks, copy it to `config.local.yaml` (gitignored) and point `--config` at that file.

`global.max_parallel` must be `1` for now; higher values are rejected at config load until parallel job execution is implemented.

## Local verification

After `pip install -e ".[dev]"` from the repository root, smoke-test the CLI against the checked-in example:

```bash
mesync list --config config.example.yaml
mesync test notes --config config.example.yaml
```

The checked-in `config.example.yaml` includes **machine-specific** `local_dir` paths and `remote` values. On your machine, either edit paths/remotes in a **gitignored** `config.local.yaml` (recommended) or update `config.example.yaml` locally before expecting `mesync test` to pass.

Expected smoke output (names and intervals come from your YAML):

- `mesync list ...` prints one line per job, for example `notes	enabled=True	interval=30m`.
- `mesync test notes ...` prints `Job notes passed local checks` when `rclone` is installed and the `notes` job's `local_dir` exists.

For a safe first `mesync run`, enable a dry run so `rclone` is invoked with `--dry-run` and no data is changed. Either temporarily set `global.dry_run: true` in a copy of your config, or create a one-off file (for example `/tmp/mesync-dryrun.yaml`) that is identical to your real config except `global.dry_run: true`, then:

```bash
mesync run notes --config /tmp/mesync-dryrun.yaml
```

Review the logged `rclone` commands and output before switching `dry_run` off for a real sync.

## Usage

```bash
mesync list --config config.example.yaml
mesync test notes --config config.example.yaml
mesync run notes --config config.example.yaml
mesync run-all --config config.example.yaml
mesync daemon --config config.example.yaml
```

## Troubleshooting

- **`AccessDenied`**: Check that the R2 (or other) bucket and key prefix used by the job’s `remote` and `backup_dir` are allowed for your `rclone` remote credentials.
- **`Local directory does not exist`**: Fix `local_dir` in the job (or on disk) so it points at a directory that exists on this machine.
- **`rclone binary not found`**: Install `rclone` on your `PATH`, or set `global.rclone_bin` in your config to the full path of the `rclone` executable.
