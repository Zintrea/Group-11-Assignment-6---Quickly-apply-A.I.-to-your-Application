# หลักการทำงานและคำอธิบายโค้ด

เอกสารนี้อธิบายทั้ง Image Classification และ Text Embedding ว่าข้อมูลไหลผ่านส่วนต่าง ๆ อย่างไร และแต่ละไฟล์ในโค้ดมีหน้าที่อะไร สำหรับขั้นตอนการใช้งานจริงให้อ่าน [GUIDE.md](GUIDE.md) และดูค่าที่ต้องค้นหาเร็ว ๆ ได้ที่ [KNOWLEDGE.md](KNOWLEDGE.md)

## ภาพรวมสถาปัตยกรรม Image Classifier

โปรแกรมแบ่งเป็น 4 ชั้น:

```mermaid
flowchart LR
    U[ผู้ใช้] -->|เลือกหรือลากรูป| B[Browser UI<br/>HTML CSS JavaScript]
    B -->|multipart/form-data<br/>POST /classify| F[Flask app.py]
    F -->|ไฟล์ชั่วคราว + max_results| S[image_classifier.py]
    S --> M[MediaPipe Image Classifier]
    M --> T[EfficientNet-Lite0<br/>TensorFlow Lite]
    T -->|label score index| S
    S -->|predictions| F
    F -->|JSON response| B
    B -->|รายการอันดับและแถบคะแนน| U
```

- Browser UI รับอินพุตและแสดงผล
- Flask เป็น web server และตรวจ request
- `image_classifier.py` เป็น service กลางที่ใช้ได้ทั้งเว็บและ CLI
- MediaPipe โหลดและเรียกโมเดล TensorFlow Lite เพื่อทำ inference

## ภาพรวมสถาปัตยกรรม Text Embedder

```mermaid
flowchart LR
    U[ผู้ใช้] --> ST[Streamlit UI<br/>text_enbedder/Enbedder.py]
    ST -->|ข้อความ| MP[MediaPipe Text Embedder]
    MP --> USE[Universal Sentence Encoder<br/>TensorFlow Lite]
    USE -->|embedding vector| MP
    MP --> ST
    ST -->|vector / cosine similarity / heuristic| U
```

Text Embedder เป็นเว็บ Streamlit แยกจาก Flask แต่ใช้ virtual environment และ MediaPipe ชุดเดียวกัน `MODEL_PATH` สร้างจากตำแหน่งของ `Enbedder.py` จึงหาโมเดลได้ไม่ว่าจะเรียกโปรแกรมจาก directory ใด และใช้ `absolute()` เพื่อคง short drive ที่ `run.ps1` สร้างบน Windows

โปรเจกต์นี้ไม่ได้ฝึกโมเดลใหม่ขณะใช้งาน แต่ใช้โมเดลที่ฝึกเสร็จแล้วเพื่อทำ **inference** ทั้งกับรูปและข้อความ

## ทำไม AI จึงจำแนกรูปภาพได้

### 1. เรียนรู้จากตัวอย่างที่มีคำตอบ

EfficientNet-Lite0 ถูกฝึกด้วยชุดข้อมูล ImageNet ซึ่งประกอบด้วยภาพจำนวนมากที่มีป้ายกำกับ โมเดลจึงปรับค่าน้ำหนักภายในระหว่างการฝึกเพื่อให้ผลของภาพเข้าใกล้หมวดหมู่ที่ถูกต้อง

โมเดลที่รวมอยู่ในโปรเจกต์รู้จัก 1,000 หมวดหมู่จาก ImageNet เช่น สัตว์ อาหาร พาหนะ และสิ่งของบางชนิด หมวดหมู่เหล่านี้ถูกกำหนดตั้งแต่ขั้นตอนฝึก โปรแกรมจึงไม่ได้สร้างชื่อหมวดหมู่ใหม่เอง

### 2. แปลงพิกเซลเป็นลักษณะสำคัญ

