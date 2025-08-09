#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版PDF图片提取工具
支持多种提取策略：直接提取、页面渲染、OCR区域检测
"""

import fitz  # PyMuPDF
import os
import argparse
import io
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import cv2

class EnhancedPDFImageExtractor:
    def __init__(self, pdf_path, output_dir, dpi=300, pages=None):
        """
        初始化PDF图片提取器
        :param pdf_path: PDF文件路径
        :param output_dir: 输出目录
        :param dpi: 页面渲染DPI，越高质量越好但文件越大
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
    
    def extract_embedded_images(self):
        """
        方法1: 提取PDF中直接嵌入的图片
        """
        print("\n🔍 方法1: 提取嵌入图片...")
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
                    
                    # 生成文件名
                    filename = f"embedded_page{page_num+1}_img{img_index+1}.{image_ext}"
                    output_path = os.path.join(self.output_dir, filename)
                    
                    # 保存图片
                    with open(output_path, "wb") as f:
                        f.write(image_data)
                    
                    print(f"    ✅ 保存: {filename}")
                    image_count += 1
                    
                except Exception as e:
                    print(f"    ❌ 提取失败: {e}")
        
        return image_count
    
    def render_pages_as_images(self, min_area=10000):
        """
        方法2: 将PDF页面渲染为图片，然后检测可能的图片区域
        :param min_area: 最小图片区域面积（像素）
        """
        print(f"\n🖼️  方法2: 页面渲染提取 (DPI={self.dpi})...")
        image_count = 0
        
        for page_num in self.target_pages:
            print(f"  📄 处理第 {page_num+1} 页...")
            
            try:
                page = self.doc.load_page(page_num)
                
                # 渲染页面为图片 (使用正确的颜色空间)
                mat = fitz.Matrix(self.dpi/72, self.dpi/72)  # 缩放矩阵
                pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)  # 明确指定RGB颜色空间
                img_data = pix.tobytes("png")
                
                # 转换为PIL图片
                pil_image = Image.open(io.BytesIO(img_data))
                
                # 跳过保存完整页面图片，直接检测图片区域
                # 尝试检测页面中的图片区域
                detected_regions = self.detect_image_regions(pil_image, min_area)
                
                for i, region in enumerate(detected_regions):
                    x1, y1, x2, y2 = region
                    cropped = pil_image.crop((x1, y1, x2, y2))
                    
                    region_filename = f"rendered_page{page_num+1}_region{i+1}.png"
                    region_path = os.path.join(self.output_dir, region_filename)
                    cropped.save(region_path, "PNG", optimize=True)
                    print(f"    ✅ 保存图片区域: {region_filename}")
                    image_count += 1
                
            except Exception as e:
                print(f"    ❌ 页面渲染失败: {e}")
        
        return image_count
    
    def detect_image_regions(self, pil_image, min_area=10000):
        """
        检测页面中可能的图片区域
        :param pil_image: PIL图片对象
        :param min_area: 最小区域面积
        :return: 检测到的区域列表 [(x1,y1,x2,y2), ...]
        """
        try:
            # 转换为numpy数组，注意颜色通道顺序
            np_image = np.array(pil_image)
            
            # 如果是RGB图片，确保正确的颜色顺序
            if len(np_image.shape) == 3 and np_image.shape[2] == 3:
                # PIL默认是RGB，OpenCV默认是BGR，所以需要转换
                cv_image = cv2.cvtColor(np_image, cv2.COLOR_RGB2BGR)
            else:
                cv_image = np_image
            
            # 转为灰度图进行边缘检测
            if len(cv_image.shape) == 3:
                gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            else:
                gray = cv_image
            
            # 边缘检测
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            
            # 形态学操作，连接边缘
            kernel = np.ones((5,5), np.uint8)
            edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
            
            # 查找轮廓
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            regions = []
            for contour in contours:
                # 计算边界框
                x, y, w, h = cv2.boundingRect(contour)
                area = w * h
                
                # 过滤太小的区域
                if area < min_area:
                    continue
                
                # 过滤长宽比过于极端的区域（可能是文本行）
                aspect_ratio = w / h
                if aspect_ratio > 10 or aspect_ratio < 0.1:
                    continue
                
                regions.append((x, y, x+w, y+h))
            
            return regions
            
        except Exception as e:
            print(f"    ⚠️ 图片区域检测失败: {e}")
            return []
    
    def extract_vector_graphics_as_images(self):
        """
        方法3: 尝试提取矢量图形并转换为图片
        """
        print("\n🎨 方法3: 矢量图形提取...")
        image_count = 0
        
        for page_num in self.target_pages:
            try:
                page = self.doc.load_page(page_num)
                
                # 获取页面上的绘图对象
                drawings = page.get_drawings()
                
                if not drawings:
                    continue
                
                print(f"  📄 第 {page_num+1} 页发现 {len(drawings)} 个绘图对象")
                
                # 为每个绘图对象创建单独的图片
                for draw_index, drawing in enumerate(drawings):
                    try:
                        # 获取绘图的边界框
                        rect = drawing.get("rect", None)
                        if not rect:
                            continue
                        
                        # 边界框太小则跳过
                        if rect.width < 50 or rect.height < 50:
                            continue
                        
                        # 渲染这个区域 (使用正确的颜色空间)
                        clip = fitz.Rect(rect)
                        mat = fitz.Matrix(self.dpi/72, self.dpi/72)
                        pix = page.get_pixmap(matrix=mat, clip=clip, colorspace=fitz.csRGB)
                        
                        # 保存图片
                        filename = f"vector_page{page_num+1}_draw{draw_index+1}.png"
                        output_path = os.path.join(self.output_dir, filename)
                        pix.save(output_path)
                        
                        print(f"    ✅ 保存矢量图: {filename}")
                        image_count += 1
                        
                    except Exception as e:
                        print(f"    ❌ 矢量图提取失败: {e}")
                        
            except Exception as e:
                print(f"    ❌ 页面矢量图处理失败: {e}")
        
        return image_count
    
    def extract_all_methods(self):
        """
        使用所有方法提取图片
        """
        print(f"🚀 开始多方法图片提取...")
        print(f"📁 输出目录: {os.path.abspath(self.output_dir)}")
        
        if not self.open_pdf():
            return 0
        
        try:
            total_images = 0
            
            # 方法1: 嵌入图片
            total_images += self.extract_embedded_images()
            
            # 方法2: 页面渲染
            total_images += self.render_pages_as_images()
            
            # 方法3: 矢量图形
            total_images += self.extract_vector_graphics_as_images()
            
            print(f"\n🎉 提取完成！总共提取了 {total_images} 张图片")
            return total_images
            
        finally:
            self.close_pdf()

