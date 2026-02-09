import re
from PIL import Image, ImageDraw, ImageFont
import pytesseract
import time
# Đường dẫn Tesseract nếu cần thiết:
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

def convert_time_format(original_time_str):
    """
    convert time format from example "2023-10-01 12:34:56" to "Oct 01 2023, 12:34 PM".
    """
    dt = datetime.strptime(original_time_str, "%Y-%m-%d %H:%M:%S")
    return dt.strftime("%b %d %Y, %I:%M %p")
def draw_phone_number_boxed(
    img: Image.Image,
    phone_raw: str,
    box_position: tuple,
    box_size: tuple,
    font_path: str = "arialbd.ttf",
    fill: str = "black",
    max_font_size: int = 100,
    fake_bold: bool = False,
    bold_thickness: int = 1
):
    """
    Vẽ số điện thoại định dạng "XXXX XXX XXXX" vào box, tự căn giữa và co giãn font.

    Args:
        img: Ảnh PIL đã mở.
        phone_raw: Chuỗi số chưa định dạng (VD: "09536719568").
        box_position: (x, y) vị trí bắt đầu.
        box_size: (w, h) kích thước box.
        font_path: Font ttf.
        fill: Màu chữ.
        max_font_size: Cỡ tối đa.
        fake_bold: Nếu True, vẽ nhiều lớp để tạo hiệu ứng đậm.
        bold_thickness: Độ dày giả lập.
    """
    draw = ImageDraw.Draw(img)
    
    # Định dạng lại thành "XXXX XXX XXXX"
    phone_text = f"{phone_raw[:4]} {phone_raw[4:7]} {phone_raw[7:]}"
    
    # Chọn font phù hợp
    font_size = 10
    font = ImageFont.truetype(font_path, font_size)
    
    while True:
        bbox = font.getbbox(phone_text)
        text_width = bbox[2] - bbox[0]
        if text_width >= box_size[0] or font_size >= max_font_size:
            break
        font_size += 1
        font = ImageFont.truetype(font_path, font_size)

    # Giảm lại một bước
    font_size -= 1
    font = ImageFont.truetype(font_path, font_size)
    
    # Tính căn giữa
    bbox = font.getbbox(phone_text)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = box_position[0] + (box_size[0] - text_width) // 2
    y = box_position[1] + (box_size[1] - text_height) // 2

    # Vẽ
    if fake_bold:
        for dx in range(-bold_thickness, bold_thickness + 1):
            for dy in range(-bold_thickness, bold_thickness + 1):
                draw.text((x + dx, y + dy), phone_text, font=font, fill=fill)
    else:
        draw.text((x, y), phone_text, font=font, fill=fill)
def split_text_by_width(full_text, widths):
    total_width = sum(widths)
    total_length = len(full_text)

    result = []
    start = 0
    for w in widths:
        chars = round((w / total_width) * total_length)
        part = full_text[start:start+chars]
        result.append(part)
        start += chars
    return result

def draw_split_text(img, full_text, boxes, font_path="arialbd.ttf", fill="black"):
    widths = [w for (_, _, w, _) in boxes]
    split_texts = split_text_by_width(full_text, widths)
    
    draw = ImageDraw.Draw(img)

    for text, (x, y, w, h) in zip(split_texts, boxes):
        # Fit font
        font_size = 10
        font = ImageFont.truetype(font_path, font_size)
        while True:
            bbox = font.getbbox(text)
            text_width = bbox[2] - bbox[0]
            if text_width >= w or font_size >= 100:
                break
            font_size += 1
            font = ImageFont.truetype(font_path, font_size)
        font_size -= 1
        font = ImageFont.truetype(font_path, font_size)

        # Center align
        bbox = font.getbbox(text)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        xx = x + (w - text_width) // 2
        yy = y + (h - text_height) // 2

        draw.text((xx, yy), text, font=font, fill=fill)
def draw_text_boxed(
    img: Image.Image,
    text: str,
    box_position: tuple,
    box_size: tuple,
    font_path: str = "arial.ttf",
    fill: str = "black",
    max_font_size: int = 100,
    name=False
):
    draw = ImageDraw.Draw(img)

    box_x, box_y = box_position
    box_w, box_h = box_size

    # Tăng font đến khi vượt box width
    font_size = 10
    font = ImageFont.truetype(font_path, font_size)

    while True:
        text_w = font.getlength(text)
        if text_w >= box_w or font_size >= max_font_size:
            break
        font_size += 1
        font = ImageFont.truetype(font_path, font_size)

    # Giảm lại 1 size
    font_size -= 1
    font = ImageFont.truetype(font_path, font_size)

    # Lấy metrics baseline-consistent
    ascent, descent = font.getmetrics()
    text_h = ascent + descent

    # ---- ALIGN CENTER LINE ----
    # Căn giữa theo chiều ngang
    x = box_x + (box_w - text_w) / 2

    # Căn giữa theo chiều dọc chuẩn (không lệch baseline)
    center_line = box_y + box_h / 2
    y = center_line - text_h / 2   # đặt text sao cho trung tâm nằm đúng center-line

    # Nếu bạn vẫn dùng name để shift thì giữ nguyên
    if name:
        x += (275 - text_w) / 2
        y += (33 - text_h) / 2

    draw.text((x, y), text, font=font, fill=fill)
