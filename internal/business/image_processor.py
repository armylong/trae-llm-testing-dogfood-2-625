# image_processor.py（增强版本）
import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance

class ImageBatchProcessor:
    """增强版图片批量处理器：支持缩放、灰度化、亮度/对比度增强、格式转换、阴影去除"""
    
    # 支持的图片格式
    SUPPORTED_FORMATS = ('.jpg', '.jpeg', '.png', '.bmp', '.gif')
    
    def __init__(self, input_dir, output_dir='', process_type=''):
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.process_type = process_type
        
        # 如果没有指定输出目录，自动生成：input目录 + _ + type值
        if not self.output_dir:
            self.output_dir = f"{self.input_dir}_{self.process_type}"
        
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 统计信息
        self.stats = {
            "total": 0,
            "success": 0,
            "failed": []
        }

    def _get_processed_filename(self, original_name, process_type, suffix_info=''):
        """生成处理后的文件名：原名称_处理类型_后缀信息.后缀"""
        name, ext = os.path.splitext(original_name)
        ext = ext.lower()
        if suffix_info:
            return f"{name}_{process_type}_{suffix_info}{ext}"
        return f"{name}_{process_type}{ext}"

    def _is_valid_image(self, filename):
        """检查是否为支持的图片文件"""
        return filename.lower().endswith(self.SUPPORTED_FORMATS)

    def _open_image(self, img_path):
        """打开图片，支持多种格式（GIF仅处理第一帧）"""
        try:
            img = Image.open(img_path)
            # GIF格式只处理第一帧
            if img.format == 'GIF':
                img.seek(0)
            # 转换为RGB模式（处理RGBA等模式）
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGBA')
            return img
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 打开图片失败：{str(e)}")
            return None

    def resize_image(self, img_path, target_width=None, target_height=None, scale=None):
        """缩放图片，支持按尺寸或按比例缩放"""
        try:
            img = self._open_image(img_path)
            if img is None:
                return None
            
            original_width, original_height = img.size
            
            # 优先使用scale参数（按比例缩放）
            if scale is not None:
                target_width = int(original_width * scale)
                target_height = int(original_height * scale)
            elif target_width is None or target_height is None:
                self.stats["failed"].append(f"{img_path} - 缩放失败：未指定有效的宽度/高度或比例")
                return None
            
            # 保持比例缩放
            resized_img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            
            # 返回处理后的图片和尺寸信息（用于文件名）
            return {
                'image': resized_img,
                'width': target_width,
                'height': target_height
            }
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 缩放失败：{str(e)}")
            return None

    def grayscale_image(self, img_path):
        """灰度化处理"""
        try:
            img = self._open_image(img_path)
            if img is None:
                return None
            
            # 转换为灰度图
            if img.mode == 'RGBA':
                # 如果有透明通道，先转为RGB再转灰度
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[3])
                gray_img = background.convert('L')
            else:
                gray_img = img.convert('L')
            
            width, height = gray_img.size
            return {
                'image': gray_img,
                'width': width,
                'height': height
            }
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 灰度化失败：{str(e)}")
            return None

    def enhance_image(self, img_path, brightness=1.0, contrast=1.0):
        """亮度/对比度增强"""
        try:
            img = self._open_image(img_path)
            if img is None:
                return None
            
            # 转换为RGB模式（处理RGBA等模式）
            if img.mode == 'RGBA':
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[3])
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # 调整亮度
            if brightness != 1.0:
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(brightness)
            
            # 调整对比度
            if contrast != 1.0:
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(contrast)
            
            width, height = img.size
            return {
                'image': img,
                'width': width,
                'height': height,
                'brightness': brightness,
                'contrast': contrast
            }
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 增强失败：{str(e)}")
            return None

    def convert_image(self, img_path, target_format='jpg'):
        """格式转换"""
        try:
            img = self._open_image(img_path)
            if img is None:
                return None
            
            # 处理透明通道：PNG转JPG时填充白色背景
            if img.mode in ('RGBA', 'P') and target_format.lower() in ('jpg', 'jpeg'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[3])
                else:
                    background.paste(img)
                img = background
            elif img.mode != 'RGB' and target_format.lower() in ('jpg', 'jpeg'):
                img = img.convert('RGB')
            
            width, height = img.size
            original_ext = os.path.splitext(img_path)[1].lower().lstrip('.')
            return {
                'image': img,
                'width': width,
                'height': height,
                'original_ext': original_ext,
                'target_format': target_format
            }
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 格式转换失败：{str(e)}")
            return None

    def remove_shadow(self, img_path):
        """阴影去除与亮度均匀化"""
        try:
            # 使用OpenCV处理阴影
            img = cv2.imread(img_path)
            if img is None:
                # 尝试用PIL打开再转换
                pil_img = self._open_image(img_path)
                if pil_img is None:
                    return None
                img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            
            # 转换为LAB色彩空间
            lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            
            # 对L通道进行CLAHE（对比度受限的自适应直方图均衡化）
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l_enhanced = clahe.apply(l)
            
            # 合并通道
            lab_enhanced = cv2.merge([l_enhanced, a, b])
            
            # 转换回BGR
            result = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
            
            # 转换为PIL Image
            result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
            result_img = Image.fromarray(result_rgb)
            
            width, height = result_img.size
            return {
                'image': result_img,
                'width': width,
                'height': height
            }
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 阴影去除失败：{str(e)}")
            return None

    def process(self, process_type, resize_w=800, resize_h=600, scale=None, 
                brightness=1.0, contrast=1.0, target_format='jpg'):
        """批量处理图片"""
        # 更新处理类型（用于自动生成输出目录）
        if not self.process_type:
            self.process_type = process_type
            if not self.output_dir or self.output_dir == f"_{process_type}":
                self.output_dir = f"{self.input_dir}_{process_type}"
                os.makedirs(self.output_dir, exist_ok=True)
        
        # 遍历输入目录
        for filename in os.listdir(self.input_dir):
            self.stats["total"] += 1
            img_path = os.path.join(self.input_dir, filename)
            
            # 跳过非文件项
            if not os.path.isfile(img_path):
                self.stats["failed"].append(f"{img_path} - 不是文件，跳过")
                continue
            
            # 仅处理支持的图片文件
            if not self._is_valid_image(filename):
                self.stats["failed"].append(f"{img_path} - 不支持的文件格式，跳过")
                continue

            # 执行处理
            result = None
            new_filename = None
            
            if process_type == "resize":
                result = self.resize_image(img_path, resize_w, resize_h, scale)
                if result:
                    suffix = f"{result['width']}x{result['height']}"
                    new_filename = self._get_processed_filename(filename, "resize", suffix)
                    processed_img = result['image']
                    
            elif process_type == "grayscale":
                result = self.grayscale_image(img_path)
                if result:
                    suffix = f"{result['width']}x{result['height']}"
                    new_filename = self._get_processed_filename(filename, "grayscale", suffix)
                    processed_img = result['image']
                    
            elif process_type == "enhance":
                result = self.enhance_image(img_path, brightness, contrast)
                if result:
                    suffix = f"{brightness}_{contrast}"
                    new_filename = self._get_processed_filename(filename, "enhance", suffix)
                    processed_img = result['image']
                    
            elif process_type == "convert":
                result = self.convert_image(img_path, target_format)
                if result:
                    suffix = f"{result['original_ext']}.{target_format}"
                    # 修改文件扩展名
                    name, _ = os.path.splitext(filename)
                    new_filename = f"{name}_convert_{suffix}"
                    processed_img = result['image']
                    
            elif process_type == "remove-shadow":
                result = self.remove_shadow(img_path)
                if result:
                    new_filename = self._get_processed_filename(filename, "removeshadow")
                    processed_img = result['image']
                    
            else:
                self.stats["failed"].append(f"{img_path} - 不支持的处理类型：{process_type}")
                continue

            # 保存处理后的图片
            if result and new_filename:
                save_path = os.path.join(self.output_dir, new_filename)
                # 格式转换时可能需要改变扩展名
                if process_type == "convert":
                    save_path = os.path.splitext(save_path)[0] + f".{target_format}"
                
                try:
                    processed_img.save(save_path)
                    self.stats["success"] += 1
                except Exception as e:
                    self.stats["failed"].append(f"{img_path} - 保存失败：{str(e)}")

        # 输出统计报告
        self._print_report()
    
    def _print_report(self):
        """输出统计报告"""
        print("===== 处理报告 =====")
        print(f"总文件数：{self.stats['total']}")
        print(f"成功数：{self.stats['success']}")
        print(f"失败数：{len(self.stats['failed'])}")
        if self.stats["failed"]:
            print("失败详情：")
            for err in self.stats["failed"]:
                print(f"  - {err}")


