# Group 11 — AI Image Classifier

เว็บแอปสำหรับจำแนกรูปภาพด้วย MediaPipe Image Classifier และโมเดล
EfficientNet-Lite0 ที่ผ่านการฝึกด้วยชุดข้อมูล ImageNet ผู้ใช้สามารถอัปโหลดรูปผ่าน
หน้าเว็บหรือเรียก JSON API และรับผลลัพธ์ที่เรียงตามคะแนนความมั่นใจได้

การประมวลผลเกิดขึ้นภายในเครื่อง ไม่ต้องส่งรูปภาพไปยังบริการ AI ภายนอก

## เอกสารเพิ่มเติม

- [คู่มือใช้งาน](docs/GUIDE.md) — ติดตั้ง เปิดเว็บ ใช้ CLI/API และแก้ปัญหา
- [หลักการทำงานและคำอธิบายโค้ด](docs/DEVELOP.md) — เหตุผลที่ AI จำแนกภาพได้ สถาปัตยกรรม และหน้าที่ของโค้ดแต่ละส่วน
- [Quick Reference](docs/KNOWLEDGE.md) — ความสามารถ ค่าคงที่ endpoints คำสั่ง และ checklist แบบย่อ

## ความสามารถ

- ธีมมืดสไตล์ Visual Studio Code ที่รองรับทั้ง desktop และ mobile
- หน้าเว็บแบบ responsive สำหรับเลือก ลากวาง และดูตัวอย่างรูปภาพ
- รองรับไฟล์ `.jpg`, `.jpeg` และ `.png` ขนาดไม่เกิน 10 MB
- เลือกแสดงผลได้ 3, 5 หรือ 10 อันดับ
- JSON API สำหรับเชื่อมต่อกับแอปพลิเคชันอื่น
- ลบไฟล์อัปโหลดชั่วคราวหลังประมวลผลทั้งกรณีสำเร็จและล้มเหลว
- health check สำหรับตรวจสอบความพร้อมของโมเดล
- CLI สำหรับทดสอบโมเดลด้วยรูปตัวอย่าง

## โครงสร้างสำคัญ

```text
app.py                         Flask web application และ JSON API
image_classifier.py            classifier ที่ใช้ร่วมกันระหว่างเว็บกับ CLI
Image-classification.py        entry point ที่คงชื่อไฟล์เดิมของงาน
models/efficientnet_lite0.tflite
samples/test.jpg               รูปแอปเปิลสำหรับทดสอบ
docs/                          คู่มือใช้งาน เอกสารเทคนิค และ quick reference
templates/index.html
static/app.js
static/styles.css
tests/test_app.py
```

## ติดตั้งบน Windows PowerShell

ต้องใช้ Python 3.10 ขึ้นไป จากโฟลเดอร์โปรเจกต์ให้รัน:

```powershell
.\run.ps1 setup
```

`run.ps1` จะสร้าง `.venv` ภายในโปรเจกต์และใช้ drive letter ชั่วคราวระหว่างทำงาน
เพื่อหลีกเลี่ยงข้อจำกัด path ยาวของ MediaPipe บน Windows เมื่อคำสั่งจบ drive
ชั่วคราวจะถูกถอดออกอัตโนมัติ

หาก PowerShell ปิดการรันสคริปต์ ให้ใช้:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1 setup
```

ผลที่คาดหวังคือ Flask และ MediaPipe ติดตั้งสำเร็จโดยไม่มีข้อความ error

## เปิดเว็บแอป

```powershell
.\run.ps1 web
```

เมื่อเห็น `Running on http://127.0.0.1:5000` ให้เปิด
[http://127.0.0.1:5000](http://127.0.0.1:5000) แล้วเลือกรูปภาพเพื่อวิเคราะห์

หยุดเซิร์ฟเวอร์ด้วย `Ctrl+C`

## ทดลองผ่าน CLI

```powershell
.\run.ps1 cli
```

โปรแกรมจะจำแนก `samples/test.jpg` และพิมพ์ผลลัพธ์ 5 อันดับ

## เรียกใช้งาน API

ตรวจสอบสถานะ:

```powershell
curl.exe http://127.0.0.1:5000/health
```

จำแนกรูปภาพและขอ 3 อันดับ:

```powershell
curl.exe -X POST -F "image=@samples/test.jpg" -F "max_results=3" http://127.0.0.1:5000/classify
```

ตัวอย่างโครงสร้างผลลัพธ์:

```json
{
  "filename": "test.jpg",
  "predictions": [
    {
      "index": 948,
      "label": "Granny Smith",
      "score": 0.25
    }
  ]
}
```

ค่าด้านบนเป็นผลที่ตรวจได้จาก `samples/test.jpg` และโมเดลที่อยู่ใน repository นี้
คะแนนของรูปอื่นจะแตกต่างกันตามเนื้อหาของภาพ

## ทดสอบ

```powershell
.\run.ps1 test
```

การทดสอบครอบคลุมหน้าเว็บ, health check, การตรวจชนิด/ขนาดไฟล์,
พารามิเตอร์จำนวนผลลัพธ์, response ของ API และการลบไฟล์ชั่วคราว

## แหล่งอ้างอิง

- [MediaPipe Image classification guide for Python](https://developers.google.com/edge/mediapipe/solutions/vision/image_classifier/python)
- [MediaPipe Image Classifier overview](https://developers.google.com/edge/mediapipe/solutions/vision/image_classifier)
