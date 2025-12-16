# PDF爬虫 - 打包说明

## 打包为可执行文件

### Windows系统

1. **安装依赖**
```bash
pip install pyinstaller
pip install -r requirements.txt
```

2. **打包**
```bash
# 方法1: 使用build.py脚本
python build.py

# 方法2: 直接使用PyInstaller
pyinstaller --name=PDF爬虫 --onefile --windowed --noconsole pdf_crawler_gui.py
```

3. **运行**
打包完成后，可执行文件位于 `dist/PDF爬虫.exe`

### Linux系统

1. **安装依赖**
```bash
pip install pyinstaller
pip install -r requirements.txt
```

2. **打包**
```bash
# 方法1: 使用build.py脚本
python build.py

# 方法2: 直接使用PyInstaller
pyinstaller --name=PDF爬虫 --onefile --noconsole pdf_crawler_gui.py
```

3. **运行**
打包完成后，可执行文件位于 `dist/PDF爬虫`
```bash
chmod +x dist/PDF爬虫
./dist/PDF爬虫
```

### macOS系统

1. **安装依赖**
```bash
pip install pyinstaller
pip install -r requirements.txt
```

2. **打包**
```bash
pyinstaller --name=PDF爬虫 --onefile --noconsole pdf_crawler_gui.py
```

3. **运行**
打包完成后，可执行文件位于 `dist/PDF爬虫`

## 手动打包命令

### Windows
```bash
pyinstaller --name=PDF爬虫 --onefile --windowed --noconsole --hidden-import=tkinter --hidden-import=requests --hidden-import=bs4 pdf_crawler_gui.py
```

### Linux/Mac
```bash
pyinstaller --name=PDF爬虫 --onefile --noconsole --hidden-import=tkinter --hidden-import=requests --hidden-import=bs4 pdf_crawler_gui.py
```

## 注意事项

1. **tkinter**: 确保系统已安装tkinter（Python标准库，但某些Linux发行版需要单独安装）
   - Ubuntu/Debian: `sudo apt-get install python3-tk`
   - CentOS/RHEL: `sudo yum install python3-tkinter`

2. **文件大小**: 打包后的文件可能较大（50-100MB），因为包含了Python解释器和所有依赖

3. **首次运行**: 某些杀毒软件可能会误报，需要添加信任

4. **依赖库**: 确保所有依赖都已安装：
   - requests
   - beautifulsoup4
   - lxml

## 测试

打包完成后，建议在目标系统上测试：
1. 双击运行（Windows）或命令行运行（Linux/Mac）
2. 输入测试URL
3. 选择下载目录
4. 点击"开始下载"

## 故障排除

### 问题1: 打包后无法运行
- 检查是否缺少依赖库
- 尝试使用 `--debug=all` 参数查看详细错误

### 问题2: Linux下无法显示GUI
- 确保安装了tkinter: `sudo apt-get install python3-tk`
- 检查DISPLAY环境变量

### 问题3: 文件太大
- 使用 `--exclude-module` 排除不需要的模块
- 考虑使用 `--onedir` 而不是 `--onefile`

