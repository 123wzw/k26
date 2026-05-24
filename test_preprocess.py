from PIL import Image, ImageDraw, ImageFont
import numpy as np
import os


def create_test_image(text_lines, is_vertical=False, output_path="test_image.png"):
    width, height = 800, 600
    background_color = (240, 235, 220)
    
    if is_vertical:
        width, height = height, width
        image = Image.new("RGB", (width, height), background_color)
        draw = ImageDraw.Draw(image)
        
        x_pos = width - 80
        for line in text_lines:
            y_pos = 50
            for char in line:
                draw.text((x_pos, y_pos), char, fill=(50, 30, 10))
                y_pos += 40
            x_pos -= 60
    else:
        image = Image.new("RGB", (width, height), background_color)
        draw = ImageDraw.Draw(image)
        
        y_pos = 50
        for line in text_lines:
            draw.text((50, y_pos), line, fill=(50, 30, 10))
            y_pos += 60
    
    image.save(output_path)
    print(f"Test image saved to {output_path}")
    return output_path


def test_preprocessing():
    print("=" * 60)
    print("图像预处理模块测试")
    print("=" * 60)
    
    horizontal_text = [
        "丞相诸葛亮上表后主",
        "出师一表真名世",
        "千载谁堪伯仲间"
    ]
    
    vertical_text = [
        "丞相诸葛亮",
        "上表后主刘禅",
        "于成都宫中"
    ]
    
    print("\n1. 创建横排测试图像...")
    h_image_path = create_test_image(horizontal_text, is_vertical=False, output_path="test_horizontal.png")
    
    print("\n2. 创建竖排测试图像...")
    v_image_path = create_test_image(vertical_text, is_vertical=True, output_path="test_vertical.png")
    
    print("\n3. 测试预处理模块...")
    try:
        from app.ocr.preprocess import preprocessor
        
        print("\n--- 测试横排图像 ---")
        h_image = Image.open(h_image_path)
        processed_h, lines_h, orientation_h = preprocessor.preprocess(h_image)
        print(f"检测方向: {orientation_h}")
        print(f"检测行数: {len(lines_h)}")
        for i, line in enumerate(lines_h):
            print(f"  行 {i+1}: 位置 {line.bbox}")
        
        print("\n--- 测试竖排图像 ---")
        v_image = Image.open(v_image_path)
        processed_v, lines_v, orientation_v = preprocessor.preprocess(v_image)
        print(f"检测方向: {orientation_v}")
        print(f"检测行数: {len(lines_v)}")
        for i, line in enumerate(lines_v):
            print(f"  行 {i+1}: 位置 {line.bbox}")
        
        processed_h.save("processed_horizontal.png")
        processed_v.save("processed_vertical.png")
        print("\n处理后的图像已保存")
        
        print("\n" + "=" * 60)
        print("预处理模块测试完成!")
        print("=" * 60)
        
    except ImportError as e:
        print(f"导入错误: {e}")
        print("请先安装依赖: pip install opencv-python numpy pillow")
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_preprocessing()