def main():
    parser = argparse.ArgumentParser(description="增强版PDF图片提取工具")
    parser.add_argument("--input", type=str, required=True, help="PDF文件路径")
    parser.add_argument("--output", type=str, default="enhanced_extracted_images", help="图片输出目录")
    parser.add_argument("--dpi", type=int, default=300, help="页面渲染DPI (默认300)")
    parser.add_argument("--method", type=str, choices=["embedded", "render", "vector", "all"], 
                       default="all", help="提取方法")
    parser.add_argument("--pages", type=str, help="页面选择: '1,3,5' 或 '1-10' 或 '1-5,10,15-20' (默认所有页面)")
    
    args = parser.parse_args()
    
    # 验证输入文件
    if not os.path.exists(args.input):
        print(f"❌ 错误：文件不存在 - {args.input}")
        return 1
    
    # 创建提取器
    extractor = EnhancedPDFImageExtractor(args.input, args.output, args.dpi, args.pages)
    
    # 执行提取
    if args.method == "all":
        extractor.extract_all_methods()
    elif args.method == "embedded":
        extractor.open_pdf()
        extractor.extract_embedded_images()
        extractor.close_pdf()
    elif args.method == "render":
        extractor.open_pdf()
        extractor.render_pages_as_images()
        extractor.close_pdf()
    elif args.method == "vector":
        extractor.open_pdf()
        extractor.extract_vector_graphics_as_images()
        extractor.close_pdf()
    
    return 0

if __name__ == "__main__":
    exit(main())
