# MediaPipe AI Applications — Quick Reference

เอกสารนี้เป็นสรุปสำหรับค้นหาค่า คำสั่ง และหน้าที่ของไฟล์อย่างรวดเร็ว รายละเอียดการใช้งานอยู่ที่ [GUIDE.md](GUIDE.md) และหลักการ/คำอธิบายโค้ดอยู่ที่ [DEVELOP.md](DEVELOP.md)

## ความสามารถในหนึ่งตาราง

| หัวข้อ | รายละเอียด |
|---|---|
| งานหลัก | จำแนกภาพนิ่งทั้งภาพ (image classification) |
| โมเดล | EfficientNet-Lite0 รูปแบบ TensorFlow Lite |
| ชุดหมวดหมู่ | ImageNet 1,000 classes |
| ขนาดอินพุตโมเดล | 224 × 224 RGB; MediaPipe เตรียมภาพให้ |
| อินพุตหน้าเว็บ/API | JPG, JPEG, PNG สูงสุด 10 MB |
| ผลลัพธ์ | `label`, `score`, `index` เรียงคะแนนสูงไปต่ำ |
| จำนวนผล | หน้าเว็บ 3/5/10; service และ API 1–10 |
| ช่องทาง | Web UI, CLI, Python function, JSON API |
| การประมวลผล | ในเครื่องที่รัน Flask ไม่มี external AI API |
| Theme | Dark theme สไตล์ VS Code และ responsive |
| การเก็บรูป | บันทึกชั่วคราวด้วย UUID แล้วลบใน `finally` |
| งานข้อความ | สร้าง embedding, cosine similarity และ sentiment heuristic |
| โมเดลข้อความ | Universal Sentence Encoder รูปแบบ TensorFlow Lite |
| Text UI | Streamlit ที่ `http://localhost:8501` |
| ภาษาที่แนะนำสำหรับ Text UI | ภาษาอังกฤษ |

## คำสั่งหลัก

เปิดแบบไม่ใช้คำสั่ง: ดับเบิลคลิก `เปิด Image Classifier.bat` หรือ
`เปิด Text Embedder.bat` ตัวเปิดจะเตรียม environment และเปิด browser ให้เอง

```powershell
# ติดตั้ง
.\run.ps1 setup

# เปิดเว็บ http://127.0.0.1:5000
.\run.ps1 web

# เปิด Text Embedder http://localhost:8501
.\run.ps1 text

# จำแนกรูป samples/test.jpg ผ่าน CLI
.\run.ps1 cli

# รัน unit tests
.\run.ps1 test
```

## Endpoints

| Method | Path | Input | Success | หน้าที่ |
|---|---|---|---|---|
| `GET` | `/` | ไม่มี | HTML `200` | หน้าเว็บหลัก |
| `GET` | `/health` | ไม่มี | JSON `200` | ตรวจว่ามีไฟล์โมเดล |
| `POST` | `/classify` | multipart `image`, `max_results` | JSON `200` | จำแนกรูป |

Text Embedder ใช้ Streamlit ที่ port 8501 และยังไม่มี JSON endpoint

### HTTP status ที่ควรรู้

| Status | ความหมายในโปรเจกต์ |
|---|---|
| `200` | สำเร็จ |
| `400` | field/ชื่อไฟล์/นามสกุล/ค่า `max_results`/ไฟล์ว่างไม่ถูกต้อง |
| `413` | request เกินขนาดที่กำหนด |
| `500` | classifier หรือการถอดรหัสภาพล้มเหลว |
| `503` | `/health` หาไฟล์โมเดลไม่พบ |

## ค่าคงที่สำคัญ

| ไฟล์ | ชื่อ | ค่า/หน้าที่ |
|---|---|---|
| `app.py` | `ALLOWED_EXTENSIONS` | `.jpg`, `.jpeg`, `.png` |
| `app.py` | `DEFAULT_MAX_RESULTS` | 5 |
| `app.py` | `MAX_UPLOAD_BYTES` | `10 * 1024 * 1024` |
| `app.py` | `UPLOAD_DIR` | `uploads/` |
| `image_classifier.py` | `MODEL_PATH` | `models/efficientnet_lite0.tflite` |
| `image_classifier.py` | `TEST_IMAGE_PATH` | `samples/test.jpg` |
| `image_classifier.py` | `MIN_RESULTS` | 1 |
| `image_classifier.py` | `MAX_RESULTS` | 10 |
| `text_enbedder/Enbedder.py` | `MODEL_PATH` | `text_enbedder/universal_sentence_encoder.tflite` |

## แผนที่ไฟล์

