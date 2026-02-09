import pytesseract
from PIL import Image
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

img = Image.open("output_ex.jpg")
data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

for i in range(len(data['text'])):
    if int(data['conf'][i]) > 60:
        print(f"Text: {data['text'][i]}")
        print(f"Position: ({data['left'][i]}, {data['top'][i]})")
        print(f"Size: {data['width'][i]}x{data['height'][i]})")
