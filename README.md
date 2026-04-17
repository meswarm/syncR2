[![语言-中文](https://img.shields.io/badge/语言-中文-green)](README.md)
[![Language-English](https://img.shields.io/badge/Language-English-blue)](README_EN.md)
![许可证](https://img.shields.io/badge/license-MIT-blue)

# Mesync（命令行：`syncR2`）

> 基于 YAML 配置、调用 `rclone` 将本地目录同步到兼容 S3 的对象存储（如 Cloudflare R2）的轻量命令行工具。

面向需要在多台机器或目录间维护**可重复、可审计**备份同步命令的用户：配置与命令行分离，支持手动执行、一次性跑全部任务，以及简单的定时守护循环。

## 技术栈

| 类别 | 技术 |
|------|------|
| 语言 | Python 3.11+ |
| CLI | Typer |
| 同步 | rclone（需单独安装并配置 remote） |
| 配置 | YAML（PyYAML） |

## 快速开始

### 前置要求

- Python >= 3.11
- 已安装 [rclone](https://rclone.org/)，且已配置好目标存储的 remote（例如 R2 的 S3 兼容 remote）

### 安装（开发/可编辑安装）

```bash
git clone https://github.com/OWNER/REPO.git
cd REPO
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

将 `OWNER/REPO` 换成你的 GitHub 仓库路径。全局安装也可使用 `pipx install --editable ".[dev]"` 等，见英文 README。

### 配置

1. 复制示例配置并按你的本机路径与 remote 修改（**不要**把含隐私的路径或桶名提交到公开仓库）：

```bash
cp config.example.yaml config.yaml
# 编辑 config.yaml：local_dir、remote、backup_dir、interval 等
```

仓库已 `.gitignore` 忽略 `config.yaml` / `config.local.yaml`。公开分享前请确认未将真实配置 `git add`。

2. `global.max_parallel` 当前必须为 `1`（并行执行尚未实现）。

### 本地运行

```bash
# 若当前目录存在 ./config.yaml，可省略 --config
syncR2 list
syncR2 test <job名称>
syncR2 run <job名称>
syncR2 run-all
syncR2 daemon
```

或显式指定配置：

```bash
syncR2 list --config config.example.yaml
```

首次真实同步前建议将 `global.dry_run: true` 写入临时配置，确认 `rclone` 行为与日志无误。

## 项目结构

```text
.
├── src/mesync/          # Python 包：配置解析、rclone 命令组装、runner、调度、CLI
├── tests/               # pytest
├── config.example.yaml  # 示例配置（占位路径，可公开）
├── docs/                # 内部设计与计划文档
├── pyproject.toml
├── LICENSE
└── README.md / README_EN.md
```

## 使用方法（摘要）

- **list**：列出配置中的任务名、是否启用、间隔。
- **test**：检查 rclone 可执行文件与本地 `local_dir` 是否存在。
- **run / run-all**：执行 `rclone sync`（日志写入 `global.log_dir` 下按任务分文件）。
- **daemon**：按各任务 `interval` 周期性执行（进程内循环；生产环境可再配合 systemd 等托管）。

排除规则、备份目录 `backup_dir` 与 `{{date}}` 等行为见文档与 `src/mesync/rclone.py`。

## 故障排除

- **AccessDenied**：检查 remote 对应桶/前缀与凭证权限。
- **Local directory does not exist**：修正 `local_dir` 或本机目录。
- **rclone binary not found**：安装 rclone 或设置 `global.rclone_bin`。

## 贡献指南

1. Fork 本仓库  
2. 创建分支（`git checkout -b feat/your-feature`）  
3. 提交（`git commit -m 'feat: ...'`）  
4. 推送并发起 Pull Request  

## 许可证

MIT — 见 [LICENSE](LICENSE)。
