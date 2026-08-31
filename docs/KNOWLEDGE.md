# Unified Flask AI Lab — Quick Reference

คู่มือใช้งานอยู่ที่ [GUIDE.md](GUIDE.md) และรายละเอียดสถาปัตยกรรมอยู่ที่
[DEVELOP.md](DEVELOP.md)

## คำสั่ง

| งาน | คำสั่ง |
|---|---|
| ติดตั้ง | `.\run.ps1 setup` |
| เปิดเว็บ | `.\run.ps1 web` |
| CLI ภาพตัวอย่าง | `.\run.ps1 cli` |
| ทดสอบ | `.\run.ps1 test` |

## Endpoints

| Method | Path | ผลลัพธ์ |
|---|---|---|
| GET | `/` | หน้าเว็บรวม HTML |
| GET | `/video-feed` | MJPEG webcam stream |
| POST | `/image` | ผลจำแนกภาพใน HTML |
| POST | `/compare` | cosine similarity ใน HTML |
| POST | `/sentiment` | sentiment heuristic ใน HTML |
| POST | `/embed` | embedding vector, dimension และ checksum แบบ JSON |
| POST | `/api/compare` | cosine similarity แบบ JSON สำหรับ browser |
| POST | `/api/sentiment` | sentiment heuristic แบบ JSON สำหรับ browser |
| GET | `/health` | สถานะไฟล์โมเดลทั้งสองแบบ JSON |
| POST | `/classify` | Image Classifier JSON API เดิม |

## ค่าคงที่

| ค่า | ตำแหน่ง | รายละเอียด |
|---|---|---|
| `MAX_UPLOAD_BYTES` | `app.py` | 10 MB |
| `MIN_RESULTS` | `services/image_service.py` | 1 |
| `MAX_RESULTS` | `services/image_service.py` | 10 |
| Camera index | `services/camera_service.py` | 0 |
| Realtime results | `services/camera_service.py` | Top 3 |
| Flask port | `app.py` | 5000 |

## โมเดล

| งาน | ไฟล์ |
|---|---|
| Image classification | `models/efficientnet_lite0.tflite` |
| Text embedding | `text_enbedder/universal_sentence_encoder.tflite` |

## Service API

| Symbol | หน้าที่ |
|---|---|
| `get_image_service()` | singleton ImageClassifierService |
| `classify_path()` | จำแนกไฟล์ local |
| `classify_frame()` | จำแนก OpenCV BGR frame |
| `get_text_service()` | singleton TextEmbedderService |
| `compare()` | cosine similarity ของสองข้อความ |
| `sentiment()` | similarity กับสอง anchors |
| `embed()` | float embedding vector ของข้อความ |
| `CameraStream.generate()` | MJPEG frame generator |

## Browser state

| พื้นที่ | ข้อมูล | ขอบเขต |
|---|---|---|
| `localStorage` | panel ล่าสุด, Top-k และค่าข้อความในฟอร์ม | ต่อ browser profile |
| `IndexedDB` store `analyses` | preview ภาพและผลวิเคราะห์ภาพ/ข้อความ | สูงสุด 20 รายการ |

## HTTP errors

| Status | สาเหตุหลัก |
|---|---|
| 400 | field ว่าง, นามสกุลผิด, decode ไม่ได้, ค่า Top-k ผิด |
| 413 | request เกิน 10 MB |
| 500 | model หรือ inference error ภายใน |
| 503 | `/health` พบว่าไฟล์โมเดลไม่ครบ |

## Checklist

1. มีโมเดลทั้งสองไฟล์
2. ใช้ `run.ps1` เพื่อหลีกเลี่ยง path ภาษาไทย
3. ไม่มีโปรแกรมอื่นใช้พอร์ต 5000
4. ปิดโปรแกรมอื่นที่จับ webcam
5. รัน `.\run.ps1 test` และต้องได้ `OK`
