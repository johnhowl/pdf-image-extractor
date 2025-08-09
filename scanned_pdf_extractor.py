#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描PDF图片提取工具
专门针对扫描PDF优化，同时兼容文本PDF
支持智能区域检测和多种灵敏度设置
"""

import fitz  # PyMuPDF
import os
import argparse
import io
from PIL import Image
import numpy as np
import cv2

class ScannedPDFImageExtractor:
    def __init__(self, pdf_path, output_dir, dpi=600, pages=None):
        """
        初始化扫描PDF图片提取器
        :param pdf_path: PDF文件路径
        :param output_dir: 输出目录
        :param dpi: 页面渲染DPI，扫描PDF推荐使用600+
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
        self.pdf_type = None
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
            
            # 检测PDF类型
            page = self.doc.load_page(0)
            text_content = page.get_text().strip()
            images = page.get_images(full=True)
            
            if len(text_content) < 100 and len(images) <= 1:
                print(f"🔍 检测到扫描版PDF（文本内容少，可能是图片格式）")
                self.pdf_type = "scanned"
            else:
                print(f"📝 检测到文本版PDF（包含可提取文本）")
                self.pdf_type = "text"
                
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
        提取PDF中直接嵌入的图片（适用于文本PDF）
        """
        print("\n🔍 方法1: 提取嵌入图片...")
        image_count = 0
        
        for page_num in self.target_pages:
            page = self.doc.load_page(page_num)
            image_list = page.get_images(full=True)
            
            if not image_list:
                continue
                
            print(f"  📄 第 {page_num+1} 页发现 {len(image_list)} 张嵌入图片")
            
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
                    
                    print(f"    ✅ 保存嵌入图片: {filename}")
                    image_count += 1
                    
                except Exception as e:
                    print(f"    ❌ 提取失败: {e}")
        
        return image_count
    
    def extract_scanned_regions(self, min_area=5000, sensitivity="medium", aspect_ratio_filter=True):
        """
        专门针对扫描PDF的智能区域检测方法
        :param min_area: 最小图片区域面积（像素）
        :param sensitivity: 检测灵敏度 ("low", "medium", "high")
        :param aspect_ratio_filter: 是否过滤极端长宽比
        """
        print(f"\n📖 扫描PDF智能区域检测 (DPI={self.dpi}, 灵敏度={sensitivity})...")
        
        # 根据灵敏度调整参数
        if sensitivity == "low":
            canny_low, canny_high = 30, 100
            kernel_size = 3
            dilate_iterations = 1
        elif sensitivity == "medium":
            canny_low, canny_high = 50, 150
            kernel_size = 5
            dilate_iterations = 2
        else:  # high
            canny_low, canny_high = 70, 200
            kernel_size = 7
            dilate_iterations = 3
            
        print(f"    🎯 最小区域面积: {min_area} 像素")
        print(f"    🔧 边缘检测参数: {canny_low}-{canny_high}")
        print(f"    📏 长宽比过滤: {'开启' if aspect_ratio_filter else '关闭'}")
        
        image_count = 0
        
        for page_num in self.target_pages:
            print(f"  📄 处理第 {page_num+1} 页...")
            
            try:
                page = self.doc.load_page(page_num)
                
                # 高质量渲染
                mat = fitz.Matrix(self.dpi/72, self.dpi/72)
                pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)
                img_data = pix.tobytes("png")
                pil_image = Image.open(io.BytesIO(img_data))
                
                # 使用优化的区域检测
                detected_regions = self.detect_image_regions(
                    pil_image, min_area, canny_low, canny_high, 
                    kernel_size, dilate_iterations, aspect_ratio_filter
                )
                
                if detected_regions:
                    print(f"    🔍 检测到 {len(detected_regions)} 个图片区域")
                    
                    for i, region in enumerate(detected_regions):
                        x1, y1, x2, y2 = region
                        cropped = pil_image.crop((x1, y1, x2, y2))
                        
                        region_filename = f"scanned_page{page_num+1}_region{i+1}.png"
                        region_path = os.path.join(self.output_dir, region_filename)
                        cropped.save(region_path, "PNG", optimize=True)
                        
                        # 计算区域信息
                        width, height = x2-x1, y2-y1
                        area = width * height
                        aspect_ratio = width / height
                        
                        print(f"    ✅ 保存区域: {region_filename} ({width}x{height}, 比例{aspect_ratio:.2f}, 面积{area})")
                        image_count += 1
                else:
                    print(f"    ⚠️  未检测到符合条件的图片区域")
                
            except Exception as e:
                print(f"    ❌ 页面处理失败: {e}")
        
        return image_count
    
    def detect_image_regions(self, pil_image, min_area, canny_low, canny_high, 
                            kernel_size, dilate_iterations, aspect_ratio_filter):
        """
        智能图片区域检测算法
        """
        try:
            np_image = np.array(pil_image)
            
            # 转换为OpenCV格式
            if len(np_image.shape) == 3 and np_image.shape[2] == 3:
                cv_image = cv2.cvtColor(np_image, cv2.COLOR_RGB2BGR)
                gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            else:
                gray = np_image
            
            # 图像预处理
            # 1. 降噪处理
            gray = cv2.medianBlur(gray, 3)
            
            # 2. 增强对比度（对扫描图片特别有效）
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            gray = clahe.apply(gray)
            
            # 3. 边缘检测
            edges = cv2.Canny(gray, canny_low, canny_high, apertureSize=3)
            
            # 4. 形态学操作 - 连接断开的边缘
            kernel = np.ones((kernel_size, kernel_size), np.uint8)
            edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
            edges = cv2.dilate(edges, kernel, iterations=dilate_iterations)
            
            # 5. 查找轮廓
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            regions = []
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                area = w * h
                
                # 基本过滤条件
                if area < min_area:
                    continue
                
                # 尺寸过滤
                if w < 50 or h < 50:
                    continue
                
                # 长宽比过滤（可选）
                if aspect_ratio_filter:
                    aspect_ratio = w / h
                    # 对扫描PDF使用更宽松的长宽比限制
                    if aspect_ratio > 15 or aspect_ratio < 0.07:
                        continue
                
                # 检查轮廓复杂度（避免选择简单的线条）
                contour_area = cv2.contourArea(contour)
                if contour_area < area * 0.3:  # 轮廓面积太小，可能是线条
                    continue
                
                regions.append((x, y, x+w, y+h))
            
            # 根据面积排序，优先处理大区域
            regions.sort(key=lambda r: (r[2]-r[0])*(r[3]-r[1]), reverse=True)
            
            return regions
            
        except Exception as e:
            print(f"    ⚠️ 区域检测失败: {e}")
            return []
    
    def extract_full_pages(self, page_range=None):
        """
        提取完整页面（用于纯扫描PDF或备用方案）
        :param page_range: 页面范围 (start, end)，已弃用，请使用 --pages 参数
        """
        print(f"\n📄 完整页面提取 (DPI={self.dpi})...")
        image_count = 0
        
        # 使用target_pages而不是page_range
        pages_to_process = self.target_pages
        
        for page_num in pages_to_process:
            print(f"  📄 提取第 {page_num+1} 页...")
            
            try:
                page = self.doc.load_page(page_num)
                
                # 高质量渲染
                mat = fitz.Matrix(self.dpi/72, self.dpi/72)
                pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)
                
                # 保存完整页面
                filename = f"fullpage_page{page_num+1}.png"
                output_path = os.path.join(self.output_dir, filename)
                pix.save(output_path)
                
                print(f"    ✅ 保存完整页面: {filename}")
                image_count += 1
                
            except Exception as e:
                print(f"    ❌ 页面提取失败: {e}")
        
        return image_count
    
    def smart_extract(self, method="auto", **kwargs):
        """
        智能提取方法 - 根据PDF类型自动选择最佳策略
        :param method: 提取方法 ("auto", "embedded", "regions", "fullpages", "all")
        """
        if not self.open_pdf():
            return 0
        
        try:
            total_images = 0
            
            print(f"🚀 开始智能提取 (方法: {method})...")
            print(f"📁 输出目录: {os.path.abspath(self.output_dir)}")
            print(f"🔍 PDF类型: {self.pdf_type}")
            
            if method == "auto":
                # 根据PDF类型自动选择
                if self.pdf_type == "text":
                    print("📝 文本PDF - 使用嵌入图片+区域检测")
                    total_images += self.extract_embedded_images()
                    total_images += self.extract_scanned_regions(**kwargs)
                else:
                    print("📖 扫描PDF - 使用区域检测")
                    total_images += self.extract_scanned_regions(**kwargs)
                    
            elif method == "embedded":
                total_images += self.extract_embedded_images()
                
            elif method == "regions":
                total_images += self.extract_scanned_regions(**kwargs)
                
            elif method == "fullpages":
                total_images += self.extract_full_pages()
                
            elif method == "all":
                total_images += self.extract_embedded_images()
                total_images += self.extract_scanned_regions(**kwargs)
                
            print(f"\n🎉 智能提取完成！总共提取了 {total_images} 张图片")
            return total_images
            
        finally:
            self.close_pdf()

def main():
    parser = argparse.ArgumentParser(description="扫描PDF图片提取工具")
    parser.add_argument("--input", type=str, required=True, help="PDF文件路径")
    parser.add_argument("--output", type=str, default="scanned_extracted_images", help="图片输出目录")
    parser.add_argument("--dpi", type=int, default=600, help="页面渲染DPI (扫描PDF推荐600+)")
    parser.add_argument("--method", type=str, 
                       choices=["auto", "embedded", "regions", "fullpages", "all"], 
                       default="auto", help="提取方法")
    parser.add_argument("--min-area", type=int, default=5000, help="最小图片区域面积（像素）")
    parser.add_argument("--sensitivity", type=str, choices=["low", "medium", "high"], 
                       default="medium", help="区域检测灵敏度")
    parser.add_argument("--no-aspect-filter", action="store_true", 
                       help="禁用长宽比过滤（保留更多区域）")
    parser.add_argument("--pages", type=str, help="页面选择: '1,3,5' 或 '1-10' 或 '1-5,10,15-20' (默认所有页面)")
    # 保留旧参数以兼容性
    parser.add_argument("--page-range", type=str, default=None, 
                       help="页面范围，格式：start-end，例如：1-10（已弃用，请使用--pages）")
    
    args = parser.parse_args()
    
    # 验证输入文件
    if not os.path.exists(args.input):
        print(f"❌ 错误：文件不存在 - {args.input}")
        return 1
    
    # 处理页面选择参数
    pages_param = args.pages
    if not pages_param and args.page_range:
        # 兼容旧的page-range参数
        print("⚠️ 警告：--page-range 参数已弃用，建议使用 --pages 参数")
        try:
            start, end = map(int, args.page_range.split('-'))
            pages_param = f"{start}-{end}"
        except:
            print(f"❌ 错误：页面范围格式不正确，应为 'start-end'")
            return 1
    
    # 创建提取器
    extractor = ScannedPDFImageExtractor(args.input, args.output, args.dpi, pages_param)
    
    # 准备参数
    kwargs = {
        'min_area': args.min_area,
        'sensitivity': args.sensitivity,
        'aspect_ratio_filter': not args.no_aspect_filter
    }
    
    # 执行提取
    extractor.smart_extract(args.method, **kwargs)
    
    return 0
    
    return 0

if __name__ == "__main__":
    exit(main())
