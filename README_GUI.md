# PDF文件爬虫 - GUI版本

带图形界面的PDF文件爬虫工具，支持Windows和Linux系统。

## 功能特点

- 🖥️ 图形化界面，操作简单
- 🔍 自动识别文本中的所有URL
- 📥 批量下载PDF文件
- 💾 自定义保存目录
- 📊 实时显示下载进度和日志
- ⚠️ 错误处理和重试机制

## 使用方法

### 方法1: 直接运行Python脚本

1. **安装依赖**
```bash
pip install -r requirements.txt
```

2. **运行GUI程序**
```bash
python pdf_crawler_gui.py
```

### 方法2: 打包为可执行文件

#### Windows系统

1. **安装PyInstaller**
```bash
pip install pyinstaller
```

2. **打包**
```bash
python build.py
```
或
```bash
pyinstaller --name=PDF爬虫 --onefile --windowed --noconsole pdf_crawler_gui.py
```

3. **运行**
打包完成后，双击 `dist/PDF爬虫.exe` 运行

#### Linux系统

1. **安装依赖**
```bash
pip install pyinstaller
sudo apt-get install python3-tk  # Ubuntu/Debian
```

2. **打包**
```bash
python build.py
```

3. **运行**
```bash
chmod +x dist/PDF爬虫
./dist/PDF爬虫
```

## 使用说明

1. **启动程序**: 运行GUI程序后，会显示主界面

2. **输入URL**: 
   - 在"URL输入"文本框中粘贴包含URL的文本
   - 支持多个URL，程序会自动识别
   - 可以粘贴从浏览器复制的多个URL

3. **选择下载目录**:
   - 点击"浏览"按钮选择保存位置
   - 或直接在输入框中输入路径

4. **开始下载**:
   - 点击"开始下载"按钮
   - 程序会自动解析URL并开始下载
   - 可以在"运行日志"中查看详细进度

5. **取消下载**:
   - 点击"取消"按钮可以中断下载

## 界面说明

- **重要提醒**: 显示URL过期提醒（西浦学生专用）
- **URL输入**: 多行文本框，支持粘贴多个URL
- **下载目录**: 选择或输入保存路径
- **开始下载/取消**: 控制下载操作
- **进度条**: 显示下载进度
- **运行日志**: 实时显示下载状态和错误信息

## 注意事项

1. **URL时效性**: 某些URL（如西浦系统）可能在5分钟内过期，请尽快操作

2. **网络连接**: 确保网络连接正常，某些网站可能需要VPN

3. **权限问题**: 确保有写入下载目录的权限

4. **杀毒软件**: 打包后的exe文件可能被误报，需要添加信任

## 故障排除

### 问题1: Linux下无法显示GUI
**解决**: 安装tkinter
```bash
sudo apt-get install python3-tk
```

### 问题2: 打包后无法运行
**解决**: 
- 检查是否缺少依赖库
- 尝试使用 `--debug=all` 参数查看详细错误
- 确保所有依赖都已安装

### 问题3: 下载失败（403错误）
**解决**: 
- URL可能已过期，请重新获取
- 某些网站需要登录，请先在浏览器中登录

## 技术栈

- Python 3.x
- tkinter (GUI界面)
- requests (HTTP请求)
- BeautifulSoup4 (HTML解析)
- PyInstaller (打包工具)

## 许可证

MIT License

