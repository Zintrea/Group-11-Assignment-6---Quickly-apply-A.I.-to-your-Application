# Group 11 — MediaPipe AI Applications

โปรเจกต์รวมเว็บแอป AI 2 ส่วน: Image Classifier สำหรับจำแนกรูปภาพด้วย
EfficientNet-Lite0 และ Text Embedder สำหรับสร้างเวกเตอร์ข้อความ เปรียบเทียบ
ความหมาย และสาธิตการประเมินแนวโน้มอารมณ์ด้วย cosine similarity

โมเดลทั้งสองประมวลผลภายในเครื่อง ไม่ต้องส่งรูปหรือข้อความไปยังบริการ AI ภายนอก

## สมาชิกในกลุ่ม
- นายบุญพัฒน์ กิตติชนม์ธวัช 6710301033
- นายธนฤทธิ์ คำวิเศษ 6710301024
- นายศิรวิทย์ รักแก้ว 6710301018
- นายสมเกียรติ เสนาพรม 6710301017

## เอกสารเพิ่มเติม

- [คู่มือใช้งาน](docs/GUIDE.md) — ติดตั้ง เปิดเว็บ ใช้ CLI/API และแก้ปัญหา
- [หลักการทำงานและคำอธิบายโค้ด](docs/DEVELOP.md) — หลักการ Image Classification/Text Embedding สถาปัตยกรรม และหน้าที่ของโค้ด
- [Quick Reference](docs/KNOWLEDGE.md) — ความสามารถ ค่าคงที่ endpoints คำสั่ง และ checklist แบบย่อ

## ความสามารถ

### Image Classifier

- ธีมมืดสไตล์ Visual Studio Code ที่รองรับทั้ง desktop และ mobile
- หน้าเว็บแบบ responsive สำหรับเลือก ลากวาง และดูตัวอย่างรูปภาพ
- รองรับไฟล์ `.jpg`, `.jpeg` และ `.png` ขนาดไม่เกิน 10 MB
- เลือกแสดงผลได้ 3, 5 หรือ 10 อันดับ
- JSON API สำหรับเชื่อมต่อกับแอปพลิเคชันอื่น
- ลบไฟล์อัปโหลดชั่วคราวหลังประมวลผลทั้งกรณีสำเร็จและล้มเหลว
- health check สำหรับตรวจสอบความพร้อมของโมเดล
- CLI สำหรับทดสอบโมเดลด้วยรูปตัวอย่าง

### Text Embedder

- ธีมมืดชุดสีเดียวกับ Visual Studio Code ผ่าน Streamlit
- แปลงข้อความเป็น embedding vector
- เปรียบเทียบความหมายของ 2 ข้อความด้วย cosine similarity
- สาธิตแนวโน้มเชิงบวก/ลบด้วยการเทียบกับประโยคตัวอย่าง
- แนะนำข้อความภาษาอังกฤษให้ตรงกับตัวอย่างและ anchors ของโมเดล
- ใช้ Universal Sentence Encoder รูปแบบ TensorFlow Lite ภายในเครื่อง

## โครงสร้างสำคัญ

```text
app.py                         Flask web application และ JSON API
image_classifier.py            classifier ที่ใช้ร่วมกันระหว่างเว็บกับ CLI
Image-classification.py        entry point ที่คงชื่อไฟล์เดิมของงาน
models/efficientnet_lite0.tflite
samples/test.jpg               รูปแอปเปิลสำหรับทดสอบ
docs/                          คู่มือใช้งาน เอกสารเทคนิค และ quick reference
text_enbedder/Enbedder.py      Streamlit Text Embedder UI
text_enbedder/universal_sentence_encoder.tflite
.streamlit/config.toml         VS Code dark theme สำหรับ Streamlit
templates/index.html
static/app.js
static/styles.css
tests/test_app.py
tests/test_text_embedder.py
tests/test_launchers.py
launcher.ps1                    ตัวเปิดโปรแกรมร่วมสำหรับ Windows
เปิด Image Classifier.bat       ดับเบิลคลิกเพื่อเปิดเว็บจำแนกรูป
เปิด Text Embedder.bat          ดับเบิลคลิกเพื่อเปิดเว็บข้อความ
```

## เปิดใช้งานแบบไม่ต้องพิมพ์คำสั่ง (แนะนำ)

ดับเบิลคลิกไฟล์ที่ต้องการจากโฟลเดอร์โปรเจกต์:

- `เปิด Image Classifier.bat` เปิด [http://127.0.0.1:5000](http://127.0.0.1:5000)
- `เปิด Text Embedder.bat` เปิด [http://localhost:8501](http://localhost:8501)

ครั้งแรกอาจใช้เวลาหลายนาที เพราะตัวเปิดโปรแกรมจะสร้าง `.venv` และติดตั้ง dependencies
ให้โดยอัตโนมัติหากยังไม่พร้อม เมื่อเซิร์ฟเวอร์พร้อม เบราว์เซอร์จะเปิดเอง
ให้เปิดหน้าต่างตัวเปิดโปรแกรมค้างไว้ และปิดหน้าต่างนั้นเมื่อต้องการหยุดโปรแกรม

ขั้นตอนด้านล่างเป็นวิธีใช้ PowerShell สำหรับผู้พัฒนาหรือการแก้ปัญหา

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

ผลที่คาดหวังคือ Flask, MediaPipe และ Streamlit ติดตั้งสำเร็จโดยไม่มีข้อความ error

## เปิด Image Classifier

```powershell
.\run.ps1 web
```

เมื่อเห็น `Running on http://127.0.0.1:5000` ให้เปิด
[http://127.0.0.1:5000](http://127.0.0.1:5000) แล้วเลือกรูปภาพเพื่อวิเคราะห์

หยุดเซิร์ฟเวอร์ด้วย `Ctrl+C`

## เปิด Text Embedder

```powershell
.\run.ps1 text
```

เมื่อเห็น `Local URL: http://localhost:8501` ให้เปิด
[http://localhost:8501](http://localhost:8501) ฟีเจอร์มี 3 แท็บสำหรับสร้างเวกเตอร์,
เปรียบเทียบข้อความ และสาธิตแนวโน้มอารมณ์

หยุดเซิร์ฟเวอร์ด้วย `Ctrl+C`

## ทดลอง Image Classifier ผ่าน CLI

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

การทดสอบครอบคลุมหน้าเว็บภาพ, health check, validation/API, การลบไฟล์ชั่วคราว,
การโหลด Text Embedder, การใช้งานครบทั้ง 3 แท็บ และสัญญาการทำงานของ launcher

## แหล่งอ้างอิง

- [MediaPipe Image classification guide for Python](https://developers.google.com/edge/mediapipe/solutions/vision/image_classifier/python)
- [MediaPipe Image Classifier overview](https://developers.google.com/edge/mediapipe/solutions/vision/image_classifier)
- [MediaPipe Text embedding guide for Python](https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python)
- [Streamlit command-line installation](https://docs.streamlit.io/get-started/installation/command-line)
