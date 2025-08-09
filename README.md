# PDF 图片提取工具集

这是一个功能强大的PDF图片提取工具集，包含四个专门的脚本，能够从PDF文档中提取各种类型的图片，包括嵌入图片、矢量图形和页面区域图片。

## 🚀 功能特点

- **多种提取策略**：支持嵌入图片、页面渲染、矢量图形、智能区域检测等多种提取方法
- **高质量输出**：支持自定义DPI，确保图片质量
- **颜色空间修正**：自动处理RGB/CMYK/灰度等颜色模式
- **智能区域检测**：自动检测页面中的图片区域
- **扫描PDF专用**：专门优化扫描版PDF的图片提取
- **反色修复**：自动检测和修复反色图片
- **批量处理**：支持大批量PDF处理
- **🆕 页面选择**：支持指定页面、页面范围、混合模式等灵活的页面选择功能

## 📦 依赖安装

在虚拟环境中安装以下依赖包：

```bash
# 激活虚拟环境
.venv\Scripts\activate.bat

# 安装依赖包（使用国内镜像）
pip install PyMuPDF -i https://pypi.tuna.tsinghua.edu.cn/simple/
pip install Pillow -i https://pypi.tuna.tsinghua.edu.cn/simple/
pip install opencv-python -i https://pypi.tuna.tsinghua.edu.cn/simple/
pip install numpy -i https://pypi.tuna.tsinghua.edu.cn/simple/
```

### 依赖说明
- **PyMuPDF (fitz)**: PDF处理和渲染
- **Pillow (PIL)**: 图像处理和格式转换
- **OpenCV**: 图像分析和区域检测
- **NumPy**: 数值计算和数组操作

## 🛠️ 脚本说明

### 1. enhanced_image_extractor.py - 增强版提取器 ⭐**推荐**

**功能**：最全面的图片提取工具，支持三种提取方法

**提取方法详解**：

#### Method 1: embedded - 嵌入图片提取
- **原理**：直接从PDF内部提取已嵌入的图片文件
- **优点**：速度快，质量高，原始格式
- **适用**：标准PDF中的照片、插图等
- **输出**：31张高质量图片（针对测试PDF）

#### Method 2: render - 页面渲染 + 区域检测 🏆**效果最好**
- **原理**：将PDF页面渲染为高分辨率图片，然后使用OpenCV进行边缘检测和轮廓分析，自动识别图片区域
- **技术细节**：
  - 使用Canny边缘检测算法
  - 形态学操作连接边缘
  - 轮廓分析过滤文本区域
  - 智能区域分割
- **优点**：能发现所有视觉图片区域，包括图表、表格、图形等
- **输出**：3000+张区域图片（包含文件名带"region"的图片）
- **文件命名**：`rendered_page{页码}_region{序号}.png`

#### Method 3: vector - 矢量图形提取
- **原理**：分析PDF中的矢量绘图对象，提取图形、图表等
- **优点**：能提取线条图、图表、几何图形
- **适用**：技术文档、图表、示意图
- **输出**：数百张矢量图形

**使用方法**：
```bash
# 使用所有方法（推荐）
python enhanced_image_extractor.py --input "your_file.pdf" --output "all_images" --method all --dpi 600

# 只使用区域检测（效果最好的方法）
python enhanced_image_extractor.py --input "your_file.pdf" --output "region_images" --method render --dpi 600

# 只提取嵌入图片
python enhanced_image_extractor.py --input "your_file.pdf" --output "embedded_images" --method embedded

# 页面选择功能 🆕
# 提取指定页面（逗号分隔）
python enhanced_image_extractor.py --input "your_file.pdf" --output "specific_pages" --method all --pages "1,5,10"

# 提取页面范围
python enhanced_image_extractor.py --input "your_file.pdf" --output "page_range" --method all --pages "1-10"

# 混合页面选择
python enhanced_image_extractor.py --input "your_file.pdf" --output "mixed_pages" --method all --pages "1-5,10,15-20"

# 只提取第100页的图片
python enhanced_image_extractor.py --input "your_file.pdf" --output "page_100" --method all --pages "100"
```

### 2. scanned_pdf_extractor.py - 扫描PDF专用提取器 🎯**扫描PDF首选**

**功能**：专门针对扫描PDF和文本PDF的智能图片提取工具

**核心特点**：
- **智能PDF类型检测**：自动识别扫描PDF vs 文本PDF
- **高级区域检测算法**：使用CLAHE对比度增强 + 多层形态学操作
- **可调节检测参数**：支持低/中/高三种灵敏度
- **适合扫描文档**：特别优化处理扫描质量不佳的PDF

**提取方法详解**：

#### Method: auto - 智能自动模式 🏆**推荐**
- **原理**：自动检测PDF类型，选择最佳提取策略
- **文本PDF**：嵌入图片提取 + 区域检测
- **扫描PDF**：智能区域检测
- **文件命名**：`scanned_page{页码}_region{序号}.png`

#### Method: regions - 智能区域检测
- **原理**：增强版区域检测算法
- **技术细节**：
  - CLAHE对比度自适应增强
  - 中值滤波降噪
  - 多级形态学操作
  - 轮廓复杂度分析
