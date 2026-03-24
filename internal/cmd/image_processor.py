import click
from internal.business.image_processor import ImageBatchProcessor

@click.command(name='image_processor')
@click.option('--input', '-i', type=str, required=True, help='输入目录路径')
@click.option('--output', '-o', type=str, default='', help='输出目录路径（未指定则自动生成：input_类型）')
@click.option('--type', '-t', 'process_type', type=str, required=True, 
              help='处理类型：resize（缩放）/grayscale（灰度化）/enhance（亮度/对比度增强）/convert（格式转换）/remove-shadow（阴影去除）')
@click.option('--width', '-w', type=int, default=800, help='缩放目标宽度（仅resize生效）')
@click.option('--height', '-h', type=int, default=600, help='缩放目标高度（仅resize生效）')
@click.option('--scale', '-s', type=float, default=None, help='缩放比例（仅resize生效，优先级高于width/height，如0.5表示缩放到50%）')
@click.option('--brightness', '-b', type=float, default=1.0, help='亮度值（仅enhance生效，默认1.0，范围0.1-5.0）')
@click.option('--contrast', '-c', type=float, default=1.0, help='对比度值（仅enhance生效，默认1.0，范围0.1-5.0）')
@click.option('--target-format', '-f', type=str, default='jpg', 
              type=click.Choice(['jpg', 'png']), 
              help='目标格式（仅convert生效，可选jpg/png，默认jpg）')
def image_processor_handler(input, output, process_type, width, height, scale, brightness, contrast, target_format):
    """图片批量处理工具"""
    # 验证enhance参数范围
    if process_type == "enhance":
        if brightness < 0.1 or brightness > 5.0:
            click.echo("错误：亮度值必须在0.1-5.0范围内")
            return
        if contrast < 0.1 or contrast > 5.0:
            click.echo("错误：对比度值必须在0.1-5.0范围内")
            return
    
    processor = ImageBatchProcessor(input_dir=input, output_dir=output, process_type=process_type)
    processor.process(
        process_type=process_type,
        resize_w=width,
        resize_h=height,
        scale=scale,
        brightness=brightness,
        contrast=contrast,
        target_format=target_format
    )
    return processor.stats

if __name__ == '__main__':
    image_processor_handler()
