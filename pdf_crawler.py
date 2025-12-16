#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF文件爬虫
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
    def __init__(self, base_url, download_dir=None):
        """
        初始化PDF爬虫
        
        Args:
            base_url: 目标网页URL
            download_dir: 下载目录路径（默认：脚本所在目录）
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

    def get_page_content(self, url):
        """
        获取网页内容
        
        Args:
            url: 网页URL
            
        Returns:
            (BeautifulSoup对象, 原始HTML内容) 或 (None, None)
        """
        try:
            print(f"正在访问: {url}")
            # 保存Cookie，某些网站需要
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            html_content = response.text
            print(f"[调试] 获取页面成功，Cookie已保存")
            return BeautifulSoup(html_content, 'html.parser'), html_content
        except requests.RequestException as e:
            print(f"获取网页内容失败: {e}")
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
        
        print(f"\n[调试] 解析URL参数:")
        print(f"  原始URL: {url}")
        print(f"  参数: {dict(params)}")
        
        # 检查常见的PDF参数名
        pdf_params = ['file', 'url', 'src', 'pdf', 'document', 'doc']
        for param in pdf_params:
            if param in params:
                for value in params[param]:
                    print(f"  找到参数 '{param}': {value[:100]}...")
                    # URL解码（可能需要多次解码）
                    decoded = unquote(value)
                    # 如果解码后仍然是编码的，再次解码
                    while '%' in decoded:
                        new_decoded = unquote(decoded)
                        if new_decoded == decoded:
                            break
                        decoded = new_decoded
                    
                    print(f"  解码后: {decoded[:200]}...")
                    
                    # 如果是相对路径，转换为绝对路径
                    if decoded.startswith('/'):
                        base_domain = f"{parsed.scheme}://{parsed.netloc}"
                        pdf_url = urljoin(base_domain, decoded)
                    elif decoded.startswith('http'):
                        pdf_url = decoded
                    else:
                        pdf_url = urljoin(self.base_url, decoded)
                    
                    print(f"  完整URL: {pdf_url}")
                    
                    # 对于file参数，总是包含（因为可能是API端点）
                    # 对于其他参数，检查是否是PDF相关的URL
                    if param == 'file' or 'pdf' in pdf_url.lower() or 'file' in pdf_url.lower() or 'browserfile' in pdf_url.lower() or '/api/' in pdf_url.lower():
                        pdf_links.append(pdf_url)
                        print(f"  ✓ 添加到下载列表")
                    else:
                        print(f"  ✗ 跳过（不符合PDF相关条件）")
        
        return pdf_links

    def extract_pdf_from_javascript(self, html_content):
        """
        从JavaScript代码中提取PDF URL
        
        Args:
            html_content: HTML内容
            
        Returns:
            PDF链接列表
        """
        pdf_links = []
        
        # 查找JavaScript中的PDF URL模式
        patterns = [
            r'["\']([^"\']*\.pdf[^"\']*)["\']',  # 引号中的.pdf
            r'url["\']?\s*[:=]\s*["\']([^"\']+)["\']',  # url: "..."
            r'src["\']?\s*[:=]\s*["\']([^"\']+)["\']',  # src: "..."
            r'file["\']?\s*[:=]\s*["\']([^"\']+)["\']',  # file: "..."
            r'["\']([^"\']*\/api\/[^"\']*File[^"\']*)["\']',  # API路径
            r'["\']([^"\']*\/api\/[^"\']*BrowserFile[^"\']*)["\']',  # BrowserFile API
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            for match in matches:
                if match.startswith('http'):
                    pdf_links.append(match)
                elif match.startswith('/'):
                    base_domain = f"{urlparse(self.base_url).scheme}://{urlparse(self.base_url).netloc}"
                    pdf_links.append(urljoin(base_domain, match))
                else:
                    pdf_links.append(urljoin(self.base_url, match))
        
        return pdf_links

    def find_pdf_links(self, soup, html_content=None):
        """
        在网页中查找所有PDF链接
        
        Args:
            soup: BeautifulSoup对象
            html_content: 原始HTML内容（可选）
            
        Returns:
            PDF链接列表
        """
        pdf_links = []
        
        # 方法1: 从URL参数中提取
        url_pdfs = self.extract_pdf_from_url_params(self.base_url)
        pdf_links.extend(url_pdfs)
        
        # 方法2: 查找所有<a>标签中的PDF链接
        for link in soup.find_all('a', href=True):
            href = link['href']
            # 检查是否是PDF链接
            if href.lower().endswith('.pdf') or 'pdf' in href.lower() or 'file' in href.lower():
                full_url = urljoin(self.base_url, href)
                pdf_links.append(full_url)
        
        # 方法3: 查找所有<img>或<embed>标签中的PDF链接
        for tag in soup.find_all(['img', 'embed', 'iframe', 'object']):
            src = tag.get('src') or tag.get('data-src') or tag.get('data-url')
            if src:
                if src.lower().endswith('.pdf') or 'pdf' in src.lower() or 'file' in src.lower():
                    full_url = urljoin(self.base_url, src)
                    pdf_links.append(full_url)
        
        # 方法4: 从JavaScript中提取PDF URL
        if html_content:
            js_pdfs = self.extract_pdf_from_javascript(html_content)
            pdf_links.extend(js_pdfs)
        else:
            # 如果没有提供原始HTML，尝试从soup中获取
            js_pdfs = self.extract_pdf_from_javascript(str(soup))
            pdf_links.extend(js_pdfs)
        
        # 方法5: 查找script标签中的配置
        for script in soup.find_all('script'):
            if script.string:
                js_pdfs = self.extract_pdf_from_javascript(script.string)
                pdf_links.extend(js_pdfs)
        
        # 去重并过滤
        pdf_links = list(set(pdf_links))
        # 过滤掉明显不是PDF的链接
        filtered_links = []
        for link in pdf_links:
            # 保留包含pdf、file、api/file、browserfile等的链接
            if any(keyword in link.lower() for keyword in ['pdf', 'file', 'browserfile', '/api/', 'document']):
                filtered_links.append(link)
        
        return filtered_links if filtered_links else pdf_links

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
        try:
            print(f"\n正在下载: {pdf_url}")
            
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
            print(f"[调试] Referer: {headers['Referer']}")
            print(f"[调试] Origin: {headers['Origin']}")
            
            response = self.session.get(pdf_url, timeout=60, stream=True, headers=headers)
            print(f"[调试] 响应状态码: {response.status_code}")
            print(f"[调试] Content-Type: {response.headers.get('Content-Type', 'N/A')}")
            print(f"[调试] Content-Length: {response.headers.get('Content-Length', 'N/A')}")
            
            # 如果是403错误，尝试显示响应内容并尝试其他方法
            if response.status_code == 403:
                try:
                    error_content = response.text[:500]
                    print(f"[调试] 403错误响应内容: {error_content}")
                    print(f"[调试] 尝试使用不同的请求方式...")
                    
                    # 尝试不使用stream模式
                    response2 = self.session.get(pdf_url, timeout=60, headers=headers, allow_redirects=True)
                    if response2.status_code == 200:
                        print(f"[调试] 不使用stream模式成功，状态码: {response2.status_code}")
                        response = response2
                    else:
                        # 尝试添加更多请求头
                        headers2 = headers.copy()
                        headers2.update({
                            'X-Requested-With': 'XMLHttpRequest',
                            'Sec-Fetch-User': '?1',
                        })
                        response3 = self.session.get(pdf_url, timeout=60, headers=headers2, allow_redirects=True)
                        if response3.status_code == 200:
                            print(f"[调试] 使用额外请求头成功")
                            response = response3
                        else:
                            response.raise_for_status()
                except Exception as e:
                    print(f"[调试] 尝试其他方法失败: {e}")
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
                print(f"✗ 错误: 下载的是HTML页面，不是PDF文件")
                if first_chunk:
                    try:
                        preview = first_chunk[:200].decode('utf-8', errors='ignore')[:100]
                        print(f"   响应内容预览: {preview}...")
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
                    print(f"⚠ 警告: 文件可能不是PDF格式（文件头不是%PDF）")
                    print(f"   Content-Type: {content_type}")
                    # 读取文件内容的前100个字符用于预览
                    try:
                        with open(temp_file, 'rb') as f:
                            preview = f.read(200).decode('utf-8', errors='ignore')[:100]
                            print(f"   文件内容预览: {preview}...")
                    except:
                        pass
                    user_confirm = input("   是否继续保存？(y/n): ").strip().lower()
                    if user_confirm != 'y':
                        print("   已取消保存")
                        temp_file.unlink()
                        return False
            
            # 验证文件是否是有效的PDF
            if not self.is_valid_pdf(temp_file):
                print(f"✗ 错误: 下载的文件不是有效的PDF文件")
                file_size = temp_file.stat().st_size
                print(f"   文件大小: {file_size} 字节")
                # 尝试读取文件内容的前100个字符
                try:
                    with open(temp_file, 'rb') as f:
                        preview = f.read(200).decode('utf-8', errors='ignore')[:100]
                        print(f"   文件内容预览: {preview}...")
                except:
                    pass
                temp_file.unlink()
                self.failed_files.append({
                    'url': pdf_url,
                    'error': '下载的文件不是有效的PDF文件'
                })
                return False
            
            # 验证通过，重命名为最终文件名
            temp_file.rename(file_path)
            
            file_size = file_path.stat().st_size
            
            # 最终验证文件是否是PDF
            if not self.is_valid_pdf(file_path):
                print(f"✗ 错误: 下载的文件不是有效的PDF文件")
                print(f"   文件大小: {file_size} 字节")
                # 尝试读取文件内容的前100个字符
                try:
                    with open(file_path, 'rb') as f:
                        preview = f.read(100).decode('utf-8', errors='ignore')
                        print(f"   文件内容预览: {preview[:100]}")
                except:
                    pass
                # 删除无效文件
                file_path.unlink()
                self.failed_files.append({
                    'url': pdf_url,
                    'error': '下载的文件不是有效的PDF文件'
                })
                return False
            
            print(f"✓ 下载成功: {filename} ({file_size / 1024:.2f} KB)")
            self.downloaded_files.append({
                'url': pdf_url,
                'filename': file_path.name,
                'size': file_size
            })
            return True
            
        except requests.RequestException as e:
            print(f"✗ 下载失败: {pdf_url} - {e}")
            self.failed_files.append({
                'url': pdf_url,
                'error': str(e)
            })
            return False
        except Exception as e:
            print(f"✗ 保存文件失败: {pdf_url} - {e}")
            self.failed_files.append({
                'url': pdf_url,
                'error': str(e)
            })
            return False

    def crawl(self):
        """
        执行爬取任务
        """
        print(f"开始爬取PDF文件...")
        print(f"目标网页: {self.base_url}")
        print(f"保存目录: {self.download_dir.absolute()}")
        print("-" * 50)
        
        # 获取网页内容
        soup, html_content = self.get_page_content(self.base_url)
        if not soup:
            print("无法获取网页内容，程序退出")
            return
        
        # 首先尝试从URL参数中提取
        print("\n步骤1: 从URL参数中提取PDF地址...")
        direct_pdf = self.extract_pdf_from_url_params(self.base_url)
        if direct_pdf:
            print(f"✓ 从URL参数中找到 {len(direct_pdf)} 个PDF地址")
            pdf_links = direct_pdf
        else:
            print("未从URL参数中找到PDF地址")
            print("\n步骤2: 从网页HTML中查找PDF链接...")
            # 查找PDF链接
            pdf_links = self.find_pdf_links(soup, html_content)
            
            if not pdf_links:
                print("未找到PDF文件链接")
                print("\n尝试其他方法...")
                # 尝试从JavaScript中查找
                print("检查页面JavaScript...")
                if html_content:
                    js_pdfs = self.extract_pdf_from_javascript(html_content)
                    if js_pdfs:
                        pdf_links = js_pdfs
                        print(f"从JavaScript中找到 {len(pdf_links)} 个可能的PDF地址")
                
                if not pdf_links:
                    print("✗ 无法找到PDF文件地址")
                    print("\n提示: 请检查:")
                    print("  1. URL是否正确")
                    print("  2. 网页是否需要登录")
                    print("  3. PDF是否通过JavaScript动态加载")
                    return
        
        print(f"找到 {len(pdf_links)} 个PDF链接")
        print("-" * 50)
        
        # 下载所有PDF文件
        for i, pdf_url in enumerate(pdf_links, 1):
            print(f"\n[{i}/{len(pdf_links)}]")
            self.download_pdf(pdf_url)
            time.sleep(1)  # 避免请求过快
        
        # 打印统计信息
        print("\n" + "=" * 50)
        print("爬取完成！")
        print(f"成功下载: {len(self.downloaded_files)} 个文件")
        print(f"失败: {len(self.failed_files)} 个文件")
        
        if self.downloaded_files:
            print("\n成功下载的文件:")
            for item in self.downloaded_files:
                print(f"  - {item['filename']} ({item['size'] / 1024:.2f} KB)")
        
        if self.failed_files:
            print("\n失败的文件:")
            for item in self.failed_files:
                print(f"  - {item['url']}: {item['error']}")


def test_url_extraction(url):
    """
    测试URL提取功能
    """
    print("\n" + "=" * 50)
    print("URL提取测试")
    print("=" * 50)
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    print(f"原始URL: {url}")
    print(f"解析的参数: {dict(params)}")
    
    if 'file' in params:
        file_param = params['file'][0]
        print(f"\nfile参数值: {file_param}")
        decoded = unquote(file_param)
        while '%' in decoded:
            new_decoded = unquote(decoded)
            if new_decoded == decoded:
                break
            decoded = new_decoded
        print(f"解码后: {decoded}")
        
        if decoded.startswith('/'):
            base_domain = f"{parsed.scheme}://{parsed.netloc}"
            full_url = urljoin(base_domain, decoded)
            print(f"完整URL: {full_url}")
            return full_url
    
    return None


def collect_urls():
    """
    收集多个URL，直到用户输入stop
    
    Returns:
        URL列表
    """
    urls = []
    print("\n提示: 输入多个URL，每输入一个按回车，输入 'stop' 结束输入")
    print("-" * 50)
    
    while True:
        url_input = input(f"URL #{len(urls) + 1} (输入 'stop' 结束，直接回车输入下一个): ").strip()
        
        if not url_input:
            print("提示: 请输入URL或输入 'stop' 结束")
            continue
        
        if url_input.lower() == 'stop':
            break
        
        # 确保URL包含协议
        if not url_input.startswith(('http://', 'https://')):
            url_input = 'https://' + url_input
        
        urls.append(url_input)
        print(f"✓ 已添加: {url_input}")
        print(f"  当前共 {len(urls)} 个URL")
        print(f"  按回车继续输入下一个地址...\n")
    
    return urls


def extract_urls_from_text(text):
    """
    从文本中自动提取所有URL
    
    Args:
        text: 包含URL的文本
        
    Returns:
        URL列表
    """
    urls = []
    
    # 方法1: 找到所有http://或https://的位置
    http_pattern = r'https?://'
    http_matches = list(re.finditer(http_pattern, text, re.IGNORECASE))
    
    if not http_matches:
        return urls
    
    # 对于每个http位置，提取完整的URL
    # URL的结束位置是：下一个http://或空白字符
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
    
    # 方法2: 如果上面的方法没有找到，使用简单的正则表达式
    if not urls:
        pattern = r'(https?://[^\s\n\r\t<>"{}|\\^`\[\]]+)'
        matches = re.findall(pattern, text)
        for url in matches:
            if not url.endswith('%'):
                url = url.rstrip('.,;:!?)')
            if len(url) > 10:
                urls.append(url)
    
    # 去重并保持顺序
    seen = set()
    unique_urls = []
    for url in urls:
        if url not in seen:
            seen.add(url)
            unique_urls.append(url)
    
    return unique_urls


def collect_urls_from_text():
    """
    从用户输入的文本中自动提取URL
    
    Returns:
        URL列表
    """
    print("\n提示: 请粘贴包含URL的文本（可以包含多个URL），输入 'stop' 结束")
    print("程序会自动识别文本中的所有URL地址")
    print("支持换行、空格等格式，会自动合并被换行打断的URL")
    print("-" * 50)
    
    all_text = []
    print("请输入文本（可以多行，输入 'stop' 结束）:")
    print("(提示: 可以直接粘贴多行文本，最后一行输入 'stop')")
    
    empty_line_count = 0
    while True:
        try:
            line = input()
            line_stripped = line.strip().lower()
            
            # 如果输入stop，立即退出
            if line_stripped == 'stop':
                print("收到停止指令，开始解析...")
                break
            
            # 如果连续3行都是空行，可能是用户粘贴完了，提示输入stop
            if not line.strip():
                empty_line_count += 1
                if empty_line_count >= 3:
                    print("检测到多行空行，请输入 'stop' 结束输入，或继续输入文本")
                    empty_line_count = 0
            else:
                empty_line_count = 0
                all_text.append(line)
        except EOFError:
            # 处理Ctrl+Z (Windows) 或 Ctrl+D (Linux/Mac)
            print("检测到EOF，开始解析...")
            break
        except KeyboardInterrupt:
            print("\n检测到中断，开始解析已输入的内容...")
            break
    
    full_text = '\n'.join(all_text)
    
    if not full_text.strip():
        print("未输入任何文本")
        return []
    
    print(f"\n收到文本长度: {len(full_text)} 字符")
    print("正在解析URL...")
    
    urls = extract_urls_from_text(full_text)
    
    if urls:
        print(f"\n✓ 找到 {len(urls)} 个URL:")
        for i, url in enumerate(urls, 1):
            # 如果URL太长，截断显示
            display_url = url if len(url) <= 120 else url[:117] + "..."
            print(f"  {i}. {display_url}")
        
        # 如果URL数量不多，显示完整URL
        if len(urls) <= 5:
            print(f"\n完整URL列表:")
            for i, url in enumerate(urls, 1):
                print(f"  {i}. {url}")
    else:
        print("\n✗ 未找到任何URL")
        print("提示: 请确保文本中包含以 http:// 或 https:// 开头的URL")
        # 显示文本预览帮助调试
        preview = full_text[:300].replace('\n', '\\n')
        print(f"文本预览（前300字符）: {preview}...")
        print("\n提示: 如果URL被换行打断，请确保URL是完整的")
    
    return urls


def main():
    """
    主函数
    """
    print("=" * 50)
    print("PDF文件爬虫 - 批量下载模式")
    print("=" * 50)
    
    # 提醒信息
    print("\n" + "⚠" * 25)
    print("⚠ 重要提醒：如果你是西浦的学生，我必须提醒你")
    print("⚠ 你复制的URL在五分钟内过期，你最好搞快点！")
    print("⚠" * 25 + "\n")
    
    # 选择模式
    print("请选择模式:")
    print("1. 单个URL下载")
    print("2. 批量URL下载（逐个输入URL，输入stop后一次性下载）")
    print("3. 从文本中自动解析URL（粘贴包含多个URL的文本，自动识别并下载）")
    mode = input("请选择 (1/2/3，默认3): ").strip()
    if not mode:
        mode = '3'
    
    if mode == '2':
        # 批量模式
        urls = collect_urls()
        
        if not urls:
            print("没有输入任何URL")
            return
        
        print(f"\n共收集到 {len(urls)} 个URL")
        print("=" * 50)
        
        default_dir = str(get_default_download_path())
        download_dir = input(f"\n请输入保存目录路径（默认: {default_dir}）: ").strip()
        # 去除用户输入中的引号（如果用户复制粘贴了带引号的路径）
        if download_dir:
            download_dir = download_dir.strip('"').strip("'")
        if not download_dir:
            download_dir = None  # 使用默认路径（脚本所在目录）
        
        # 统计所有下载的文件
        all_downloaded = []
        all_failed = []
        
        # 遍历每个URL并下载
        for i, url in enumerate(urls, 1):
            print(f"\n{'=' * 50}")
            print(f"处理第 {i}/{len(urls)} 个URL")
            print(f"{'=' * 50}")
            
            # 为每个URL创建新的爬虫实例（保持独立的session）
            crawler = PDFCrawler(url, download_dir)
            crawler.crawl()
            
            # 收集结果
            all_downloaded.extend(crawler.downloaded_files)
            all_failed.extend(crawler.failed_files)
            
            # 如果不是最后一个，稍作延迟
            if i < len(urls):
                print(f"\n等待2秒后处理下一个URL...")
                time.sleep(2)
        
        # 显示总体统计
        print("\n" + "=" * 50)
        print("批量下载完成！")
        print("=" * 50)
        print(f"总共处理: {len(urls)} 个URL")
        print(f"成功下载: {len(all_downloaded)} 个文件")
        print(f"失败: {len(all_failed)} 个文件")
        
        if all_downloaded:
            print("\n成功下载的文件:")
            for item in all_downloaded:
                print(f"  - {item['filename']} ({item['size'] / 1024:.2f} KB)")
        
        if all_failed:
                print("\n失败的文件:")
                for item in all_failed:
                    print(f"  - {item['url']}: {item['error']}")
    
    elif mode == '3':
        # 从文本中解析URL模式
        urls = collect_urls_from_text()
        
        if not urls:
            print("没有找到任何URL")
            return
        
        confirm = input(f"\n是否下载这 {len(urls)} 个URL？(y/n，默认y): ").strip().lower()
        if confirm and confirm != 'y':
            print("已取消")
            return
        
        print(f"\n共找到 {len(urls)} 个URL")
        print("=" * 50)
        
        default_dir = str(get_default_download_path())
        download_dir = input(f"\n请输入保存目录路径（默认: {default_dir}）: ").strip()
        # 去除用户输入中的引号（如果用户复制粘贴了带引号的路径）
        if download_dir:
            download_dir = download_dir.strip('"').strip("'")
        if not download_dir:
            download_dir = None  # 使用默认路径（脚本所在目录）
        
        # 统计所有下载的文件
        all_downloaded = []
        all_failed = []
        
        # 遍历每个URL并下载
        for i, url in enumerate(urls, 1):
            print(f"\n{'=' * 50}")
            print(f"处理第 {i}/{len(urls)} 个URL")
            print(f"{'=' * 50}")
            
            # 为每个URL创建新的爬虫实例（保持独立的session）
            crawler = PDFCrawler(url, download_dir)
            crawler.crawl()
            
            # 收集结果
            all_downloaded.extend(crawler.downloaded_files)
            all_failed.extend(crawler.failed_files)
            
            # 如果不是最后一个，稍作延迟
            if i < len(urls):
                print(f"\n等待2秒后处理下一个URL...")
                time.sleep(2)
        
        # 显示总体统计
        print("\n" + "=" * 50)
        print("批量下载完成！")
        print("=" * 50)
        print(f"总共处理: {len(urls)} 个URL")
        print(f"成功下载: {len(all_downloaded)} 个文件")
        print(f"失败: {len(all_failed)} 个文件")
        
        if all_downloaded:
            print("\n成功下载的文件:")
            for item in all_downloaded:
                print(f"  - {item['filename']} ({item['size'] / 1024:.2f} KB)")
        
        if all_failed:
            print("\n失败的文件:")
            for item in all_failed:
                print(f"  - {item['url']}: {item['error']}")
    
    else:
        # 单个模式（原有逻辑）
        url = input("\n请输入要爬取的网页URL: ").strip()
        if not url:
            print("URL不能为空")
            return
        
        # 确保URL包含协议
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # 测试URL提取
        test_url = test_url_extraction(url)
        
        default_dir = str("C:/Users/pa1018/Desktop/试卷-大三上/can207")
        download_dir = input(f"\n请输入保存目录路径（默认: {default_dir}）: ").strip()
        # 去除用户输入中的引号（如果用户复制粘贴了带引号的路径）
        if download_dir:
            download_dir = download_dir.strip('"').strip("'")
        if not download_dir:
            download_dir = None  # 使用默认路径（脚本所在目录）
        
        # 创建爬虫并执行
        crawler = PDFCrawler(url, download_dir)
        crawler.crawl()


if __name__ == "__main__":
    main()

