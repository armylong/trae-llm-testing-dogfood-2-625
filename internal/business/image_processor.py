# image_processor.py
import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance
import argparse

SUPPORTED_FORMATS = (".jpg", ".jpeg", ".png", ".bmp", ".gif")

class ImageBatchProcessor:
    """图片批量处理器：支持缩放、灰度化、亮度对比度增强、格式转换、阴影去除"""
    def __init__(self, input_dir, output_dir=None, process_type=None):
        self.input_dir = input_dir
        self.output_dir = self._resolve_output_dir(output_dir, process_type)
        os.makedirs(self.output_dir, exist_ok=True)
        self.stats = {
            "total": 0,
            "success": 0,
            "failed": []
        }

    def _resolve_output_dir(self, output_dir, process_type):
        """解析输出目录：未指定时自动生成"""
        if output_dir:
            return output_dir
        if process_type:
            return f"{self.input_dir}_{process_type}"
        return f"{self.input_dir}_output"

    def _get_processed_filename(self, original_name, process_type, width=None, height=None, brightness=None, contrast=None, target_format=None):
        """生成处理后的文件名"""
        name, ext = os.path.splitext(original_name)
        if process_type == "resize":
            return f"{name}_resize_{width}_{height}{ext}"
        elif process_type == "grayscale":
            return f"{name}_grayscale_{width}_{height}{ext}"
        elif process_type == "enhance":
            return f"{name}_enhance_{brightness}_{contrast}{ext}"
        elif process_type == "convert":
            original_ext = ext.lstrip('.').lower()
            new_ext = target_format.lower()
            return f"{name}_convert_{original_ext}.{new_ext}"
        elif process_type == "remove-shadow":
            return f"{name}_removeshadow{ext}"
        else:
            return f"{name}_{process_type}{ext}"

    def _load_image(self, img_path):
        """加载图片，处理GIF仅取第一帧，禁用EXIF自动旋转"""
        try:
            with Image.open(img_path) as img:
                exif = img.getexif()
                if exif:
                    exif.pop(274, None)
                    img.info['exif'] = exif.tobytes()
                if img.format == "GIF":
                    img.seek(0)
                    img = img.convert("RGB")
                return img.copy()
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 加载失败：{str(e)}")
            return None

    def _get_image_dimensions(self, img):
        """获取图片尺寸"""
        return img.size

    def resize_image(self, img_path, target_width=None, target_height=None, scale=None):
        """缩放图片到指定尺寸或比例"""
        try:
            img = self._load_image(img_path)
            if img is None:
                return None, None, None
            
            original_width, original_height = img.size
            
            if scale is not None:
                target_width = int(original_width * scale)
                target_height = int(original_height * scale)
            elif target_width is None and target_height is None:
                target_width = 800
                target_height = 600
            
            if target_width and target_height:
                pass
            elif target_width:
                ratio = target_width / original_width
                target_height = int(original_height * ratio)
            elif target_height:
                ratio = target_height / original_height
                target_width = int(original_width * ratio)
            
            resized_img = img.resize((target_width, target_height), Image.LANCZOS)
            return resized_img, target_width, target_height
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 缩放失败：{str(e)}")
            return None, None, None

    def grayscale_image(self, img_path):
        """灰度化处理"""
        try:
            img = self._load_image(img_path)
            if img is None:
                return None, None, None
            
            width, height = img.size
            gray_img = img.convert("L")
            return gray_img, width, height
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 灰度化失败：{str(e)}")
            return None, None, None

    def enhance_image(self, img_path, brightness=1.0, contrast=1.0):
        """亮度/对比度增强"""
        try:
            img = self._load_image(img_path)
            if img is None:
                return None
            
            if brightness < 0.1 or brightness > 5.0:
                raise ValueError(f"亮度值 {brightness} 超出范围 [0.1, 5.0]")
            if contrast < 0.1 or contrast > 5.0:
                raise ValueError(f"对比度值 {contrast} 超出范围 [0.1, 5.0]")
            
            if brightness != 1.0:
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(brightness)
            
            if contrast != 1.0:
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(contrast)
            
            return img
        except ValueError as e:
            self.stats["failed"].append(f"{img_path} - 参数错误：{str(e)}")
            return None
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 增强失败：{str(e)}")
            return None

    def convert_image(self, img_path, target_format):
        """格式转换"""
        try:
            img = self._load_image(img_path)
            if img is None:
                return None
            
            target_format = target_format.lower()
            if target_format not in ("jpg", "png"):
                raise ValueError(f"不支持的目标格式：{target_format}")
            
            original_ext = os.path.splitext(img_path)[1].lower()
            
            if target_format == "jpg":
                if img.mode in ("RGBA", "P"):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "P":
                        img = img.convert("RGBA")
                    background.paste(img, mask=img.split()[-1])
                    img = background
                elif img.mode != "RGB":
                    img = img.convert("RGB")
            
            return img
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 格式转换失败：{str(e)}")
            return None

    def remove_shadow(self, img_path):
        """阴影去除与亮度均匀化（自然效果）"""
        try:
            img = self._load_image(img_path)
            if img is None:
                return None
            
            if img.mode != "RGB":
                img = img.convert("RGB")
            
            img_array = np.array(img, dtype=np.float32) / 255.0
            
            gray = cv2.cvtColor((img_array * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
            gray = gray.astype(np.float32) / 255.0
            
            kernel_size = max(21, min(img_array.shape[:2]) // 15)
            if kernel_size % 2 == 0:
                kernel_size += 1
            
            shadow_map = cv2.GaussianBlur(gray, (kernel_size, kernel_size), 0)
            shadow_map = np.maximum(shadow_map, 0.1)
            
            normalized = np.zeros_like(img_array)
            for i in range(3):
                normalized[:, :, i] = img_array[:, :, i] / shadow_map
            
            normalized = np.clip(normalized, 0, 1.2)
            
            result_array = (normalized * 255).astype(np.uint8)
            
            result_img = Image.fromarray(result_array)
            
            return result_img
        except Exception as e:
            self.stats["failed"].append(f"{img_path} - 阴影去除失败：{str(e)}")
            return None

    def _save_image(self, img, save_path, target_format=None):
        """保存图片"""
        try:
            if target_format and target_format.lower() == "jpg":
                if img.mode in ("RGBA", "P"):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "P":
                        img = img.convert("RGBA")
                    background.paste(img, mask=img.split()[-1])
                    img = background
                elif img.mode != "RGB":
                    img = img.convert("RGB")
                img.save(save_path, "JPEG", quality=95)
            else:
                img.save(save_path)
            return True
        except Exception as e:
            self.stats["failed"].append(f"{save_path} - 保存失败：{str(e)}")
            return False

    def process(self, process_type, resize_w=None, resize_h=None, scale=None, brightness=1.0, contrast=1.0, target_format=None):
        """批量处理图片"""
        for filename in os.listdir(self.input_dir):
            self.stats["total"] += 1
            img_path = os.path.join(self.input_dir, filename)
            
            if not filename.lower().endswith(SUPPORTED_FORMATS):
                self.stats["failed"].append(f"{img_path} - 非图片文件，跳过")
                continue
            
            processed_img = None
            width = None
            height = None
            
            if process_type == "resize":
                processed_img, width, height = self.resize_image(img_path, resize_w, resize_h, scale)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, width, height)
            elif process_type == "grayscale":
                processed_img, width, height = self.grayscale_image(img_path)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, width, height)
            elif process_type == "enhance":
                processed_img = self.enhance_image(img_path, brightness, contrast)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, brightness=brightness, contrast=contrast)
            elif process_type == "convert":
                processed_img = self.convert_image(img_path, target_format)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type, target_format=target_format)
            elif process_type == "remove-shadow":
                processed_img = self.remove_shadow(img_path)
                if processed_img:
                    new_filename = self._get_processed_filename(filename, process_type)
            else:
                self.stats["failed"].append(f"{img_path} - 不支持的处理类型：{process_type}")
                continue
            
            if processed_img:
                save_path = os.path.join(self.output_dir, new_filename)
                if self._save_image(processed_img, save_path, target_format):
                    self.stats["success"] += 1
        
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
    parser = argparse.ArgumentParser(description="图片批量处理工具")
    parser.add_argument("--input", "-i", required=True, help="输入目录路径")
    parser.add_argument("--output", "-o", default=None, help="输出目录路径（未指定时自动生成）")
    parser.add_argument("--type", "-t", required=True, 
                        choices=["resize", "grayscale", "enhance", "convert", "remove-shadow"], 
                        help="处理类型：resize（缩放）/grayscale（灰度化）/enhance（增强）/convert（转换）/remove-shadow（阴影去除）")
    parser.add_argument("--width", "-w", type=int, default=None, help="缩放目标宽度（仅resize生效）")
    parser.add_argument("--height", "-h", type=int, default=None, help="缩放目标高度（仅resize生效）")
    parser.add_argument("--scale", "-s", type=float, default=None, help="缩放比例（仅resize生效，优先级高于width/height）")
    parser.add_argument("--brightness", "-b", type=float, default=1.0, help="亮度值（仅enhance生效，范围0.1-5.0，默认1.0）")
    parser.add_argument("--contrast", "-c", type=float, default=1.0, help="对比度值（仅enhance生效，范围0.1-5.0，默认1.0）")
    parser.add_argument("--target-format", "-f", type=str, default=None, choices=["jpg", "png"], help="目标格式（仅convert生效）")
    
    args = parser.parse_args()
    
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