- **优势**：对扫描质量差的PDF效果显著

#### Method: embedded - 嵌入图片提取
- **功能**：同improved_image_extractor.py，但集成在统一工具中

#### Method: fullpages - 完整页面提取
- **用途**：纯扫描PDF的完整页面备份
- **适用**：无法区域检测时的备选方案

**使用方法**：
```bash
# 智能自动模式（推荐）
python scanned_pdf_extractor.py --input "scanned.pdf" --output "smart_extract" --method auto --dpi 600

# 高灵敏度区域检测（提取更多小图片）
python scanned_pdf_extractor.py --input "scanned.pdf" --output "high_sens" --method regions --sensitivity high --min-area 3000

# 处理复杂扫描PDF（禁用长宽比过滤）
python scanned_pdf_extractor.py --input "complex.pdf" --output "no_filter" --method regions --no-aspect-filter --dpi 800

# 只处理特定页面范围
python scanned_pdf_extractor.py --input "large.pdf" --output "pages_100_200" --method auto --page-range 100-200

# 扫描PDF完整页面提取
python scanned_pdf_extractor.py --input "scan.pdf" --output "full_pages" --method fullpages --dpi 600

# 页面选择功能 🆕
# 提取指定页面（逗号分隔）
python scanned_pdf_extractor.py --input "scanned.pdf" --output "specific_pages" --method auto --pages "1,5,10"

# 提取页面范围
python scanned_pdf_extractor.py --input "scanned.pdf" --output "page_range" --method auto --pages "1-10"

# 混合页面选择
python scanned_pdf_extractor.py --input "scanned.pdf" --output "mixed_pages" --method auto --pages "1-5,10,15-20"
```

### 3. improved_image_extractor.py - 改进版提取器

**功能**：专注于高质量图片提取，解决颜色问题

**特点**：
- 自动颜色空间转换（CMYK→RGB）
- 确保图片颜色正确
- 支持选择性页面提取
- 适合质量要求高的场景

**使用方法**：
```bash
# 高质量嵌入图片提取
python improved_image_extractor.py --input "your_file.pdf" --output "hq_images" --method embedded --dpi 600

# 选择性页面提取（第100-200页）
python improved_image_extractor.py --input "your_file.pdf" --output "selective" --method selective --start-page 100 --end-page 200

# 页面渲染（不包含区域检测）
python improved_image_extractor.py --input "your_file.pdf" --output "rendered" --method render --dpi 300

# 页面选择功能 🆕
# 提取指定页面（逗号分隔）
python improved_image_extractor.py --input "your_file.pdf" --output "specific_pages" --method embedded --pages "1,5,10"

# 提取页面范围
python improved_image_extractor.py --input "your_file.pdf" --output "page_range" --method embedded --pages "1-10"

# 混合页面选择
python improved_image_extractor.py --input "your_file.pdf" --output "mixed_pages" --method embedded --pages "1-5,10,15-20"
```

### 4. fix_inverted_images.py - 反色修复工具

**功能**：检测和修复图片反色问题

**原理**：
- 分析图片平均亮度
- 自动检测反色图片
- 批量修复处理

**使用方法**：
```bash
# 修复一个目录中的所有图片
python fix_inverted_images.py --input "extracted_images" --output "fixed_images"
```

## 📊 DPI设置建议

| DPI值 | 质量级别 | 适用场景 | 文件大小 |
|-------|----------|----------|----------|
| 150   | 普通     | 快速预览 | 小       |
| 300   | 标准     | 一般用途 | 中等     |
| 600   | 高质量   | 打印/分析| 大       |
| 1200  | 专业级   | 专业处理 | 很大     |

## 🎯 使用建议

### 最佳实践组合：

1. **全面提取（推荐）**：
```bash
python enhanced_image_extractor.py --input "document.pdf" --output "complete_extraction" --method all --dpi 600
```

2. **高质量区域检测**：
```bash
python enhanced_image_extractor.py --input "document.pdf" --output "regions_only" --method render --dpi 600
```

3. **质量保证**：
```bash
python improved_image_extractor.py --input "document.pdf" --output "quality_assured" --method embedded --dpi 600
```

4. **页面选择提取 🆕**：
```bash
# 只提取前10页的图片
python enhanced_image_extractor.py --input "document.pdf" --output "first_10_pages" --method all --pages "1-10"

# 提取指定重要页面
python enhanced_image_extractor.py --input "document.pdf" --output "important_pages" --method all --pages "1,5,10,20-25,50"

# 批量处理：分段提取大文档
python enhanced_image_extractor.py --input "large.pdf" --output "part1" --method all --pages "1-100"
python enhanced_image_extractor.py --input "large.pdf" --output "part2" --method all --pages "101-200"
```

### 针对不同PDF类型：

- **扫描版PDF**：使用 `scanned_pdf_extractor.py --method auto --dpi 600` ⭐**推荐**
- **标准PDF**：使用 `enhanced_image_extractor.py --method all`
- **技术文档**：使用 `enhanced_image_extractor.py --method vector`
- **混合PDF**：使用 `scanned_pdf_extractor.py --method all`