def extract_info(image_path):
    img = Image.open(image_path)
    st = time.time()
    text = pytesseract.image_to_string(img)
    # print(f"Thời gian OCR: {time.time() - st:.2f} giây")
    # print("Nội dung OCR:")
    # print(text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = ""
    phone = ""
    amount = ""
    time_id = ""

    name = lines[1] if len(lines) > 1 else ""
    phone = lines[2] if len(lines) > 1 else ""
    amount = lines[3].replace('PHP ','') if len(lines) > 1 else 0
    # for line in lines:
    #     print(line)
    #     # # Lấy số điện thoại: bắt đầu bằng 0 và có đúng 10 chữ số
    #     # match = re.search(r"\b0\d{9,10}\b", line.replace(" ", ""))
    #     # if match:
    #     #         phone = match.group(0)

    #     # Lấy số tiền: có PHP, không có Total/Fee
    #     if "PHP" in line and "Fee" not in line and "Total" not in line:
    #         match = re.search(r"PHP\s*([0-9,\.]+)", line)
    #         if match:
    #             amount = match.group(1)
    #             # print(amount)

    # Lấy dòng cuối cùng (nội dung không rỗng) làm thời gian
    if lines:
        time_id = convert_time_format(lines[-1])

    return name,phone, amount, time_id

def generate_target_image(input_path, output_path):
    name,phone, amount,timeid = extract_info(input_path)
    img = Image.open("resources/base.jpg")  # Đường dẫn đến ảnh nền (template)
    draw = ImageDraw.Draw(img)
    
    font = ImageFont.truetype("resources/arialbd.ttf", 36)  # Font in đậm, bạn chỉnh đường dẫn & size phù hợp

    draw_text_boxed(
        img=img,
        text=name,
        box_position=(358, 175),
        box_size=(26*len(name), max(30,3*len(name))), 
        font_path="resources/Heebo-ExtraBold.ttf",
        fill="#193aa4",
        name=True
    )

    draw_phone_number_boxed(
    img=img,
    phone_raw=phone,
    box_position=(408, 250),
    box_size=(165, 27),           
    font_path="resources/Heebo-Bold.ttf",      
    fill="#5a5a5a",
    fake_bold=False,               
    bold_thickness=1
)
    draw_text_boxed(
        img=img,
        text="PHP",
        box_position=(745, 410),
        box_size=(47,18),
        font_path="resources/Heebo-Bold.ttf",
        fill="#2b2b2d"
    )
    print(amount)
    draw_text_boxed(
        img=img,
        text=amount,
        box_position=(798, 410),
        box_size=(73, 21),
        font_path="resources/Heebo-Bold.ttf",
        fill="#2b2b2d"
    )
    draw_text_boxed(
        img=img,
        text="PHP",
        box_position=(679, 540),
        box_size=(70,26),
        font_path="resources/Heebo-Bold.ttf",
        fill="#2a292e"
    )
    draw_text_boxed(
        img=img,
        text=amount,
        box_position=(759, 540),
        box_size=(112, 28),
        font_path="resources/Heebo-Bold.ttf",
        fill="#2a292e"
    )
    draw_text_boxed(
        img=img,
        text=timeid,
        box_position=(336, 740),
        box_size=(303, 28),
        font_path="resources/Heebo-Bold.ttf",
        fill="#030303"
    )
    img.save(output_path)
    print(f"Successfully: {output_path}")

def generate_image(name,phone, amount,timeid, output_path):
    img = Image.open("resources/base.jpg")  # Đường dẫn đến ảnh nền (template)
    draw = ImageDraw.Draw(img)
    
    font = ImageFont.truetype("resources/arialbd.ttf", 36)  # Font in đậm, bạn chỉnh đường dẫn & size phù hợp

    draw_text_boxed(
        img=img,
        text=name,
        box_position=(358, 175),
        box_size=(26*len(name), max(30,3*len(name))), 
        font_path="resources/Heebo-ExtraBold.ttf",
        fill="#193aa4",
        name=True
    )

    draw_phone_number_boxed(
    img=img,
    phone_raw=phone,
    box_position=(408, 250),
    box_size=(165, 27),           
    font_path="resources/Heebo-Bold.ttf",      
    fill="#5a5a5a",
    fake_bold=False,               
    bold_thickness=1
)
    # draw_text_boxed(
    #     img=img,
    #     text=PHP,
    #     box_position=(745, 410),
    #     box_size=(47,18),
    #     font_path="resources/Heebo-Bold.ttf",
    #     fill="#2b2b2d"
    # )
    draw_text_boxed(
        img=img,
        text="PHP "+amount,
        box_position=(730, 410),
        box_size=(150, 30),
        font_path="resources/Heebo-Bold.ttf",
        fill="#2b2b2d"
    )
    # draw_text_boxed(
    #     img=img,
    #     text="PHP",
    #     box_position=(679, 540),
    #     box_size=(70,26),
    #     font_path="resources/Heebo-Bold.ttf",
    #     fill="#2a292e"
    # )
    draw_text_boxed(
        img=img,
        text="PHP "+amount,
        box_position=(680, 540),
        box_size=(200, 50),
        font_path="resources/Heebo-Bold.ttf",
        fill="#2a292e"
    )
    draw_text_boxed(
        img=img,
        text=timeid,
        box_position=(336, 740),
        box_size=(303, 28),
        font_path="resources/Heebo-Bold.ttf",
        fill="#030303"
    )
    img.save(output_path)
    print(f"Successfully: {output_path}")


# input_img = "input/2.jpg"  
# output_img = 'output/output.jpg'

# generate_target_image(input_img, output_img)




name = 'John Doe111'
phone = '095367195681111'
amount = '1500.00'
timeid = 'Oct 01 2023, 12:34 PM'
output_img = 'output/output11111.jpg'

generate_image(name,phone, amount,timeid, output_img)
