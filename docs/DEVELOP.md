# การพัฒนาและสถาปัตยกรรม

เอกสารนี้อธิบายโครงสร้างทางเทคนิคหลัง refactor จาก Flask + Streamlit สองเว็บ
เป็น Flask application เดียว วิธีใช้งานจริงอยู่ที่ [GUIDE.md](GUIDE.md)

## เป้าหมายของ refactor

รุ่นเดิมมี Flask Image Classifier ที่พอร์ต 5000 และ Text Embedder UI แยกด้วย
Streamlit ที่พอร์ต 8501 รุ่นปัจจุบันรวมเป็น Flask เว็บเดียวที่พอร์ต 5000
โดยแยก model logic ไว้ใน services และใช้ Vanilla JavaScript เฉพาะงานโต้ตอบ
ใน browser เช่น tabs, fetch, localStorage และ IndexedDB

## ภาพรวม

```mermaid
flowchart LR
    B[Browser HTML/CSS] -->|GET/POST| F[Flask app.py]
    B -->|img src| V[GET /video-feed]
    F --> I[ImageClassifierService]
    F --> T[TextEmbedderService]
    V --> C[CameraStream / OpenCV]
    C --> I
    I --> IM[EfficientNet-Lite0]
    T --> TM[Universal Sentence Encoder]
```

`app.py` เป็น HTTP boundary เท่านั้น ส่วน model และ camera lifecycle อยู่ใน `services/`
จึงทดสอบ routes ด้วย fake services ได้โดยไม่เปิดกล้องหรือโหลดโมเดลจริง

## ImageClassifierService

`services/image_service.py` สร้าง MediaPipe Image Classifier ด้วย `max_results=10`
หนึ่งครั้งผ่าน `@lru_cache` แล้ว slice ผลตาม 1–10 ที่ request ต้องการ ทั้ง path และ
OpenCV frame ใช้ classifier instance เดียวกัน การเรียก native classifier ถูกครอบด้วย
`Lock` เพราะ Flask ทำงานแบบ threaded

ภาพ OpenCV เป็น BGR จึงแปลงเป็น RGB ก่อนสร้าง `mp.Image`
`image_classifier.py` ยังคง `classify_image()` และ CLI เดิมไว้เป็น compatibility layer

## CameraStream

`services/camera_service.py` เปิด webcam หมายเลข 0 ที่ฝั่ง server และอ่าน frame ต่อเนื่อง
แต่ละ frame ถูกส่งให้ ImageClassifierService จากนั้น OpenCV วาด Top 3 และ encode JPEG
route `/video-feed` ส่งผลแบบ `multipart/x-mixed-replace` ทำให้ `<img>` แสดงภาพต่อเนื่องได้
โดยไม่ต้องใช้ JavaScript ในการเปิด stream

มี non-blocking stream lock เพื่อป้องกัน browser สองหน้าจับ webcam เดียวกันพร้อมกัน
เมื่อ generator ปิด `finally` จะ release กล้องและคืน lock

## TextEmbedderService

`services/text_service.py` โหลด Universal Sentence Encoder ครั้งเดียวผ่าน `@lru_cache`
และใช้ lock ครอบ native embedder มีสาม public operations:

- `embed(value)` คืน float vector ที่ JSON แปลงได้
- `compare(first, second)` คืน cosine similarity
- `sentiment(value)` คืน label และ similarity กับ positive/negative anchors

anchors ถูก embed ครั้งเดียวตอนสร้าง service ฟีเจอร์ sentiment เป็น similarity heuristic
ไม่ใช่โมเดล classification ที่ผ่านการฝึกหรือประเมินกับ sentiment dataset

## Flask routes

- `GET /` render หน้าเว็บรวม
- `POST /image` decode และจำแนกภาพ แล้ว render HTML
- `POST /compare` เปรียบเทียบข้อความ แล้ว render HTML
- `POST /sentiment` ประเมินแนวโน้ม แล้ว render HTML
- `POST /embed` คืน embedding vector, dimension และ checksum แบบ JSON
- `POST /api/compare` คืน cosine similarity แบบ JSON สำหรับ browser
- `POST /api/sentiment` คืน label และคะแนนสองฝั่งแบบ JSON สำหรับ browser
- `GET /video-feed` ส่ง MJPEG จาก webcam
- `GET /health` ตรวจไฟล์โมเดลทั้งสอง
- `POST /classify` รักษา JSON API รุ่นเดิม

Upload ถูกอ่านใน memory และ decode ด้วย `cv2.imdecode` จึงไม่ต้องสร้างไฟล์ชั่วคราว
นอกจากตรวจนามสกุลแล้ว ระบบยังปฏิเสธ byte content ที่ไม่ใช่ภาพจริง

`static/app.js` ใช้ IndexedDB object store `analyses` โดยเก็บรายการเรียงตามเวลา
และลบรายการเก่าหลังรายการที่ 20 ทุกครั้งที่บันทึกใหม่ ภาพในประวัติเป็น preview
JPEG ที่ย่อไม่เกิน 1280px เพื่อลดการใช้พื้นที่ browser ส่วน localStorage เก็บเฉพาะ
ค่าฟอร์มและ panel ล่าสุด ไม่เก็บไฟล์ input ซึ่ง browser ไม่อนุญาตให้ restore

## Dependency injection และ tests

`create_app(test_config)` รับ factories ผ่าน Flask config:

- `IMAGE_SERVICE_FACTORY`
- `TEXT_SERVICE_FACTORY`
- `CAMERA_STREAM_FACTORY`

unit tests จึงใช้ fake services เพื่อตรวจ HTML, validation, status code และ API contract
ส่วน integration tests โหลด `.tflite` จริงและทำ inference จริง กล้องใช้ fake capture
เพื่อตรวจ encoding, overlay path และ resource cleanup โดยไม่จับ hardware

## Windows short path

MediaPipe อาจ import หรืออ่านไฟล์ผิดพลาดจาก path ยาวที่มีอักษรไทย `run.ps1` จึงสร้าง
drive ชั่วคราวจาก P: ถึง Z:, รันทุก action ผ่าน drive นั้น และยกเลิก mapping ใน `finally`
service ทุกตัวใช้ `Path.absolute()` ไม่ใช้ `resolve()` เพื่อไม่ให้ path ย้อนกลับไปยังชื่อยาว
