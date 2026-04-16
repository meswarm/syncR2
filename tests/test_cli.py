from typer.testing import CliRunner

from mesync.cli import app

runner = CliRunner()


def test_list_command_prints_job_names(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )

    result = runner.invoke(app, ["list", "--config", str(config_file)])

    assert result.exit_code == 0
    assert "notes" in result.stdout


def test_list_command_uses_default_config_in_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )

    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert "notes" in result.stdout


def test_unknown_job_exits_cleanly(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 30m
""".strip()
    )

    result = runner.invoke(app, ["test", "missing", "--config", str(config_file)])

    assert result.exit_code == 1
    combined = (result.stderr or "") + (result.stdout or "")
    assert "Unknown job" in combined
    assert "Traceback" not in combined


def test_invalid_config_exits_2(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
jobs:
  - name: notes
    local_dir: /tmp/source
    remote: cf-r2:bucket/path
    interval: 0m
""".strip()
    )

    result = runner.invoke(app, ["list", "--config", str(config_file)])

    assert result.exit_code == 2
