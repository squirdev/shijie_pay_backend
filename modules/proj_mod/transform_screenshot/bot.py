import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters
from utils import generate_target_image
from uuid import uuid4

TOKEN = "7586740808:AAEUeWA5CQXZyw4LBbq9zktqNbYqhyjGCIE"

# Setup logging
logging.basicConfig(level=logging.INFO)

# Tạo folder nếu chưa có
os.makedirs("input", exist_ok=True)
os.makedirs("output", exist_ok=True)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        return

    file_id = update.message.photo[-1].file_id
    file = await context.bot.get_file(file_id)
    
    # Tạo tên tệp
    img_id = str(uuid4())
    input_path = f"input/{img_id}.jpg"
    output_path = f"output/{img_id}.jpg"

    # Tải ảnh về
    await file.download_to_drive(input_path)

    try:
        generate_target_image(input_path, output_path)
        # Gửi ảnh kết quả
        await update.message.reply_photo(photo=open(output_path, 'rb'))
    except Exception as e:
        logging.error(e)
        await update.message.reply_text("Đã xảy ra lỗi khi xử lý ảnh.")

if __name__ == '__main__':
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.run_polling()