ภาพดิจิทัลคือชุดค่าพิกเซลหลายช่องสี โครงข่ายประสาทเทียมสำหรับภาพจะค่อย ๆ สกัดรูปแบบตั้งแต่ระดับง่ายไปยาก เช่น:

1. ขอบ เส้น สี และพื้นผิว
2. รูปร่างหรือส่วนประกอบ เช่น วงกลม ใบไม้ ขน หรือดวงตา
3. รูปแบบระดับวัตถุที่สัมพันธ์กับหมวดหมู่ในชุดฝึก

EfficientNet ออกแบบการขยายความลึก ความกว้าง และความละเอียดของเครือข่ายอย่างสมดุล ส่วน EfficientNet-Lite ปรับให้เหมาะกับการ inference บนอุปกรณ์ที่มีทรัพยากรจำกัด

### 3. เตรียมภาพให้ตรงกับรูปแบบที่โมเดลคาดหวัง

โมเดล EfficientNet-Lite0 ที่ MediaPipe แนะนำใช้อินพุตขนาด `224 × 224` พิกเซลแบบ RGB ตัว MediaPipe Image Classifier รองรับการเตรียมอินพุต เช่น หมุนภาพ ย่อ/ปรับขนาด normalize ค่า และแปลง color space โดยอาศัยข้อมูลกำกับในโมเดล

ในโปรเจกต์จึงไม่เห็นโค้ด resize หรือ normalize ที่เขียนเอง เพราะขั้นตอนเหล่านั้นอยู่ภายใน MediaPipe task และ metadata ของไฟล์ `.tflite`

### 4. คำนวณคะแนนและจัดอันดับ

เมื่อข้อมูลผ่านเครือข่าย โมเดลจะสร้างคะแนนสำหรับหมวดหมู่ที่รู้จัก MediaPipe คืนผลเป็นรายการ category ซึ่งโดยทั่วไปเรียงคะแนนจากมากไปน้อย โค้ดกำหนด `max_results` เพื่อรับเฉพาะอันดับบนสุด 1–10 รายการ

แต่ละผลมี:

- `label`: ชื่อหมวดหมู่จาก label map ใน metadata
- `score`: คะแนนความมั่นใจ ปกติอยู่ในช่วง 0–1
- `index`: ดัชนีของหมวดหมู่ใน output tensor

คะแนนสูงหมายถึงโมเดลเห็นรูปแบบที่สอดคล้องกับหมวดหมู่นั้นมากกว่า ไม่ได้พิสูจน์ว่าคำตอบถูกต้องแน่นอน

## ทำไม Text Embedder จึงเปรียบเทียบข้อความได้

Universal Sentence Encoder แปลงข้อความเป็นเวกเตอร์หลายมิติที่เก็บลักษณะเชิงความหมาย MediaPipe จัดการ tokenization และ tensor preprocessing ภายใน `embed()` โปรแกรมจึงส่งข้อความ `str` เข้าโมเดลได้โดยตรง

เมื่อต้องเปรียบเทียบ 2 ข้อความ โปรแกรมใช้ `TextEmbedder.cosine_similarity()` วัดมุมระหว่างเวกเตอร์ ค่ายิ่งสูงแปลว่าทิศทางเวกเตอร์ใกล้กันมากขึ้น แต่ similarity ไม่ใช่หลักฐานว่าประโยคเหมือนกันทุกบริบท

แท็บแนวโน้มอารมณ์ไม่ได้ใช้ sentiment classifier โดยตรง แต่สร้าง embedding ของข้อความผู้ใช้และประโยคตัวอย่างเชิงบวก/ลบภาษาอังกฤษ แล้วเลือกฝั่งที่ cosine similarity สูงกว่า ผลจึงเป็น heuristic สำหรับการสาธิตเท่านั้น และหน้าเว็บแนะนำให้ใช้อินพุตภาษาอังกฤษให้สอดคล้องกับ anchors

