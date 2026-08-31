# Group 11 — Unified Flask AI Lab

เว็บ Flask หน้าเดียวในรูปแบบ University Lab Tool สำหรับงาน MediaPipe สองโมเดล:

- จำแนกภาพจาก webcam แบบ realtime พร้อม Top 3 บนภาพ
- อัปโหลด JPG/PNG พร้อม preview และ drag-and-drop เพื่อจำแนกภาพนิ่ง
- แสดง embedding vector, จำนวนมิติ และ checksum ของข้อความ
- เปรียบเทียบความหมายของคำหรือประโยคภาษาอังกฤษ
- สาธิตแนวโน้มอารมณ์ด้วย similarity กับ positive/negative anchors
- สถานะ Flask, โมเดล และ webcam
- ประวัติผลวิเคราะห์ใน IndexedDB สูงสุด 20 รายการ พร้อมปุ่มล้างประวัติ

## สมาชิกในกลุ่ม
- นายบุญพัฒน์ กิตติชนม์ธวัช 6710301033
- นายธนฤทธิ์ คำวิเศษ 6710301024
- นายศิรวิทย์ รักแก้ว 6710301018
- นายสมเกียรติ เสนาพรม 6710301017

## เอกสารเพิ่มเติม
Browser UI ใช้ Jinja, CSS และ Vanilla JavaScript เท่าที่จำเป็น
การประมวลผลโมเดลทั้งหมดเกิดในเครื่องที่รัน Flask

## เริ่มใช้งาน

หากเปิดโปรเจกต์ใน VS Code ให้กด `F5` ได้ทันที VS Code จะเรียก configuration
`เปิด Unified Flask AI Lab` แล้วเตรียม environment และเปิดเว็บให้อัตโนมัติ

วิธีง่ายที่สุดคือดับเบิลคลิกไฟล์ใดไฟล์หนึ่ง ทั้งสองไฟล์เปิดเว็บเดียวกัน:

- `เปิด Image Classifier.bat`
- `เปิด Text Embedder.bat`

หรือใช้ PowerShell:

```powershell
.\run.ps1 setup
.\run.ps1 web
```

จากนั้นเปิด <http://127.0.0.1:5000>

## เอกสาร

- [GUIDE](docs/GUIDE.md) — ขั้นตอนติดตั้ง ใช้งาน ทดสอบ และแก้ปัญหา
- [DEVELOP](docs/DEVELOP.md) — สถาปัตยกรรมและเหตุผลในการ refactor
- [KNOWLEDGE](docs/KNOWLEDGE.md) — endpoints, ค่าคงที่ และแผนที่ไฟล์แบบย่อ

## โครงสร้างหลัก

```text
app.py                         Flask routes และ validation
services/image_service.py      Image Classifier ที่โหลดครั้งเดียว
services/text_service.py       Text Embedder และ similarity operations
services/camera_service.py     Webcam, overlay และ MJPEG stream
templates/index.html           หน้าเว็บ University Lab Tool แบบ Jinja
static/styles.css              responsive university lab theme
static/app.js                  tabs, fetch, localStorage และ IndexedDB history
models/                        EfficientNet-Lite0
text_enbedder/                 Universal Sentence Encoder model
tests/                         unit, integration, camera และ launcher tests
run.ps1                        short-path setup/run/test สำหรับ Windows
launcher.ps1                   ตัวเปิดเว็บร่วมของไฟล์ .bat เดิม
```

## ขอบเขตที่ควรรู้

- กล้องเป็น webcam ของคอมพิวเตอร์ที่รัน Flask ไม่ใช่กล้องของ browser client
- Image Classifier ทำนายหมวดหมู่ ImageNet ไม่ได้หา bounding box
- ฟีเจอร์อารมณ์เป็น heuristic สำหรับการสาธิต ไม่ใช่ sentiment classifier
- โมเดลข้อความชุดนี้แนะนำอินพุตภาษาอังกฤษ
