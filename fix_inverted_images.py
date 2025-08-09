#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复PDF提取图片的反色问题
"""

import os
import argparse
from PIL import Image, ImageOps
import shutil

def fix_inverted_images(input_dir, output_dir):
    """
    修复反色图片
    :param input_dir: 输入目录
    :param output_dir: 输出目录
    """
    if not os.path.exists(input_dir):
        print(f"❌ 输入目录不存在: {input_dir}")
        return
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    fixed_count = 0
    total_count = 0
    
    # 支持的图片格式
    image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp'}
    
    for filename in os.listdir(input_dir):
        file_path = os.path.join(input_dir, filename)
        
        # 跳过非文件
        if not os.path.isfile(file_path):
            continue
            
        # 检查文件扩展名
        _, ext = os.path.splitext(filename.lower())
        if ext not in image_extensions:
            continue
            
        total_count += 1
        
        try:
            # 打开图片
            with Image.open(file_path) as img:
                # 转换为RGB模式（如果不是的话）
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # 检测是否为反色图片
                if is_inverted_image(img):
                    # 反转颜色
                    fixed_img = ImageOps.invert(img)
                    output_path = os.path.join(output_dir, f"fixed_{filename}")
                    fixed_img.save(output_path)
                    print(f"✅ 修复反色: {filename} -> fixed_{filename}")
                    fixed_count += 1
                else:
                    # 图片正常，直接复制
                    output_path = os.path.join(output_dir, filename)
                    shutil.copy2(file_path, output_path)
                    print(f"📄 正常图片: {filename}")
                    
        except Exception as e:
            print(f"❌ 处理失败 {filename}: {e}")
    
    print(f"\n🎉 处理完成！")
    print(f"   总图片数: {total_count}")
    print(f"   修复数量: {fixed_count}")
    print(f"   输出目录: {os.path.abspath(output_dir)}")

def is_inverted_image(img):
    """
    简单检测图片是否为反色
    基于平均亮度判断：如果大部分像素是暗色（可能是反色后的结果）
    """
    # 转为灰度图计算平均亮度
    gray = img.convert('L')
    
    # 计算像素亮度的直方图
    histogram = gray.histogram()
    
    # 计算加权平均亮度 (0-255)
    total_pixels = sum(histogram)
    weighted_sum = sum(i * histogram[i] for i in range(256))
    avg_brightness = weighted_sum / total_pixels if total_pixels > 0 else 0
    
    # 如果平均亮度过低（例如小于100），可能是反色图片
    # 这个阈值可以根据实际情况调整
    return avg_brightness < 100

def main():
    parser = argparse.ArgumentParser(description="修复PDF提取图片的反色问题")
    parser.add_argument("--input", type=str, required=True, help="输入图片目录")
    parser.add_argument("--output", type=str, required=True, help="输出图片目录")
    
    args = parser.parse_args()
    
    fix_inverted_images(args.input, args.output)

if __name__ == "__main__":
    main()
