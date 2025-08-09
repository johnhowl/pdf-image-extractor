#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
改进版PDF图片提取工具 - 解决反色问题
专注于高质量图片提取
"""

import fitz  # PyMuPDF
import os
import argparse
import io
from PIL import Image
import numpy as np

class ImprovedPDFImageExtractor:
    def __init__(self, pdf_path, output_dir, dpi=300, pages=None):
        """
        初始化PDF图片提取器
        :param pdf_path: PDF文件路径
        :param output_dir: 输出目录
        :param dpi: 页面渲染DPI
        :param pages: 页面选择，支持多种格式：
                     - None: 所有页面
                     - "1,3,5": 指定页面（逗号分隔）
                     - "1-10": 连续页面范围
                     - "1-5,10,15-20": 混合格式
        """
        self.pdf_path = pdf_path
        self.output_dir = output_dir
        self.dpi = dpi
        self.pages = pages
        self.doc = None
        self.target_pages = None
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
    def parse_pages(self, pages_str, total_pages):
        """
        解析页面选择字符串
        :param pages_str: 页面选择字符串，如 "1,3,5" 或 "1-10" 或 "1-5,10,15-20"
        :param total_pages: PDF总页数
        :return: 页面索引列表（0-based）
        """
        if not pages_str:
            return list(range(total_pages))
        
        pages = set()
        parts = pages_str.split(',')
        
        for part in parts:
            part = part.strip()
            if '-' in part:
                # 处理范围，如 "1-10"
                try:
                    start, end = part.split('-')
                    start = int(start.strip()) - 1  # 转为0-based
                    end = int(end.strip()) - 1      # 转为0-based
                    if start < 0:
                        start = 0
                    if end >= total_pages:
                        end = total_pages - 1
                    if start <= end:
                        pages.update(range(start, end + 1))
                except ValueError:
                    print(f"⚠️ 警告：无效的页面范围 '{part}'，跳过")
            else:
                # 处理单个页面，如 "5"
                try:
                    page_num = int(part) - 1  # 转为0-based
                    if 0 <= page_num < total_pages:
                        pages.add(page_num)
                    else:
                        print(f"⚠️ 警告：页面 {part} 超出范围，跳过")
                except ValueError:
                    print(f"⚠️ 警告：无效的页面号 '{part}'，跳过")
        
        return sorted(list(pages))
        
    def open_pdf(self):
        """打开PDF文档"""
        try:
            self.doc = fitz.open(self.pdf_path)
            total_pages = len(self.doc)
            print(f"📖 成功打开PDF: {self.pdf_path}")
            print(f"📄 总页数: {total_pages}")
            
            # 解析页面选择
            self.target_pages = self.parse_pages(self.pages, total_pages)
            if self.pages:
                print(f"🎯 选择页面: {[p+1 for p in self.target_pages]} (共 {len(self.target_pages)} 页)")
            else:
                print(f"📑 处理所有页面 (共 {len(self.target_pages)} 页)")
            
            return True
        except Exception as e:
            print(f"❌ 无法打开PDF: {e}")
            return False
    
    def close_pdf(self):
        """关闭PDF文档"""
        if self.doc:
            self.doc.close()
    
    def extract_embedded_images_improved(self):
        """
        改进的嵌入图片提取方法
        """
        print("\n🔍 方法1: 改进的嵌入图片提取...")
        image_count = 0
        
        for page_num in self.target_pages:
            page = self.doc.load_page(page_num)
            image_list = page.get_images(full=True)
            
            if not image_list:
                continue
                
            print(f"  📄 第 {page_num+1} 页发现 {len(image_list)} 张图片")
            
            for img_index, img_info in enumerate(image_list):
                try:
                    xref = img_info[0]
                    base_image = self.doc.extract_image(xref)
                    image_data = base_image["image"]
                    image_ext = base_image["ext"]
                    
                    # 使用PIL处理图片，确保正确的颜色空间
                    pil_img = Image.open(io.BytesIO(image_data))
                    
                    # 确保图片是RGB模式
                    if pil_img.mode not in ('RGB', 'RGBA'):
                        if pil_img.mode == 'CMYK':
                            pil_img = pil_img.convert('RGB')
                        elif pil_img.mode in ('L', 'P'):
                            pil_img = pil_img.convert('RGB')
                        else:
                            pil_img = pil_img.convert('RGB')
                    
                    # 生成文件名
                    filename = f"embedded_page{page_num+1}_img{img_index+1}.png"
                    output_path = os.path.join(self.output_dir, filename)
                    
                    # 保存为PNG格式，确保质量
                    pil_img.save(output_path, "PNG", optimize=True)
                    
                    print(f"    ✅ 保存: {filename}")
                    image_count += 1
                    
                except Exception as e:
                    print(f"    ❌ 提取失败: {e}")
        
        return image_count
    
    def render_pages_high_quality(self, pages_to_render=None):
        """
        高质量页面渲染方法
        :param pages_to_render: 要渲染的页面列表，None表示使用target_pages
        """
        print(f"\n🖼️  方法2: 高质量页面渲染 (DPI={self.dpi})...")
        image_count = 0
        
        if pages_to_render is None:
            pages_to_render = self.target_pages
        
        for page_num in pages_to_render:
            if page_num >= len(self.doc):
                continue
                
            print(f"  📄 渲染第 {page_num+1} 页...")
            
            try:
                page = self.doc.load_page(page_num)
                
                # 使用高质量渲染参数
                mat = fitz.Matrix(self.dpi/72, self.dpi/72)
                pix = page.get_pixmap(
                    matrix=mat,
                    colorspace=fitz.csRGB,  # 确保RGB颜色空间
                    alpha=False  # 不包含透明通道
                )
                
                # 转换为PIL图片
                img_data = pix.tobytes("png")
                pil_image = Image.open(io.BytesIO(img_data))
                
                # 确保是RGB模式
                if pil_image.mode != 'RGB':
                    pil_image = pil_image.convert('RGB')
                
                # 保存完整页面
                filename = f"page{page_num+1}_rendered.png"
                output_path = os.path.join(self.output_dir, filename)
                pil_image.save(output_path, "PNG", optimize=True)
                
                print(f"    ✅ 保存页面: {filename}")
                image_count += 1
                
            except Exception as e:
                print(f"    ❌ 页面渲染失败: {e}")
        
        return image_count
    
    def extract_selective_pages(self, start_page=1, end_page=None, step=1):
        """
        选择性提取特定页面范围的图片
        注意：此方法已弃用，请使用 --pages 参数
        :param start_page: 起始页面（1-based）
        :param end_page: 结束页面（1-based），None表示到最后一页
        :param step: 页面步长
        """
        print("⚠️ 警告：extract_selective_pages 方法已弃用，请使用 --pages 参数")
        if not self.open_pdf():
            return 0
        
        try:
            total_pages = len(self.doc)
            if end_page is None:
                end_page = total_pages
            
            # 转换为0-based索引
            start_idx = max(0, start_page - 1)
            end_idx = min(total_pages, end_page)
            
            pages_to_process = list(range(start_idx, end_idx, step))
            
            print(f"🚀 选择性提取页面 {start_page}-{end_page}，步长 {step}")
            print(f"📁 输出目录: {os.path.abspath(self.output_dir)}")
            
            total_images = 0
            
            # 提取嵌入图片
            total_images += self.extract_embedded_images_improved()
            
            # 渲染指定页面
            total_images += self.render_pages_high_quality(pages_to_process)
            
            print(f"\n🎉 提取完成！总共提取了 {total_images} 张图片")
            return total_images
            
        finally:
            self.close_pdf()
    
    def extract_all_improved(self):
        """
        改进的全量提取方法
        """
        print(f"🚀 开始改进版图片提取...")
        print(f"📁 输出目录: {os.path.abspath(self.output_dir)}")
        
        if not self.open_pdf():
            return 0
        
        try:
            total_images = 0
            
            # 只提取嵌入图片，避免大量页面渲染
            total_images += self.extract_embedded_images_improved()
            
            print(f"\n🎉 提取完成！总共提取了 {total_images} 张图片")
            return total_images
            
        finally:
            self.close_pdf()

def main():
    parser = argparse.ArgumentParser(description="改进版PDF图片提取工具")
    parser.add_argument("--input", type=str, required=True, help="PDF文件路径")
    parser.add_argument("--output", type=str, default="improved_extracted_images", help="图片输出目录")
    parser.add_argument("--dpi", type=int, default=300, help="页面渲染DPI (默认300)")
    parser.add_argument("--method", type=str, choices=["embedded", "render", "selective"], 
                       default="embedded", help="提取方法")
    parser.add_argument("--pages", type=str, help="页面选择: '1,3,5' 或 '1-10' 或 '1-5,10,15-20' (默认所有页面)")
    # 保留旧参数以兼容性，但会显示警告
    parser.add_argument("--start-page", type=int, default=1, help="起始页面（已弃用，请使用--pages）")
    parser.add_argument("--end-page", type=int, default=None, help="结束页面（已弃用，请使用--pages）")
    parser.add_argument("--step", type=int, default=1, help="页面步长（已弃用，请使用--pages）")
    
    args = parser.parse_args()
    
    # 验证输入文件
    if not os.path.exists(args.input):
        print(f"❌ 错误：文件不存在 - {args.input}")
        return 1
    
    # 创建提取器
    extractor = ImprovedPDFImageExtractor(args.input, args.output, args.dpi, args.pages)
    
    # 执行提取
    if args.method == "embedded":
        extractor.extract_all_improved()
    elif args.method == "render":
        extractor.open_pdf()
        extractor.render_pages_high_quality()
        extractor.close_pdf()
    elif args.method == "selective":
        # 兼容旧参数，但显示警告
        if not args.pages and (args.start_page != 1 or args.end_page is not None):
            print("⚠️ 警告：--start-page, --end-page 参数已弃用，建议使用 --pages 参数")
        extractor.extract_selective_pages(args.start_page, args.end_page, args.step)
    
    return 0

if __name__ == "__main__":
    exit(main())