## ลำดับการทำงานหนึ่งคำขอของ Image Classifier

```mermaid
sequenceDiagram
    actor User as ผู้ใช้
    participant JS as static/app.js
    participant API as app.py
    participant CLS as image_classifier.py
    participant MP as MediaPipe + TFLite

    User->>JS: เลือกไฟล์และกดวิเคราะห์
    JS->>JS: ตรวจนามสกุลและขนาด
    JS->>API: POST /classify
    API->>API: ตรวจ image และ max_results
    API->>API: บันทึกชื่อสุ่มใน uploads/
    API->>CLS: classify_image(path, max_results)
    CLS->>CLS: ตรวจ model/image/range
    CLS->>MP: โหลดภาพและทำ inference
    MP-->>CLS: categories
    CLS-->>API: [{label, score, index}]
    API-->>JS: JSON 200
    API->>API: ลบไฟล์ชั่วคราวใน finally
    JS-->>User: แสดงอันดับและแถบคะแนน
```

รายละเอียดสำคัญ:

1. JavaScript ตรวจไฟล์เพื่อให้ผู้ใช้ทราบข้อผิดพลาดเร็ว
2. Flask ตรวจซ้ำ เพราะ request สามารถถูกส่งโดยไม่ผ่านหน้าเว็บได้
3. ชื่อที่ใช้บันทึกจริงเป็น UUID ไม่ใช่ชื่อเดิม ช่วยป้องกันชื่อซ้ำและหลีกเลี่ยงการนำ path จากผู้ใช้มาใช้ตรง ๆ
4. ชื่อเดิมใช้เฉพาะใน response เพื่อแสดงบนหน้าเว็บ
5. `finally` ลบไฟล์ชั่วคราวไม่ว่าการจำแนกจะสำเร็จหรือล้มเหลว

## อธิบายโค้ดตามไฟล์

### `app.py` — เว็บเซิร์ฟเวอร์และ API

ไฟล์นี้เป็นขอบเขตระหว่าง client กับ classifier

#### ค่าคงที่

- `PROJECT_DIR`: รากของโปรเจกต์ อ้างจากตำแหน่งไฟล์ จึงไม่ขึ้นกับ current working directory
- `UPLOAD_DIR`: โฟลเดอร์เก็บไฟล์ระหว่างประมวลผล
- `ALLOWED_EXTENSIONS`: `.jpg`, `.jpeg`, `.png`
- `DEFAULT_MAX_RESULTS`: ค่าเริ่มต้น 5 อันดับ
- `MAX_UPLOAD_BYTES`: จำกัด request ที่ 10 MB

#### `create_app(test_config=None)`

ใช้รูปแบบ application factory เพื่อสร้าง Flask app และเปิดให้ tests แทนค่าคอนฟิก เช่น upload directory และขนาดสูงสุดได้โดยไม่แก้ production config

ภายในฟังก์ชัน:

- ตั้ง `MAX_CONTENT_LENGTH` ให้ Flask/Werkzeug ปฏิเสธ request ที่ใหญ่เกิน
- ตั้ง `UPLOAD_FOLDER`
- สร้างโฟลเดอร์ upload หากยังไม่มี
- ลงทะเบียน routes และ error handler

#### `GET /`

render `templates/index.html` พร้อมส่งค่าเริ่มต้นและขนาดไฟล์สูงสุดเข้า template เพื่อให้ข้อความใน UI และ JavaScript ใช้ค่าจาก server

#### `GET /health`

ตรวจว่า `MODEL_PATH.is_file()` หรือไม่:

- มีโมเดล: HTTP `200`, `status: ok`
- ไม่มีโมเดล: HTTP `503`, `status: unavailable`

health check นี้ยืนยันการมีอยู่ของไฟล์โมเดล แต่ไม่ได้รัน inference เต็มรูปแบบ

#### `POST /classify`

ตรวจตามลำดับดังนี้:

