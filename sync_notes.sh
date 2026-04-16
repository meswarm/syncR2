#!/bin/bash

# 1. 设置你的路径 (去掉了冒号后面的斜杠)
LOCAL_DIR="$HOME/Code/meswarm/notes/vault"
REMOTE_DIR="cf-r2:meswarm-notes-vault/sync"
REMOTE_TRASH="cf-r2:meswarm-notes-vault/trash"
LOG_FILE="$HOME/Code/meswarm/notes/sync/rclone_notes_sync.log"

# 2. 自动检查并创建日志文件所在的本地文件夹（防止报错）
mkdir -p "$(dirname "$LOG_FILE")"

echo "🚀 笔记自动同步守护进程已启动！"
echo "⏳ 频率：每 30 分钟 (1800秒) 同步一次。"
echo "🛑 停止方式：按 Ctrl + C"
echo "----------------------------------------"

# 3. 开启无限循环
while true; do
    echo "=========================================" >> "$LOG_FILE"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 开始执行同步..." >> "$LOG_FILE"

    # 执行 rclone 同步 (优化了 backup-dir 的拼接方式)
    rclone sync "$LOCAL_DIR" "$REMOTE_DIR" --backup-dir "${REMOTE_TRASH}/$(date +%Y%m%d)" -v >> "$LOG_FILE" 2>&1

    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 同步完成。休眠 30 分钟..." >> "$LOG_FILE"
    
    # 终端界面也会稍微提示一下，让你知道它还活着
    echo "[$(date '+%H:%M:%S')] 同步成功！等待 30 分钟..."
    
    # 命令暂停 1800 秒（即 30 分钟）
    sleep 1800
done
