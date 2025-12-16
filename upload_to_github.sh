#!/bin/bash

echo "========================================"
echo "PDF爬虫 - GitHub上传脚本"
echo "========================================"
echo ""

echo "[1/5] 检查Git状态..."
if [ ! -d .git ]; then
    echo "初始化Git仓库..."
    git init
fi

echo ""
echo "[2/5] 添加所有文件..."
git add .

echo ""
echo "[3/5] 提交更改..."
git commit -m "Initial commit: PDF爬虫工具 - 支持命令行和GUI界面"

echo ""
echo "[4/5] 请手动执行以下命令连接GitHub仓库:"
echo ""
echo "   git remote add origin https://github.com/YOUR_USERNAME/pdf-crawler.git"
echo "   或者"
echo "   git remote add origin git@github.com:YOUR_USERNAME/pdf-crawler.git"
echo ""
echo "   请将 YOUR_USERNAME 替换为你的GitHub用户名！"
echo ""

echo "[5/5] 连接远程仓库后，执行:"
echo "   git branch -M main"
echo "   git push -u origin main"
echo ""