1. มี multipart field ชื่อ `image`
2. มีชื่อไฟล์
3. นามสกุลอยู่ในรายการที่อนุญาต
4. `max_results` แปลงเป็นจำนวนเต็มได้
5. ค่าอยู่ระหว่าง `MIN_RESULTS` และ `MAX_RESULTS`
6. บันทึกไฟล์ด้วยชื่อ `uuid4().hex`
7. ปฏิเสธไฟล์ว่าง
8. เรียก `classify_image()`
9. คืน JSON หรือ error ที่เหมาะสม
10. ลบไฟล์ใน `finally`

ข้อสังเกต: การตรวจนามสกุลไม่ได้พิสูจน์ว่าเนื้อหาเป็นภาพจริง หากไฟล์ปลอมผ่านเข้ามา MediaPipe จะถอดรหัสไม่สำเร็จและ endpoint คืน `500 image classification failed`

#### `RequestEntityTooLarge` handler

เปลี่ยน exception จาก request ที่เกินขนาดเป็น JSON พร้อม HTTP `413` เพื่อให้หน้าเว็บและ API client อ่าน error รูปแบบเดียวกันได้

### `image_classifier.py` — แกนกลางการจำแนก

#### ค่าคงที่

- `MODEL_PATH`: `models/efficientnet_lite0.tflite`
- `TEST_IMAGE_PATH`: `samples/test.jpg`
- `MIN_RESULTS` / `MAX_RESULTS`: 1 และ 10

#### `classify_image(image_path, max_results=5, model_path=MODEL_PATH)`

ฟังก์ชันนี้ไม่ผูกกับ Flask จึง reuse จาก CLI หรือ Python code อื่นได้

ขั้นตอนภายใน:

1. แปลง path เป็น absolute path
2. ตรวจช่วง `max_results`
3. ตรวจไฟล์โมเดลและภาพ
4. สร้าง `ImageClassifierOptions`
   - `BaseOptions` ระบุตำแหน่งโมเดล
   - `max_results` จำกัด top-k
   - `RunningMode.IMAGE` ระบุว่าประมวลผลภาพนิ่งทีละรูป
5. `mp.Image.create_from_file()` ถอดรหัสไฟล์เป็น MediaPipe Image
6. `ImageClassifier.create_from_options()` สร้าง classifier
7. `classifier.classify(image)` ทำ inference
8. ปิด resource ด้วย context manager `with`
9. อ่าน categories จาก classifier head แรก
10. แปลงผลเป็น dictionary ที่ JSON serialize ได้

การเลือก label ใช้ fallback ตามลำดับ:

```text
display_name -> category_name -> class_<index>
```

จึงยังมีชื่อแสดงผลได้แม้ metadata บางส่วนไม่มีชื่อหมวดหมู่

#### `main()`

เป็น CLI demo: เรียก `classify_image(TEST_IMAGE_PATH)` แล้วพิมพ์อันดับ, label, score 4 ตำแหน่งทศนิยม และ index

### `Image-classification.py` — entry point ชื่อเดิม

ไฟล์นี้คงชื่อไฟล์จากงานเดิมไว้เพื่อความเข้ากันได้ โดย import `main` จาก `image_classifier.py` แทนการทำ classifier ซ้ำ ทำให้แก้ logic ที่เดียวแล้วทั้ง CLI และเว็บใช้พฤติกรรมเดียวกัน

### `templates/index.html` — โครงสร้างหน้าเว็บ

ส่วนสำคัญ:

- `<html lang="th">` ระบุภาษาสำหรับ browser และ assistive technology
- form มี `data-max-upload-bytes` รับค่าจำกัดจาก Flask
- input ใช้ `accept` ช่วยกรองชนิดไฟล์ใน file picker
- drop zone รองรับ mouse, drag-and-drop และ keyboard
- `hidden` ควบคุมการสลับระหว่าง drop zone, preview, empty state และ results
- `aria-live` แจ้งสถานะให้ screen reader
- Jinja แทรกค่าขนาดไฟล์และจำนวนผลลัพธ์เริ่มต้นจาก server

