#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF文件爬虫 - GUI版本
用于爬取网页上显示的PDF文件并保存到本地
"""

import os
import re
import requests
from urllib.parse import urljoin, urlparse, parse_qs, unquote
from bs4 import BeautifulSoup
from pathlib import Path
import time
import json
import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import threading


def get_default_download_path():
    """
    获取默认下载路径（脚本所在目录）
    
    Returns:
        默认下载路径的Path对象
    """
    # 获取脚本所在目录
    script_dir = Path(__file__).parent.absolute()
    return script_dir


class PDFCrawler:
    def __init__(self, base_url, download_dir=None, log_callback=None):
        """
        初始化PDF爬虫
        
        Args:
            base_url: 目标网页URL
            download_dir: 下载目录路径（默认：脚本所在目录）
            log_callback: 日志回调函数
        """
        self.base_url = base_url
        if download_dir is None:
            self.download_dir = get_default_download_path()
        else:
            self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True, parents=True)
        self.session = requests.Session()
        # 设置默认请求头，模拟真实浏览器
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        self.downloaded_files = []
        self.failed_files = []
        self.log_callback = log_callback
        self.is_cancelled = False

    def log(self, message):
        """输出日志"""
        if self.log_callback:
            self.log_callback(message)
        else:
            print(message)

    def get_page_content(self, url):
        """
        获取网页内容
        
        Args:
            url: 网页URL
            
        Returns:
            (BeautifulSoup对象, 原始HTML内容) 或 (None, None)
        """
        try:
            self.log(f"正在访问: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            html_content = response.text
            self.log(f"[调试] 获取页面成功，Cookie已保存")
            return BeautifulSoup(html_content, 'html.parser'), html_content
        except requests.RequestException as e:
            self.log(f"获取网页内容失败: {e}")
            return None, None

    def extract_pdf_from_url_params(self, url):
        """
        从URL参数中提取PDF文件地址
        
        Args:
            url: 网页URL
            
        Returns:
            PDF链接列表
        """
        pdf_links = []
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        
        self.log(f"\n[调试] 解析URL参数:")
        self.log(f"  原始URL: {url}")
        self.log(f"  参数: {dict(params)}")
        
        # 检查常见的PDF参数名
        pdf_params = ['file', 'url', 'src', 'pdf', 'document', 'doc']
        for param in pdf_params:
            if param in params:
                for value in params[param]:
                    self.log(f"  找到参数 '{param}': {value[:100]}...")
                    # URL解码（可能需要多次解码）
                    decoded = unquote(value)
                    # 如果解码后仍然是编码的，再次解码
                    while '%' in decoded:
                        new_decoded = unquote(decoded)
                        if new_decoded == decoded:
                            break
                        decoded = new_decoded
                    
                    self.log(f"  解码后: {decoded[:200]}...")
                    
                    # 如果是相对路径，转换为绝对路径
                    if decoded.startswith('/'):
                        base_domain = f"{parsed.scheme}://{parsed.netloc}"
                        pdf_url = urljoin(base_domain, decoded)
                    elif decoded.startswith('http'):
                        pdf_url = decoded
                    else:
                        pdf_url = urljoin(self.base_url, decoded)
                    
                    self.log(f"  完整URL: {pdf_url}")
                    
                    # 对于file参数，总是包含（因为可能是API端点）
                    # 对于其他参数，检查是否是PDF相关的URL
                    if param == 'file' or 'pdf' in pdf_url.lower() or 'file' in pdf_url.lower() or 'browserfile' in pdf_url.lower() or '/api/' in pdf_url.lower():
                        pdf_links.append(pdf_url)
                        self.log(f"  ✓ 添加到下载列表")
                    else:
                        self.log(f"  ✗ 跳过（不符合PDF相关条件）")
        
        return pdf_links

    def extract_urls_from_text(self, text):
        """
        从文本中自动提取所有URL
        
        Args:
            text: 包含URL的文本
            
        Returns:
            URL列表
        """
        urls = []
        
        # 找到所有http://或https://的位置
        http_pattern = r'https?://'
        http_matches = list(re.finditer(http_pattern, text, re.IGNORECASE))
        
        if not http_matches:
            return urls
        
        # 对于每个http位置，提取完整的URL
        for i, match in enumerate(http_matches):
            start_pos = match.start()
            
            # 确定结束位置：下一个http://或文本结束
            end_pos = len(text)
            if i + 1 < len(http_matches):
                end_pos = http_matches[i + 1].start()
            
            # 提取URL文本（从当前http到结束位置）
            url_text = text[start_pos:end_pos]
            
            # 在URL文本中查找真正的URL结束位置（遇到空白字符）
            url_match = re.match(r'(https?://[^\s\n\r\t]+)', url_text)
            
            if url_match:
                url = url_match.group(1)
                # 清理URL末尾可能的标点符号（但保留URL编码）
                if not url.endswith('%'):
                    url = url.rstrip('.,;:!?)')
                
                if len(url) > 10:
                    urls.append(url)
            else:
                # 如果正则匹配失败，手动提取到空白字符或下一个http
                url = ""
                j = start_pos
                while j < end_pos and j < len(text):
                    char = text[j]
                    # 如果遇到空白字符，停止
                    if char in '\n\r\t ':
                        break
                    url += char
                    j += 1
                
                if url and len(url) > 10:
                    if not url.endswith('%'):
                        url = url.rstrip('.,;:!?)')
                    urls.append(url)
        
        # 去重并保持顺序
        seen = set()
        unique_urls = []
        for url in urls:
            if url not in seen:
                seen.add(url)
                unique_urls.append(url)
        
        return unique_urls

    def is_valid_pdf(self, file_path):
        """
        验证文件是否是有效的PDF文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            如果是PDF返回True，否则返回False
        """
        try:
            with open(file_path, 'rb') as f:
                # 读取前4个字节，PDF文件应该以%PDF开头
                header = f.read(4)
                return header == b'%PDF'
        except:
            return False

    def download_pdf(self, pdf_url, filename=None):
        """
        下载PDF文件
        
        Args:
            pdf_url: PDF文件的URL
            filename: 保存的文件名（可选）
            
        Returns:
            成功返回True，失败返回False
        """
        if self.is_cancelled:
            return False
            
        try:
            self.log(f"\n正在下载: {pdf_url}")
            
            # 添加完整的请求头，模拟浏览器访问
            headers = {
                'Referer': self.base_url,  # 使用完整的原始URL作为Referer
                'Origin': f"{urlparse(self.base_url).scheme}://{urlparse(self.base_url).netloc}",
                'Accept': 'application/pdf,application/octet-stream,*/*',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'same-origin',
                'Cache-Control': 'max-age=0',
            }
            self.log(f"[调试] Referer: {headers['Referer']}")
            self.log(f"[调试] Origin: {headers['Origin']}")
            
            response = self.session.get(pdf_url, timeout=60, stream=True, headers=headers)
            self.log(f"[调试] 响应状态码: {response.status_code}")
            self.log(f"[调试] Content-Type: {response.headers.get('Content-Type', 'N/A')}")
            self.log(f"[调试] Content-Length: {response.headers.get('Content-Length', 'N/A')}")
            
            # 如果是403错误，尝试显示响应内容并尝试其他方法
            if response.status_code == 403:
                try:
                    error_content = response.text[:500]
                    self.log(f"[调试] 403错误响应内容: {error_content}")
                    self.log(f"[调试] 尝试使用不同的请求方式...")
                    
                    # 尝试不使用stream模式
                    response2 = self.session.get(pdf_url, timeout=60, headers=headers, allow_redirects=True)
                    if response2.status_code == 200:
                        self.log(f"[调试] 不使用stream模式成功，状态码: {response2.status_code}")
                        response = response2
                    else:
                        response.raise_for_status()
                except Exception as e:
                    self.log(f"[调试] 尝试其他方法失败: {e}")
                    response.raise_for_status()
            else:
                response.raise_for_status()
            
            # 生成文件名
            if not filename:
                parsed_url = urlparse(pdf_url)
                filename = os.path.basename(parsed_url.path)
                if not filename or not filename.endswith('.pdf'):
                    # 从URL或Content-Disposition获取文件名
                    content_disposition = response.headers.get('Content-Disposition', '')
                    if content_disposition:
                        filename_match = re.search(r'filename[^;=\n]*=(([\'"]).*?\2|[^;\n]*)', content_disposition)
                        if filename_match:
                            filename = filename_match.group(1).strip('\'"')
                    else:
                        filename = f"pdf_{int(time.time())}.pdf"
            
            # 确保文件名以.pdf结尾
            if not filename.endswith('.pdf'):
                filename += '.pdf'
            
            # 保存文件
            file_path = self.download_dir / filename
            
            # 如果文件已存在，添加序号
            counter = 1
            original_path = file_path
            while file_path.exists():
                name, ext = os.path.splitext(original_path.name)
                file_path = self.download_dir / f"{name}_{counter}{ext}"
                counter += 1
            
            # 使用临时文件先下载，然后验证
            temp_file = file_path.with_suffix('.tmp')
            first_chunk = None
            
            with open(temp_file, 'wb') as f:
                chunk_count = 0
                for chunk in response.iter_content(chunk_size=8192):
                    if self.is_cancelled:
                        temp_file.unlink()
                        return False
                    if chunk:
                        f.write(chunk)
                        # 保存第一个chunk用于验证
                        if chunk_count == 0:
                            first_chunk = chunk[:1024]
                        chunk_count += 1
            
            # 检查是否是PDF文件
            is_pdf = False
            is_html = False
            
            if first_chunk:
                is_pdf = first_chunk.startswith(b'%PDF')
                # 检查是否是HTML页面
                try:
                    text_start = first_chunk[:200].decode('utf-8', errors='ignore').lower()
                    if '<html' in text_start or '<!doctype' in text_start:
                        is_html = True
                except:
                    pass
            
            if is_html:
                self.log(f"✗ 错误: 下载的是HTML页面，不是PDF文件")
                if first_chunk:
                    try:
                        preview = first_chunk[:200].decode('utf-8', errors='ignore')[:100]
                        self.log(f"   响应内容预览: {preview}...")
                    except:
                        pass
                temp_file.unlink()
                self.failed_files.append({
                    'url': pdf_url,
                    'error': '下载的是HTML页面，不是PDF文件'
                })
                return False
            
            if not is_pdf:
                # 检查Content-Type
                content_type = response.headers.get('Content-Type', '').lower()
                if 'pdf' not in content_type:
                    self.log(f"⚠ 警告: 文件可能不是PDF格式（文件头不是%PDF）")
                    self.log(f"   Content-Type: {content_type}")
            
            # 验证文件是否是有效的PDF
            if not self.is_valid_pdf(temp_file):
                self.log(f"✗ 错误: 下载的文件不是有效的PDF文件")
                file_size = temp_file.stat().st_size
                self.log(f"   文件大小: {file_size} 字节")
                temp_file.unlink()
                self.failed_files.append({
                    'url': pdf_url,
                    'error': '下载的文件不是有效的PDF文件'
                })
                return False
            
            # 验证通过，重命名为最终文件名
            temp_file.rename(file_path)
            
            file_size = file_path.stat().st_size
            
            self.log(f"✓ 下载成功: {filename} ({file_size / 1024:.2f} KB)")
            self.downloaded_files.append({
                'url': pdf_url,
                'filename': file_path.name,
                'size': file_size
            })
            return True
            
        except requests.RequestException as e:
            self.log(f"✗ 下载失败: {pdf_url} - {e}")
            self.failed_files.append({
                'url': pdf_url,
                'error': str(e)
            })
            return False
        except Exception as e:
            self.log(f"✗ 保存文件失败: {pdf_url} - {e}")
            self.failed_files.append({
                'url': pdf_url,
                'error': str(e)
            })
            return False

    def crawl(self):
        """
        执行爬取任务
        """
        self.log(f"开始爬取PDF文件...")
        self.log(f"目标网页: {self.base_url}")
        self.log(f"保存目录: {self.download_dir.absolute()}")
        self.log("-" * 50)
        
        # 获取网页内容
        soup, html_content = self.get_page_content(self.base_url)
        if not soup:
            self.log("无法获取网页内容，程序退出")
            return
        
        # 首先尝试从URL参数中提取
        self.log("\n步骤1: 从URL参数中提取PDF地址...")
        direct_pdf = self.extract_pdf_from_url_params(self.base_url)
        if direct_pdf:
            self.log(f"✓ 从URL参数中找到 {len(direct_pdf)} 个PDF地址")
            pdf_links = direct_pdf
        else:
            self.log("未从URL参数中找到PDF地址")
            pdf_links = []
        
        if not pdf_links:
            self.log("未找到PDF文件链接")
            self.log("\n尝试其他方法...")
            return
        
        self.log(f"找到 {len(pdf_links)} 个PDF链接")
        self.log("-" * 50)
        
        # 下载所有PDF文件
        for i, pdf_url in enumerate(pdf_links, 1):
            if self.is_cancelled:
                self.log("用户取消下载")
                break
            self.log(f"\n[{i}/{len(pdf_links)}]")
            self.download_pdf(pdf_url)
            time.sleep(1)  # 避免请求过快
        
        # 打印统计信息
        self.log("\n" + "=" * 50)
        self.log("爬取完成！")
        self.log(f"成功下载: {len(self.downloaded_files)} 个文件")
        self.log(f"失败: {len(self.failed_files)} 个文件")
        
        if self.downloaded_files:
            self.log("\n成功下载的文件:")
            for item in self.downloaded_files:
                self.log(f"  - {item['filename']} ({item['size'] / 1024:.2f} KB)")
        
        if self.failed_files:
            self.log("\n失败的文件:")
            for item in self.failed_files:
                self.log(f"  - {item['url']}: {item['error']}")


class PDFCrawlerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF文件爬虫")
        self.root.geometry("900x700")
        
        # 变量
        self.download_dir = tk.StringVar(value=str(get_default_download_path()))
        self.is_running = False
        self.crawler = None
        
        self.setup_ui()
        
    def setup_ui(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 提醒信息
        warning_frame = ttk.LabelFrame(main_frame, text="⚠ 重要提醒", padding="10")
        warning_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        warning_label = ttk.Label(warning_frame, 
                                  text="如果你是西浦的学生，我必须提醒你：\n你复制的URL在五分钟内过期，你最好搞快点！",
                                  foreground="red",
                                  font=("Arial", 10, "bold"))
        warning_label.pack()
        
        # URL输入区域
        url_frame = ttk.LabelFrame(main_frame, text="URL输入", padding="10")
        url_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(url_frame, text="粘贴包含URL的文本（支持多个URL，自动识别）:").pack(anchor=tk.W)
        self.url_text = scrolledtext.ScrolledText(url_frame, height=8, wrap=tk.WORD)
        self.url_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 下载目录选择
        dir_frame = ttk.LabelFrame(main_frame, text="下载目录", padding="10")
        dir_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        dir_input_frame = ttk.Frame(dir_frame)
        dir_input_frame.pack(fill=tk.X)
        
        ttk.Label(dir_input_frame, text="保存路径:").pack(side=tk.LEFT, padx=5)
        dir_entry = ttk.Entry(dir_input_frame, textvariable=self.download_dir, width=50)
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        ttk.Button(dir_input_frame, text="浏览", command=self.browse_directory).pack(side=tk.LEFT, padx=5)
        
        # 控制按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=10)
        
        self.start_button = ttk.Button(button_frame, text="开始下载", command=self.start_download, width=20)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.cancel_button = ttk.Button(button_frame, text="取消", command=self.cancel_download, 
                                        state=tk.DISABLED, width=20)
        self.cancel_button.pack(side=tk.LEFT, padx=5)
        
        # 进度条
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # 日志输出
        log_frame = ttk.LabelFrame(main_frame, text="运行日志", padding="10")
        log_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)
        
    def browse_directory(self):
        """浏览选择下载目录"""
        directory = filedialog.askdirectory(initialdir=self.download_dir.get())
        if directory:
            self.download_dir.set(directory)
    
    def log(self, message):
        """添加日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.root.update_idletasks()
    
    def extract_urls_from_text(self, text):
        """从文本中提取URL"""
        crawler = PDFCrawler("", "")
        return crawler.extract_urls_from_text(text)
    
    def start_download(self):
        """开始下载"""
        if self.is_running:
            return
        
        # 获取URL文本
        url_text = self.url_text.get("1.0", tk.END).strip()
        if not url_text:
            messagebox.showwarning("警告", "请输入URL！")
            return
        
        # 提取URL
        self.log("正在解析URL...")
        urls = self.extract_urls_from_text(url_text)
        
        if not urls:
            messagebox.showwarning("警告", "未找到任何URL！")
            return
        
        self.log(f"找到 {len(urls)} 个URL:")
        for i, url in enumerate(urls, 1):
            self.log(f"  {i}. {url[:100]}...")
        
        # 确认下载
        if not messagebox.askyesno("确认", f"找到 {len(urls)} 个URL，是否开始下载？"):
            return
        
        # 检查下载目录
        download_dir = self.download_dir.get().strip()
        if not download_dir:
            messagebox.showerror("错误", "请选择下载目录！")
            return
        
        # 开始下载
        self.is_running = True
        self.start_button.config(state=tk.DISABLED)
        self.cancel_button.config(state=tk.NORMAL)
        self.progress.start()
        
        # 在新线程中执行下载
        thread = threading.Thread(target=self.download_thread, args=(urls, download_dir))
        thread.daemon = True
        thread.start()
    
    def download_thread(self, urls, download_dir):
        """下载线程"""
        try:
            all_downloaded = []
            all_failed = []
            
            for i, url in enumerate(urls, 1):
                if not self.is_running:
                    self.log("下载已取消")
                    break
                
                self.log(f"\n{'=' * 50}")
                self.log(f"处理第 {i}/{len(urls)} 个URL")
                self.log(f"{'=' * 50}")
                
                crawler = PDFCrawler(url, download_dir, log_callback=self.log)
                crawler.is_cancelled = not self.is_running
                crawler.crawl()
                
                all_downloaded.extend(crawler.downloaded_files)
                all_failed.extend(crawler.failed_files)
                
                if i < len(urls) and self.is_running:
                    time.sleep(2)
            
            # 显示统计
            self.log("\n" + "=" * 50)
            self.log("批量下载完成！")
            self.log(f"总共处理: {len(urls)} 个URL")
            self.log(f"成功下载: {len(all_downloaded)} 个文件")
            self.log(f"失败: {len(all_failed)} 个文件")
            
            if all_downloaded:
                self.log("\n成功下载的文件:")
                for item in all_downloaded:
                    self.log(f"  - {item['filename']} ({item['size'] / 1024:.2f} KB)")
            
            if all_failed:
                self.log("\n失败的文件:")
                for item in all_failed:
                    self.log(f"  - {item['url'][:100]}...: {item['error']}")
            
            messagebox.showinfo("完成", f"下载完成！\n成功: {len(all_downloaded)} 个\n失败: {len(all_failed)} 个")
            
        except Exception as e:
            self.log(f"错误: {e}")
            messagebox.showerror("错误", f"下载过程中出现错误: {e}")
        finally:
            self.is_running = False
            self.progress.stop()
            self.start_button.config(state=tk.NORMAL)
            self.cancel_button.config(state=tk.DISABLED)
    
    def cancel_download(self):
        """取消下载"""
        if self.is_running:
            self.is_running = False
            if self.crawler:
                self.crawler.is_cancelled = True
            self.log("正在取消下载...")


def main():
    root = tk.Tk()
    app = PDFCrawlerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