if __name__ == "__main__":
    # 命令行参数解析
    import argparse
    
    parser = argparse.ArgumentParser(description="增强版图片批量处理工具")
    parser.add_argument("--input", "-i", required=True, help="输入目录路径")
    parser.add_argument("--output", "-o", default='', help="输出目录路径（未指定则自动生成：input_类型）")
    parser.add_argument("--type", "-t", required=True, 
                       choices=["resize", "grayscale", "enhance", "convert", "remove-shadow"], 
                       help="处理类型：resize（缩放）/grayscale（灰度化）/enhance（亮度/对比度增强）/convert（格式转换）/remove-shadow（阴影去除）")
    parser.add_argument("--width", "-w", type=int, default=800, help="缩放目标宽度（仅resize生效）")
    parser.add_argument("--height", "-h", type=int, default=600, help="缩放目标高度（仅resize生效）")
    parser.add_argument("--scale", "-s", type=float, default=None, help="缩放比例（仅resize生效，优先级高于width/height，如0.5表示缩放到50%）")
    parser.add_argument("--brightness", "-b", type=float, default=1.0, help="亮度值（仅enhance生效，默认1.0，范围0.1-5.0）")
    parser.add_argument("--contrast", "-c", type=float, default=1.0, help="对比度值（仅enhance生效，默认1.0，范围0.1-5.0）")
    parser.add_argument("--target-format", "-f", type=str, default='jpg', choices=['jpg', 'png'], 
                       help="目标格式（仅convert生效，可选jpg/png，默认jpg）")
    
    args = parser.parse_args()
    
    # 验证enhance参数范围
    if args.type == "enhance":
        if args.brightness < 0.1 or args.brightness > 5.0:
            print("错误：亮度值必须在0.1-5.0范围内")
            exit(1)
        if args.contrast < 0.1 or args.contrast > 5.0:
            print("错误：对比度值必须在0.1-5.0范围内")
            exit(1)
    
    # 初始化并执行处理
    processor = ImageBatchProcessor(args.input, args.output, args.type)
    processor.process(
        process_type=args.type,
        resize_w=args.width,
        resize_h=args.height,
        scale=args.scale,
        brightness=args.brightness,
        contrast=args.contrast,
        target_format=args.target_format
    )
