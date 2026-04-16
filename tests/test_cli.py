from typer.testing import CliRunner

from mesync.cli import app

runner = CliRunner()


def test_list_command_prints_job_names(tmp_path, monkeypatch):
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