### `static/app.js` — พฤติกรรมฝั่งเบราว์เซอร์

#### State

- `selectedFile`: ไฟล์ที่กำลังจะส่ง
- `previewUrl`: object URL สำหรับ preview

#### ฟังก์ชัน UI

- `setMessage()`: แสดงสถานะสำเร็จหรือ error
- `clearPreviewUrl()`: เรียก `URL.revokeObjectURL()` คืน resource ของ browser
- `clearResults()`: ล้างผลเก่าเมื่อเปลี่ยนรูป
- `resetSelection()`: กลับสู่สถานะก่อนเลือกรูป
- `selectFile()`: ตรวจนามสกุล/ขนาด และสร้าง preview
- `renderPredictions()`: สร้าง DOM สำหรับอันดับและแถบคะแนน

การแสดง label ใช้ `textContent` ไม่ประกอบ HTML string จึงลดความเสี่ยงที่ชื่อไฟล์หรือ label จะถูกตีความเป็น HTML

#### Event handlers

- click/Enter/Space เปิด file picker
- drag events ป้องกัน browser เปิดไฟล์ทับหน้าเดิมและเพิ่มสถานะ visual
- drop/change เรียก `selectFile()`
- submit สร้าง `FormData`, เรียก `fetch('/classify')`, แสดง loading และ render JSON
- `updateHealth()` เรียก `/health` เมื่อโหลดหน้า
- `beforeunload` คืน object URL

### `static/styles.css` — รูปลักษณ์และ responsive layout

CSS กำหนดชุดสีเข้มสไตล์ VS Code, card, drop zone, preview, progress meter และ media queries สำหรับหน้าจอเล็ก กฎ `[hidden] { display: none !important; }` สำคัญต่อ state ของ UI เพราะป้องกัน style อื่นทำให้องค์ประกอบที่ควรซ่อนกลับมาแสดงพร้อมกัน

layout หลักจัด card ให้อยู่ด้านบนด้วย `align-items: start` ทำให้ความสูงของฝั่งผลลัพธ์ไม่ดึง card อัปโหลดให้ยืดผิดรูปหลังวางภาพ

### `text_enbedder/Enbedder.py` — Text Embedder Streamlit UI

ไฟล์นี้สร้าง MediaPipe `TextEmbedder` จาก Universal Sentence Encoder และ cache resource ด้วย `st.cache_resource` เพื่อไม่โหลดโมเดลใหม่ทุกครั้งที่ผู้ใช้เปลี่ยน widget

- `MODEL_PATH` อ้างจาก `Path(__file__).absolute().parent` ไม่ขึ้นกับ current working directory และไม่คลาย short drive กลับเป็น path ยาว
- แท็บแรกเรียก `embed()` แล้วแสดง embedding vector
- แท็บที่สองเรียก `embed()` สองครั้งและคำนวณ cosine similarity
- ทั้งสามแท็บใช้ `st.form` เพื่อส่งค่าข้อความพร้อมการกดปุ่มในรอบเดียว
- แท็บที่สามเทียบข้อความกับ positive/negative anchors ภาษาอังกฤษเพื่อสาธิต heuristic
- `.streamlit/config.toml` กำหนดชุดสี dark theme สไตล์ VS Code

### `run.ps1` — ตัวเรียกงานบน Windows

รองรับ 5 action:

- `setup`: สร้าง `.venv` และติดตั้ง dependencies
- `web`: รัน `app.py`
- `text`: รัน `text_enbedder/Enbedder.py` ด้วย Streamlit ที่ port 8501
- `cli`: รัน `Image-classification.py`
- `test`: รัน `unittest` ทั้งหมด

สคริปต์ map path เป็น drive ชั่วคราวและตั้ง `PYTHONUTF8=1` กับ `PYTHONIOENCODING=utf-8` เพื่อรองรับ path/ข้อความภาษาไทย จากนั้นคืนค่า environment และถอด drive ใน `finally`

