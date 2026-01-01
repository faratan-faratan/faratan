from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
import cv2
import numpy as np
import imageio
import os

app = FastAPI()

# تنظیمات: مختصات گردن مانکن در عکس‌های شما
# (این اعداد را باید بر اساس عکس‌های واقعی خودتان تنظیم کنید)
SUIT_CONFIG = {
    "navy": {"path": "suit_navy.jpg", "neck_pos": (200, 150), "width": 100}, # سرمه ای
    "grey": {"path": "suit_grey.jpg", "neck_pos": (200, 150), "width": 100}, # طوسی
    "black": {"path": "suit_black.jpg", "neck_pos": (200, 150), "width": 100} # مشکی
}

def create_tryon_gif(user_image_bytes):
    # 1. خواندن عکس کاربر
    nparr = np.frombuffer(user_image_bytes, np.uint8)
    user_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    # 2. تشخیص چهره با مدل آماده OpenCV
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    gray = cv2.cvtColor(user_img, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 4)
    
    if len(faces) == 0:
        return None # چهره پیدا نشد

    # برداشتن اولین چهره پیدا شده
    (x, y, w, h) = faces[0]
    # کمی حاشیه دادن که فقط صورت خالی نباشد (کمی گردن هم باشد)
    face_img = user_img[y:y+h+int(h*0.2), x:x+w]
    
    frames = []
    
    # 3. حلقه برای ساخت فریم‌های GIF
    for color, config in SUIT_CONFIG.items():
        if not os.path.exists(config["path"]):
            continue # اگر عکس لباس نبود رد شو
            
        suit_img = cv2.imread(config["path"])
        
        # تغییر سایز صورت مشتری برای هماهنگی با لباس
        target_width = config["width"]
        ratio = target_width / face_img.shape[1]
        target_height = int(face_img.shape[0] * ratio)
        
        resized_face = cv2.resize(face_img, (target_width, target_height))
        
        # ترکیب صورت و لباس
        # (اینجا ساده‌ترین روش یعنی چسباندن مستطیلی استفاده شده)
        # برای کیفیت بهتر باید از ماسک دایره‌ای استفاده کرد
        nx, ny = config["neck_pos"] # مختصات گردن
        
        # کپی گرفتن از لباس برای خراب نشدن عکس اصلی
        frame = suit_img.copy()
        
        # قرار دادن صورت روی بدن (با چک کردن اینکه از کادر بیرون نزند)
        y1, y2 = ny - target_height, ny
        x1, x2 = nx - int(target_width/2), nx + int(target_width/2)
        
        try:
            frame[y1:y2, x1:x2] = resized_face
            
            # نوشتن متن روی عکس
            cv2.putText(frame, f"Faratan: {color.upper()}", (30, 50), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            # تبدیل رنگ برای فرمت GIF
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frames.append(frame_rgb)
        except:
            pass # اگر مختصات اشتباه بود رد شو

    # 4. ذخیره خروجی به صورت GIF
    output_path = "tryon_result.gif"
    imageio.mimsave(output_path, frames, fps=1.5) # سرعت عوض شدن عکس‌ها
    return output_path

@app.post("/virtual-try-on")
async def generate_tryon(file: UploadFile = File(...)):
    contents = await file.read()
    gif_path = create_tryon_gif(contents)
    
    if gif_path:
        return FileResponse(gif_path, media_type="image/gif")
    else:
        return {"error": "صورت در عکس تشخیص داده نشد. لطفا عکس واضح‌تری بفرستید."}
+++++++++++++++++++++