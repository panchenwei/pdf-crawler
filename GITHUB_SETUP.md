# GitHub仓库设置指南

## 步骤1: 在GitHub上创建新仓库

1. 登录GitHub
2. 点击右上角的 "+" 号，选择 "New repository"
3. 填写仓库信息：
   - Repository name: `pdf-crawler` (或你喜欢的名字)
   - Description: `PDF文件爬虫工具 - 支持命令行和GUI界面，批量下载网页中的PDF文件`
   - 选择 Public 或 Private
   - **不要**勾选 "Initialize this repository with a README"（因为我们已经有了）
4. 点击 "Create repository"

## 步骤2: 初始化本地Git仓库

在项目目录下打开终端/命令行，执行：

```bash
# 初始化Git仓库
git init

# 添加所有文件
git add .

# 提交文件
git commit -m "Initial commit: PDF爬虫工具"
```

## 步骤3: 连接到GitHub仓库

```bash
# 添加远程仓库（将YOUR_USERNAME替换为你的GitHub用户名）
git remote add origin https://github.com/YOUR_USERNAME/pdf-crawler.git

# 或者使用SSH（如果你配置了SSH密钥）
# git remote add origin git@github.com:YOUR_USERNAME/pdf-crawler.git
```

## 步骤4: 推送代码到GitHub

```bash
# 推送到main分支
git branch -M main
git push -u origin main
```

如果遇到认证问题，可能需要：
- 使用Personal Access Token（GitHub已不再支持密码认证）
- 或配置SSH密钥

## 步骤5: 设置仓库信息（可选）

1. 在GitHub仓库页面，点击 "Settings"
2. 可以设置：
   - Description
   - Topics（标签）：`python`, `pdf`, `crawler`, `web-scraping`, `gui`
   - Website（如果有）
   - 添加README徽章等

## 快速命令总结

```bash
# 1. 初始化
git init
git add .
git commit -m "Initial commit"

# 2. 连接远程仓库（替换YOUR_USERNAME）
git remote add origin https://github.com/YOUR_USERNAME/pdf-crawler.git

# 3. 推送
git branch -M main
git push -u origin main
```

## 后续更新代码

```bash
# 添加更改
git add .

# 提交更改
git commit -m "描述你的更改"

# 推送到GitHub
git push
```

## 注意事项

1. **不要上传敏感信息**: 
   - 确保 `.gitignore` 已正确配置
   - 不要提交包含个人信息的文件

2. **不要上传大文件**:
   - `dist/` 目录已在 `.gitignore` 中
   - 打包后的exe文件不要上传（太大）

3. **README.md**: 
   - 已创建，包含项目说明
   - 记得将 `YOUR_USERNAME` 替换为你的实际GitHub用户名

4. **许可证**: 
   - 已包含MIT License
   - 可以根据需要修改

## 创建Release（可选）

如果你想发布可执行文件：

1. 在GitHub仓库页面，点击 "Releases"
2. 点击 "Create a new release"
3. 填写版本号（如 v1.0.0）
4. 上传打包好的可执行文件
5. 添加发布说明

## 添加GitHub Actions自动打包（可选）

可以创建 `.github/workflows/build.yml` 来自动打包：

```yaml
name: Build

on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.9'
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pyinstaller
    - name: Build
      run: |
        pyinstaller --name=PDF爬虫 --onefile --noconsole pdf_crawler_gui.py
    - name: Upload artifacts
      uses: actions/upload-artifact@v2
      with:
        name: PDF爬虫-${{ matrix.os }}
        path: dist/
```

