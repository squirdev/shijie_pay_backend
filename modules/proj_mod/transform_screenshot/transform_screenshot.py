import time, io, pytesseract, os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


# Ubuntu 不要设置路径（除非你安装到了非标准路径）
# pytesseract.pytesseract.tesseract_cmd = r'/usr/bin/tesseract'


def convert_time_format(original_time_str):
    """
    Convert time format from "2023-10-01 12:34:56" to "Oct 01 2023, 12:34 PM".
    """
    dt = datetime.strptime(original_time_str, "%Y-%m-%d %H:%M:%S")
    return dt.strftime("%b %d %Y, %I:%M %p")


def draw_phone_number_boxed(
        img: Image.Image,
        phone_raw: str,
        box_position: tuple,
        box_size: tuple,
        font_path: str = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        fill: str = "black",
        max_font_size: int = 100,
        fake_bold: bool = False,
        bold_thickness: int = 1
):
    draw = ImageDraw.Draw(img)
    phone_text = f"{phone_raw[:4]} {phone_raw[4:7]} {phone_raw[7:]}"

    font_size = 10
    font = ImageFont.truetype(font_path, font_size)

    while True:
        bbox = font.getbbox(phone_text)
        text_width = bbox[2] - bbox[0]
        if text_width >= box_size[0] or font_size >= max_font_size:
            break
        font_size += 1
        font = ImageFont.truetype(font_path, font_size)

    font_size -= 1
    font = ImageFont.truetype(font_path, font_size)

    bbox = font.getbbox(phone_text)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    x = box_position[0] + (box_size[0] - text_width) // 2
    y = box_position[1] + (box_size[1] - text_height) // 2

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
        part = full_text[start:start + chars]
        result.append(part)
        start += chars
    return result


def draw_split_text(img, full_text, boxes,
                    font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                    fill="black"):
    widths = [w for (_, _, w, _) in boxes]
    split_texts = split_text_by_width(full_text, widths)

    draw = ImageDraw.Draw(img)

    for text, (x, y, w, h) in zip(split_texts, boxes):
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
        font_path: str = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        fill: str = "black",
        max_font_size: int = 100,
        name=False
):
    draw = ImageDraw.Draw(img)

    box_x, box_y = box_position
    box_w, box_h = box_size

    font_size = 10
    font = ImageFont.truetype(font_path, font_size)

    while True:
        text_w = font.getlength(text)
        if text_w >= box_w or font_size >= max_font_size:
            break
        font_size += 1
        font = ImageFont.truetype(font_path, font_size)

    font_size -= 1
    font = ImageFont.truetype(font_path, font_size)

    ascent, descent = font.getmetrics()
    text_h = ascent + descent

    x = box_x + (box_w - text_w) / 2
    y = box_y + box_h / 2 - text_h / 2

    if name:
        x += (275 - text_w) / 2
        y += (33 - text_h) / 2

    draw.text((x, y), text, font=font, fill=fill)


def extract_info(image_path):
    img = Image.open(image_path)
    st = time.time()
    text = pytesseract.image_to_string(img)

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    name = ""
    phone = ""
    amount = ""
    time_id = ""

    name = lines[1] if len(lines) > 1 else ""
    phone = lines[2] if len(lines) > 1 else ""
    amount = lines[3].replace('PHP ', '') if len(lines) > 1 else 0

    if lines:
        time_id = convert_time_format(lines[-1])

    return name, phone, amount, time_id


def generate_image(name, phone, amount, timeid, output_path):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    img = Image.open(f"{current_dir}/resources/base.jpg")

    draw_text_boxed(
        img=img,
        text=name,
        box_position=(358, 175),
        box_size=(26 * len(name), max(30, 3 * len(name))),
        font_path=f"{current_dir}/resources/Heebo-ExtraBold.ttf",
        fill="#193aa4",
        name=True
    )

    draw_phone_number_boxed(
        img=img,
        phone_raw=phone,
        box_position=(408, 250),
        box_size=(165, 27),
        font_path=f"{current_dir}/resources/Heebo-Bold.ttf",
        fill="#5a5a5a",
        fake_bold=False,
        bold_thickness=1
    )

    draw_text_boxed(
        img=img,
        text="PHP " + amount,
        box_position=(730, 410),
        box_size=(150, 30),
        font_path=f"{current_dir}/resources/Heebo-Bold.ttf",
        fill="#2b2b2d"
    )

    draw_text_boxed(
        img=img,
        text="PHP " + amount,
        box_position=(680, 540),
        box_size=(200, 50),
        font_path=f"{current_dir}/resources/Heebo-Bold.ttf",
        fill="#2a292e"
    )

    draw_text_boxed(
        img=img,
        text=timeid,
        box_position=(336, 740),
        box_size=(303, 28),
        font_path=f"{current_dir}/resources/Heebo-Bold.ttf",
        fill="#030303"
    )

    # img.save(output_path)
    # print(f"Successfully: {output_path}")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")   # 或 JPEG 等
    return buffer.getvalue()         # 返回二进制


# name = 'John Doe111'
# phone = '095367195681111'
# amount = '1500.00'
# timeid = 'Oct 01 2023, 12:34 PM'
# output_img = 'output11111.jpg'
# generate_image(name,phone, amount,timeid, output_img)
# import datetime
# datetime.datetime.now()

