"""
打包脚本 - 使用PyInstaller打包为可执行文件
"""

import PyInstaller.__main__
import os
import sys

# 检查是否安装了PyInstaller
try:
    import PyInstaller
except ImportError:
    print("错误: 未安装PyInstaller")
    print("请运行: pip install pyinstaller")
    sys.exit(1)

# 获取脚本目录
script_dir = os.path.dirname(os.path.abspath(__file__))
script_file = os.path.join(script_dir, "pdf_crawler_gui.py")

# PyInstaller参数
args = [
    script_file,  # 要打包的脚本
    '--name=PDF爬虫',  # 可执行文件名
    '--onefile',  # 打包成单个文件
    '--windowed',  # Windows下不显示控制台窗口
    '--noconsole',  # Linux/Mac下不显示控制台
    '--icon=NONE',  # 可以指定图标文件
    '--add-data=requirements.txt;.',  # 包含requirements.txt（Windows用;分隔）
    '--hidden-import=tkinter',  # 确保包含tkinter
    '--hidden-import=requests',  # 确保包含requests
    '--hidden-import=bs4',  # 确保包含beautifulsoup4
    '--hidden-import=lxml',  # 确保包含lxml
    '--collect-all=tkinter',  # 收集tkinter的所有依赖
]

# 如果是Linux，修改分隔符
if sys.platform.startswith('linux'):
    args = [arg.replace(';', ':') for arg in args]

print("开始打包...")
print(f"脚本文件: {script_file}")
print(f"参数: {args}")

try:
    PyInstaller.__main__.run(args)
    print("\n打包完成！")
    print("可执行文件位置:")
    if sys.platform == 'win32':
        print(f"  {os.path.join(script_dir, 'dist', 'PDF爬虫.exe')}")
    else:
        print(f"  {os.path.join(script_dir, 'dist', 'PDF爬虫')}")
except Exception as e:
    print(f"打包失败: {e}")
    sys.exit(1)