### `launcher.ps1` และไฟล์ `.bat` — ตัวเปิดแบบดับเบิลคลิก

ไฟล์ `เปิด Image Classifier.bat` และ `เปิด Text Embedder.bat` เป็น entry point สำหรับผู้ใช้ทั่วไป ทั้งสองไฟล์ส่งชนิดแอปให้ `launcher.ps1` เพื่อใช้ขั้นตอนร่วมกัน:

1. ตรวจ health endpoint เพื่อไม่เปิดเซิร์ฟเวอร์ซ้ำ
2. ตรวจ `.venv` และโฟลเดอร์แพ็กเกจหลักใน `site-packages`
3. เรียก `run.ps1 setup` อัตโนมัติเมื่อ environment ยังไม่พร้อม
4. สร้าง background job ที่รอ health endpoint ตอบ `200`
5. เปิด URL ด้วย default browser เมื่อแอปพร้อม
6. เรียก `run.ps1 web` หรือ `run.ps1 text` เพื่อคงการจัดการ short path ไว้ที่จุดเดียว

ไฟล์ `.bat` เรียก PowerShell ด้วย `ExecutionPolicy Bypass` เฉพาะ process นั้น จึงไม่แก้ execution policy ถาวรของเครื่อง และจะ `pause` เฉพาะกรณีล้มเหลวเพื่อไม่ให้ข้อความ error หายไปพร้อมหน้าต่าง

### `tests/` — การทดสอบ

ใช้ `unittest`, Flask test client, temporary directory และ mock เพื่อแยก tests ออกจาก inference จริงในกรณี API ส่วนใหญ่

ครอบคลุม:

- หน้าแรกตอบ `200`
- CSS มี dark scheme และกฎป้องกัน hidden layout
- health check พบโมเดล
- ไม่มี field, นามสกุลผิด, ไฟล์ว่าง และ `max_results` ผิด
- response สำเร็จมี predictions
- ไฟล์ชั่วคราวถูกลบหลังสำเร็จและล้มเหลว
- request เกินขนาดตอบ `413`
- โมเดลข้อความและ Streamlit dark theme มีอยู่
- Text Embedder โหลดโดยไม่มี exception
- สร้าง vector, เปรียบเทียบ similarity และสาธิตแนวโน้มอารมณ์ได้
- launcher รองรับทั้งสองแอป มี health URL, setup fallback และเปิด browser

## ความสามารถและขอบเขต

### สิ่งที่ทำได้

- จำแนกภาพนิ่งหนึ่งภาพเป็นหมวดหมู่ ImageNet
- แสดงผล top-k 1–10 รายการ
- ใช้งานผ่านเว็บ, Python/CLI และ HTTP API
- ประมวลผลโมเดลภายในเครื่อง
- ทำงานกับ JPG/JPEG/PNG ไม่เกิน 10 MB ผ่านเว็บ
- ตรวจความพร้อมของไฟล์โมเดล
- ลบไฟล์อัปโหลดชั่วคราวหลัง request
- รองรับ desktop/mobile และ keyboard interaction พื้นฐาน
- สร้าง embedding vector จากข้อความ
- เปรียบเทียบความหมายของสองข้อความด้วย cosine similarity
- สาธิตแนวโน้มอารมณ์จาก positive/negative anchors
- ใช้ Text Embedder ผ่าน Streamlit dark theme

### สิ่งที่ยังไม่ใช่ความสามารถของรุ่นนี้

