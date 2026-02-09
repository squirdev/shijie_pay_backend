from PIL import Image, ImageDraw, ImageFont

# Mở ảnh nền (template)

img = Image.open("base.jpg")
draw = ImageDraw.Draw(img)

# Thông tin từ OCR
text = "09308581028"
position = (361, 185)
box_size = (253, 33)


# Load font
font_path = "arial.ttf"
font_size = 10
font = ImageFont.truetype(font_path, font_size)

# Tăng font size đến khi text vừa chiều rộng
while True:
    bbox = font.getbbox(text)
    text_width = bbox[2] - bbox[0]
    if text_width >= box_size[0] or font_size >= 100:
        break
    font_size += 1
    font = ImageFont.truetype(font_path, font_size)

# Giảm lại để không tràn
font_size -= 1
font = ImageFont.truetype(font_path, font_size)

# Căn giữa trong box nếu muốn
bbox = font.getbbox(text)
text_width = bbox[2] - bbox[0]
text_height = bbox[3] - bbox[1]
x = position[0] + (box_size[0] - text_width) // 2
y = position[1] + (box_size[1] - text_height) // 2

# Vẽ chữ
draw.text((x, y), text, font=font, fill="black")

# Lưu ảnh
img.save("output.png")
print("✔ Viết text thành công.")
