#!/bin/bash
# 运行脚本 - 执行门诊主诉漂移分析
set -e

cd "$(dirname "$0")/.."

# 默认参数
DEPT=${1:-""}
DATE=${2:-""}

echo "=== 运行漂移分析 ==="
if [ -n "$DEPT" ]; then
    node bin/cli.js analyze --department "$DEPT"
else
    node bin/cli.js analyze
fi

echo "=== 分析完成 ==="