- ไม่ได้ตรวจหาตำแหน่งวัตถุหรือวาด bounding box
- ไม่ได้แยกหลายวัตถุเป็นรายตำแหน่ง
- ไม่ได้เรียนรู้เพิ่มอัตโนมัติจากรูปที่ผู้ใช้อัปโหลด
- ไม่รับ video หรือ live camera แม้ MediaPipe API รองรับโหมดเหล่านั้น
- ไม่รู้จักหมวดหมู่นอก 1,000 classes ของโมเดลเดิมอย่างเชื่อถือได้
- ไม่มีระบบผู้ใช้ ฐานข้อมูล ประวัติผล หรือ cloud deployment
- ไม่ตรวจเนื้อหาไฟล์ด้วย MIME/magic bytes ก่อนส่งให้ decoder
- health check ยังไม่ยืนยันว่าโมเดลเปิดและ inference ได้จริง
- Text Embedder ไม่มี JSON API หรือ CLI ในรุ่นนี้
- แท็บแนวโน้มอารมณ์ไม่ใช่ sentiment classifier ที่ผ่านการประเมินความแม่นยำ

## ข้อจำกัดของผลลัพธ์โมเดล

- หมวดหมู่จริงไม่มีใน ImageNet labels ของโมเดล
- วัตถุเล็กเกินไปหรือมีหลายวัตถุเด่นในภาพเดียว
- ภาพมืด เบลอ ถูกบัง หรือมุมมองต่างจากชุดฝึก
- ฉากหลังมีลักษณะที่โมเดลเคยเชื่อมโยงกับหมวดหมู่อื่น
- ความเอนเอียงหรือการกระจายข้อมูลในชุดฝึกไม่ตรงกับโลกจริง
- คะแนนอันดับต้น ๆ ใกล้กันมาก
- similarity ของข้อความอาจสูงเพราะใช้หัวข้อหรือคำร่วมกัน แม้เจตนาต่างกัน
- ภาษา ประโยคประชด และบริบทที่ไม่อยู่ในข้อความอาจทำให้ heuristic อารมณ์ผิด

หากโจทย์ต้องจำแนกคลาสเฉพาะ เช่น ประเภทสินค้าในมหาวิทยาลัย ควรสร้าง dataset ของคลาสเหล่านั้นและฝึก custom model ที่มี metadata ตรงตาม MediaPipe Image Classifier

## แนวทางพัฒนาต่อ

1. ตรวจ MIME signature และ decode รูปก่อนบันทึก/จำแนก
2. cache classifier instance เพื่อลดเวลาสร้างโมเดลทุก request โดยออกแบบเรื่อง thread safety ให้ชัดเจน
3. เพิ่ม integration test ที่รัน inference ด้วยรูปจริงและกำหนดเกณฑ์ที่ทนต่อคะแนนแกว่ง
4. เพิ่ม score threshold เพื่อซ่อนผลที่คะแนนต่ำมาก
5. แยก error ภาพเสียออกจาก internal error เพื่อคืน `400` ที่สื่อความหมายกว่า
6. รองรับ custom model และ label ภาษาไทย
7. หากต้องการตำแหน่งวัตถุ ให้เปลี่ยนหรือเพิ่ม Object Detector แทนการใช้ classifier อย่างเดียว
8. หากต้องการวิเคราะห์อารมณ์จริง ให้ใช้ Text Classifier ที่ฝึกกับ sentiment dataset และมีชุดประเมินแยก

## แหล่งอ้างอิงทางเทคนิค

- [Google AI Edge — Image classification task guide](https://developers.google.com/edge/mediapipe/solutions/vision/image_classifier)
- [Google AI Edge — Image classification guide for Python](https://developers.google.com/edge/mediapipe/solutions/vision/image_classifier/python)
- [Google AI Edge — Python ImageClassifier API](https://ai.google.dev/edge/api/mediapipe/python/mp/tasks/vision/ImageClassifier)
- [Google AI Edge — Text embedding guide for Python](https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python)
- [Google AI Edge — Python TextEmbedder API](https://ai.google.dev/edge/api/mediapipe/python/mp/tasks/text/TextEmbedder)
- [Streamlit — App testing](https://docs.streamlit.io/develop/api-reference/app-testing)
- [EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks](https://arxiv.org/abs/1905.11946)
- [ImageNet](https://www.image-net.org/)
