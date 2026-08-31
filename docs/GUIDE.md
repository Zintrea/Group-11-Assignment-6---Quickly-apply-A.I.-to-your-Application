# คู่มือใช้งาน Unified Flask AI Lab

เอกสารนี้เป็นคู่มือปฏิบัติ สำหรับโครงสร้างระบบให้อ่าน [DEVELOP.md](DEVELOP.md)
และสำหรับค่าที่ต้องค้นหาเร็วให้อ่าน [KNOWLEDGE.md](KNOWLEDGE.md)

## ความต้องการ

- Windows และ PowerShell
- Python 3.10
- Webcam สำหรับโหมด realtime
- ไฟล์โมเดลสองไฟล์ที่รวมมากับ repository

## ติดตั้ง

เปิด PowerShell ที่โฟลเดอร์โปรเจกต์แล้วรัน:

```powershell
.\run.ps1 setup
```

ผลที่ผ่าน: คำสั่งจบโดยไม่มี `ERROR`, `Traceback` หรือ `Check failed`
สคริปต์จะสร้าง short drive ชั่วคราวเพื่อหลีกเลี่ยงปัญหา MediaPipe กับ path ภาษาไทย
และยกเลิก drive นั้นก่อนจบเสมอ

## เปิดเว็บ

### เปิดจาก VS Code ปุ่มเดียว

เปิดโฟลเดอร์โปรเจกต์ใน VS Code แล้วกด `F5` ระบบจะใช้รายการ
`เปิด Unified Flask AI Lab` จาก `.vscode/launch.json` เพื่อเตรียม environment,
เปิด Flask และเปิด browser ให้อัตโนมัติ หาก VS Code ขอ extension ให้ติดตั้ง
Microsoft PowerShell extension ก่อนหนึ่งครั้ง

### เปิดจากไฟล์หรือ PowerShell

ดับเบิลคลิก `เปิด Image Classifier.bat` หรือ `เปิด Text Embedder.bat`
ทั้งสองไฟล์เปิด Unified Flask AI Lab เดียวกันที่:

```text
http://127.0.0.1:5000
```

หากต้องการเปิดจาก PowerShell:

```powershell
.\run.ps1 web
```

ให้เปิดหน้าต่างนี้ค้างไว้ กด `Ctrl+C` เพื่อหยุด server

## ใช้กล้อง Realtime

1. อนุญาตให้ Windows ใช้ webcam
2. เปิดหน้าเว็บและดูส่วน “กล้อง Realtime”
3. ภาพจะแสดง label และคะแนนสามอันดับด้านบน
4. หากขึ้น `Unable to open webcam` ให้ปิด Teams, Zoom, Camera หรือโปรแกรมอื่นที่ใช้กล้อง แล้ว refresh

กล้องที่ใช้คือกล้องหมายเลข `0` ของเครื่องที่รัน Flask
หากเปิด stream ซ้ำพร้อมกัน ระบบจะแสดง `Camera is already in use`

## อัปโหลดภาพนิ่ง

1. เลือก JPG, JPEG หรือ PNG ขนาดไม่เกิน 10 MB
2. เลือกผลลัพธ์ 3, 5 หรือ 10 อันดับ
3. กด “วิเคราะห์รูปภาพ”
4. หน้าเว็บจะแสดงผลพร้อม preview และรายการคะแนนโดยไม่ต้อง reload

ระบบ decode เนื้อหาภาพจริงก่อน inference ไฟล์ที่เปลี่ยนแต่นามสกุลจะถูกปฏิเสธ

ผลการวิเคราะห์ภาพจะเก็บ preview ที่ย่อและบีบอัดไว้ใน IndexedDB ของ browser
เพื่อแสดงใน “ประวัติการใช้งาน” สูงสุด 20 รายการ ไฟล์ต้นฉบับยังถูกส่งให้ Flask
เฉพาะระหว่างการวิเคราะห์และไม่ถูกเก็บในโฟลเดอร์ uploads

เมนูที่เปิดล่าสุดและค่าฟอร์ม (Top-k, ข้อความ embedding, ข้อความเปรียบเทียบ
และข้อความ sentiment) จำไว้ใน localStorage ของ browser เครื่องนั้น

## เปรียบเทียบข้อความ

1. ใส่คำหรือประโยคภาษาอังกฤษสองข้อความ
2. กด “คำนวณความเหมือน”
3. อ่านค่า cosine similarity เป็นเปอร์เซ็นต์

ตัวอย่าง:

```text
ข้อความ 1: I like cats
ข้อความ 2: I love cats
```

คะแนนสูงหมายถึง embedding มีทิศทางใกล้กัน ไม่ได้ยืนยันว่าความหมายเหมือนกันทุกบริบท

## ดู embedding vector

เปิดเมนู “Embedding vector” ใส่ข้อความ แล้วกด “สร้างเวกเตอร์” ระบบจะแสดงจำนวนมิติ,
ผลรวมตัวเลข (checksum) และค่าเวกเตอร์เต็มในส่วนรายละเอียดที่เปิด/ปิดได้

## แนวโน้มอารมณ์

ใส่ข้อความภาษาอังกฤษแล้วกด “วิเคราะห์แนวโน้ม” ระบบจะเปรียบเทียบกับ
positive และ negative anchors แล้วเลือกคะแนนที่สูงกว่า ฟีเจอร์นี้เป็น heuristic
และไม่ควรใช้ตัดสินอารมณ์จริงในงานสำคัญ

## API และ CLI

ตรวจโมเดล:

```powershell
curl.exe http://127.0.0.1:5000/health
```

จำแนกภาพ:

```powershell
curl.exe -X POST -F "image=@samples/test.jpg" -F "max_results=3" http://127.0.0.1:5000/classify
```

Embedding และเครื่องมือข้อความสำหรับหน้าเว็บ:

```powershell
curl.exe -X POST -F "text=I like cats" http://127.0.0.1:5000/embed
curl.exe -X POST -F "first_text=cat" -F "second_text=kitten" http://127.0.0.1:5000/api/compare
curl.exe -X POST -F "sentiment_text=I am happy" http://127.0.0.1:5000/api/sentiment
```

รัน CLI demo:

```powershell
.\run.ps1 cli
```

## ทดสอบ

```powershell
.\run.ps1 test
```

ผลที่ผ่านต้องลงท้ายด้วย `OK` การแจ้งเตือน TensorFlow Lite/XNNPACK เป็นข้อมูลปกติ
ตราบใดที่ไม่มี `FAILED`, `Traceback`, `F0000` หรือ `Check failed`
