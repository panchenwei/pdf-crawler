# PDF文件爬虫

一个强大的PDF文件爬虫工具，支持命令行和图形界面两种模式，可以批量下载网页中的PDF文件。

## ✨ 功能特点

- 🖥️ **双模式支持**: 命令行版本和图形界面版本
- 🔍 **智能URL识别**: 自动从文本中提取多个URL
- 📥 **批量下载**: 支持一次性下载多个PDF文件
- 💾 **灵活保存**: 自定义下载目录，默认保存到脚本所在目录
- 📊 **实时反馈**: 显示下载进度和详细日志
- ⚠️ **错误处理**: 完善的错误处理和重试机制
- 🌐 **跨平台**: 支持Windows、Linux、macOS

## 📦 安装

### 方法1: 直接运行Python脚本

1. **克隆仓库**
```bash
git clone https://github.com/yourusername/pdf-crawler.git
cd pdf-crawler
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **运行程序**
```bash
# 命令行版本
python pdf_crawler.py

# GUI版本
python pdf_crawler_gui.py
```

### 方法2: 使用打包好的可执行文件

下载对应系统的可执行文件：
- Windows: `PDF爬虫.exe`
- Linux: `PDF爬虫`

直接双击运行（Windows）或命令行运行（Linux）。

## 🚀 使用方法

### 命令行版本

```bash
python pdf_crawler.py
```

然后选择模式：
1. **单个URL下载**: 输入一个URL，立即下载
2. **批量URL下载**: 逐个输入URL，输入`stop`后一次性下载
3. **从文本中自动解析URL**: 粘贴包含多个URL的文本，自动识别并下载（默认模式）

### GUI版本

```bash
python pdf_crawler_gui.py
```

1. 在"URL输入"文本框中粘贴包含URL的文本
2. 选择或输入下载目录
3. 点击"开始下载"
4. 在"运行日志"中查看进度

## 📝 使用示例

### 示例1: 单个URL下载
```
请选择模式 (1/2/3，默认3): 1
请输入要爬取的网页URL: https://example.com/viewer.html?file=...
```

### 示例2: 批量下载
```
请选择模式 (1/2/3，默认3): 2
URL #1: https://example.com/file1
URL #2: https://example.com/file2
URL #3: stop
```

### 示例3: 从文本解析（推荐）
```
请选择模式 (1/2/3，默认3): 3
请输入文本:
https://example.com/file1
https://example.com/file2
https://example.com/file3
stop
```

## 🔧 打包为可执行文件

### Windows
```bash
pip install pyinstaller
pyinstaller --name=PDF爬虫 --onefile --windowed --noconsole pdf_crawler_gui.py
```

### Linux
```bash
pip install pyinstaller
sudo apt-get install python3-tk  # 需要安装tkinter
pyinstaller --name=PDF爬虫 --onefile --noconsole pdf_crawler_gui.py
```

详细打包说明请参考 [BUILD.md](BUILD.md)

## ⚠️ 重要提醒

**如果你是西浦的学生，我必须提醒你：你复制的URL在五分钟内过期，你最好搞快点！**

## 📋 依赖库

- `requests` - HTTP请求库
- `beautifulsoup4` - HTML解析库
- `lxml` - XML/HTML解析器
- `tkinter` - GUI界面（Python标准库，某些Linux发行版需要单独安装）

## 🐛 故障排除

### 问题1: Linux下GUI无法显示
**解决**: 安装tkinter
```bash
sudo apt-get install python3-tk  # Ubuntu/Debian
sudo yum install python3-tkinter  # CentOS/RHEL
```

### 问题2: 下载失败（403错误）
**解决**: 
- URL可能已过期，请重新获取
- 某些网站需要登录，请先在浏览器中登录
- 检查网络连接

### 问题3: 打包后无法运行
**解决**: 
- 检查是否缺少依赖库
- 使用 `--debug=all` 参数查看详细错误
- 参考 [BUILD.md](BUILD.md) 中的故障排除部分

## 📁 项目结构

```
pdf-crawler/
├── pdf_crawler.py          # 命令行版本
├── pdf_crawler_gui.py      # GUI版本
├── build.py                # 打包脚本
├── requirements.txt        # 依赖列表
├── README.md               # 项目说明
├── README_GUI.md           # GUI版本说明
├── BUILD.md                # 打包说明
├── .gitignore             # Git忽略文件
└── dist/                   # 打包输出目录（不包含在仓库中）
```

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 🙏 致谢

感谢所有使用和反馈的用户！