| ไฟล์/โฟลเดอร์ | หน้าที่ |
|---|---|
| `README.md` | หน้าเริ่มต้นและคำสั่งสั้น ๆ |
| `app.py` | Flask app, routes, validation, temp-file lifecycle |
| `image_classifier.py` | service เรียก MediaPipe และ CLI logic |
| `Image-classification.py` | entry point ที่คงชื่อไฟล์เดิม |
| `models/` | เก็บโมเดล `.tflite` |
| `samples/` | รูปสำหรับทดลอง |
| `templates/index.html` | โครงสร้างหน้าเว็บ/Jinja |
| `static/app.js` | เลือกรูป ส่ง API และ render ผล |
| `static/styles.css` | dark theme และ responsive layout |
| `tests/test_app.py` | unit/API/layout regression tests |
| `tests/test_text_embedder.py` | Streamlit interaction/model/theme tests |
| `text_enbedder/Enbedder.py` | Text Embedder Streamlit UI |
| `text_enbedder/universal_sentence_encoder.tflite` | โมเดลข้อความ |
| `.streamlit/config.toml` | dark theme สำหรับ Streamlit |
| `launcher.ps1` | ตรวจ environment, รอ health check และเปิด browser |
| `เปิด Image Classifier.bat` | ตัวเปิด Image Classifier แบบดับเบิลคลิก |
| `เปิด Text Embedder.bat` | ตัวเปิด Text Embedder แบบดับเบิลคลิก |
| `run.ps1` | setup/web/cli/test พร้อมแก้ปัญหา Windows path |
| `uploads/` | ไฟล์ชั่วคราว runtime; ถูก ignore โดย Git |

## ฟังก์ชันหลัก

| Symbol | หน้าที่ |
|---|---|
| `app.create_app()` | สร้างและ configure Flask application |
| `app.index()` | render หน้าแรก |
| `app.health()` | รายงานการมีอยู่ของโมเดล |
| `app.classify()` | validate, save, classify, respond และ cleanup |
| `image_classifier.classify_image()` | ทำ inference หนึ่งภาพและคืน predictions |
| `image_classifier.main()` | CLI demo |
| `app.js: selectFile()` | ตรวจไฟล์และสร้าง preview |
| `app.js: renderPredictions()` | สร้างรายการผลลัพธ์อย่างปลอดภัย |
| `app.js: updateHealth()` | แสดงสถานะโมเดลบนหน้าเว็บ |
| `Enbedder.load_model()` | โหลดและ cache MediaPipe Text Embedder |
| `TextEmbedder.embed()` | แปลงข้อความเป็น embedding |
| `TextEmbedder.cosine_similarity()` | เปรียบเทียบ embedding สองรายการ |

## โครงสร้าง JSON

```json
{
  "filename": "example.jpg",
  "predictions": [
    {
      "label": "category name",
      "score": 0.75,
      "index": 123
    }
  ]
}
```

## Checklist เมื่อระบบมีปัญหา

1. ถ้าไม่ต้องการใช้ Terminal ให้ดับเบิลคลิกไฟล์ `.bat` ของโปรแกรม
2. มี `models/efficientnet_lite0.tflite` หรือไม่
3. เคยรัน `.\run.ps1 setup` และมี `.venv` หรือไม่
4. `/health` ตอบ `model_available: true` หรือไม่
5. รูปเปิดได้จริงและเป็น JPG/PNG ไม่เกิน 10 MB หรือไม่
6. `max_results` อยู่ระหว่าง 1–10 หรือไม่
7. มีโปรแกรมอื่นใช้ port 5000 หรือไม่
8. รัน `.\run.ps1 test` แล้วดู test แรกที่ล้มเหลว
9. ถ้า Text Embedder เปิดไม่ได้ ให้ตรวจ Streamlit และโมเดลด้วย `.\run.ps1 setup`

## คำศัพท์

| คำ | ความหมายสั้น ๆ |
|---|---|
| Classification | เลือกหมวดหมู่ที่อธิบายภาพทั้งภาพ |
| Inference | ใช้โมเดลที่ฝึกแล้วทำนายข้อมูลใหม่ |
| Training | ปรับค่าน้ำหนักโมเดลจากตัวอย่างและคำตอบ |
| Model | โครงสร้างและค่าน้ำหนักที่ใช้คำนวณผล |
| TensorFlow Lite | รูปแบบ/runtime โมเดลที่เหมาะกับงานขนาดเล็กและอุปกรณ์ปลายทาง |
| MediaPipe Task | API ระดับสูงที่จัดการ input, model และ output |
| Top-k | ผลคะแนนสูงสุดจำนวน k รายการ |
| Score | คะแนนความมั่นใจของโมเดล ไม่ใช่การรับประกันความถูกต้อง |
| Label | ชื่อหมวดหมู่ที่ผูกกับ output ของโมเดล |
| ImageNet | ชุดข้อมูล/ชุดหมวดหมู่ที่ใช้ฝึกโมเดลนี้ |
| Object detection | หาชนิดและตำแหน่งวัตถุ ซึ่งโปรแกรมรุ่นนี้ไม่ได้ทำ |
| Text embedding | เวกเตอร์หลายมิติที่แทนลักษณะเชิงความหมายของข้อความ |
| Cosine similarity | คะแนนเปรียบเทียบทิศทางของเวกเตอร์ ยิ่งสูงยิ่งใกล้กัน |
| Heuristic | กฎประมาณเพื่อสาธิต ไม่ใช่โมเดลที่รับประกันความแม่นยำ |