### 扫描PDF专用建议：

1. **自动智能提取**：
```bash
python scanned_pdf_extractor.py --input "scanned.pdf" --output "auto_extract" --method auto --dpi 600
```

2. **高质量扫描PDF**：
```bash
python scanned_pdf_extractor.py --input "hq_scan.pdf" --output "regions" --method regions --sensitivity high --dpi 800
```

3. **低质量扫描PDF**：
```bash
python scanned_pdf_extractor.py --input "lq_scan.pdf" --output "enhanced" --method regions --sensitivity low --no-aspect-filter --dpi 600
```

4. **页面选择扫描提取 🆕**：
```bash
# 只扫描前50页
python scanned_pdf_extractor.py --input "large_scan.pdf" --output "first_50" --method auto --pages "1-50"

# 扫描指定章节页面
python scanned_pdf_extractor.py --input "textbook.pdf" --output "chapter_1" --method auto --pages "10-25"

# 分批处理大型扫描文档
python scanned_pdf_extractor.py --input "huge_scan.pdf" --output "batch1" --method auto --pages "1-100"
python scanned_pdf_extractor.py --input "huge_scan.pdf" --output "batch2" --method auto --pages "101-200"
```

## 📈 性能对比

| 脚本 | 适用PDF类型 | 提取数量 | 处理时间 | 质量 | 特色 |
|------|-------------|----------|----------|------|------|
| enhanced (all) | 文本PDF | 3554张 | 长 | 高 | 最全面 |
| enhanced (render) | 文本PDF | 3000+张 | 中等 | 高 | **区域检测最佳** |
| scanned (auto) | 扫描PDF | 变动 | 中等 | 高 | **扫描PDF首选** |
| improved | 文本PDF | 31张 | 短 | 最高 | 颜色准确 |

### 📊 扫描PDF效果对比：

| 灵敏度 | 检测到的区域数 | 误检率 | 适用场景 |
|--------|----------------|--------|----------|
| Low | 少 | 低 | 只要明显的大图片 |
| Medium | 中等 | 适中 | 平衡检测（推荐） |
| High | 多 | 较高 | 需要所有可能的图片 |

## 🔧 故障排除

### 常见问题：

1. **图片反色**：使用 `fix_inverted_images.py` 修复
2. **提取数量少**：使用 `enhanced_image_extractor.py --method all`
3. **质量不够**：提高DPI值到600或1200
4. **内存不足**：降低DPI或分批处理页面

### 依赖问题：
```bash
# 如果OpenCV安装失败
pip install opencv-python-headless -i https://pypi.tuna.tsinghua.edu.cn/simple/

# 如果PyMuPDF安装失败
pip install --upgrade pip
pip install PyMuPDF -i https://pypi.tuna.tsinghua.edu.cn/simple/
```

## 📝 示例输出

运行后会生成以下类型的文件：
- `embedded_page1_img1.png` - 嵌入图片
- `rendered_page320_region1.png` - **页面区域图片（文本PDF效果最好）**
- `scanned_page10_region2.png` - **扫描PDF区域图片（扫描PDF效果最好）**
- `vector_page100_draw1.png` - 矢量图形
- `fullpage_page5.png` - 完整页面图片

## 💡 使用技巧

### 🎯 选择合适的脚本：
- **扫描PDF** → `scanned_pdf_extractor.py`（智能检测+专门优化）
- **文本PDF** → `enhanced_image_extractor.py`（全面提取）
- **高质量要求** → `improved_image_extractor.py`（颜色准确）

### 🆕 页面选择功能详解：
所有脚本都支持 `--pages` 参数，支持以下格式：

- **单页**：`--pages "5"` （只提取第5页）
- **多页**：`--pages "1,3,5,10"` （提取第1、3、5、10页）
- **连续范围**：`--pages "1-10"` （提取第1到10页）
- **混合格式**：`--pages "1-5,10,15-20"` （提取第1-5页、第10页、第15-20页）
- **大范围**：`--pages "100-999"` （提取第100到999页）

#### 📝 页面选择实用场景：
```bash
# 提取封面和目录
--pages "1-5"

# 提取特定章节
--pages "50-80"  

# 提取重要页面
--pages "1,10,20,30,100-110"

# 分批处理大文档（避免内存不足）
--pages "1-100"   # 第一批
--pages "101-200" # 第二批

# 跳过前言，只提取正文
--pages "11-500"
```

### 📖 扫描PDF专用技巧：
- **文件名带"scanned"的区域图片效果最好**
- 使用DPI 600-800获得最佳效果
- 低质量扫描用`--no-aspect-filter`
- 大文档用`--pages`分批处理

### 🔧 参数调优：
- `--sensitivity high`：检测更多小图片
- `--min-area 3000`：降低面积阈值
- `--dpi 800`：提高扫描质量
- `--no-aspect-filter`：保留更多异形区域
- `--pages "1-50"`：只处理前50页，节省时间和内存

## 📄 许可证

MIT License - 可自由使用和修改
