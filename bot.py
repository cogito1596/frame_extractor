import os
import cv2
import zipfile
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes


BOT_TOKEN = os.getenv("BOT_TOKEN")


# Extract frames (2 FPS)
def extract_frames(video_path):
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)

    frame_interval = max(1, int(fps / 2))
    count = 0
    saved = 0
    images = []

    os.makedirs("frames", exist_ok=True)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if count % frame_interval == 0:
            filename = f"frames/frame_{saved}.jpg"
            cv2.imwrite(filename, frame)
            images.append(filename)
            saved += 1

        count += 1

    cap.release()
    return images


# Create ZIP
def create_zip(image_paths):
    zip_name = "frames.zip"
    with zipfile.ZipFile(zip_name, "w") as zipf:
        for img in image_paths:
            zipf.write(img, os.path.basename(img))
    return zip_name


# Handle video upload
async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    video = update.message.video

    if not video:
        return

    if video.duration > 45:
        await update.message.reply_text("❌ Max 45 sec video allowed.")
        return

    await update.message.reply_text("⏳ Processing...")

    file = await context.bot.get_file(video.file_id)
    video_path = "input.mp4"
    await file.download_to_drive(video_path)

    frames = extract_frames(video_path)

    # Optional: limit frames (safety)
    frames = frames[:60]

    zip_file = create_zip(frames)

    await update.message.reply_document(document=open(zip_file, "rb"))

    # Cleanup
    os.remove(video_path)
    os.remove(zip_file)
    for f in frames:
        os.remove(f)
    os.rmdir("frames")


# Run bot
app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(MessageHandler(filters.VIDEO, handle_video))

app.run_polling()
