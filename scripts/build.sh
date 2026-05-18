#!/bin/bash
# 构建脚本 - 编译 TypeScript 代码
set -e

cd "$(dirname "$0")/.."
echo "=== 构建 TypeScript 代码 ==="
npm run build
echo "=== 构建完成 ==="