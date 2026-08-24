import streamlit as st
import os
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import text

# ตั้งค่าหน้าเว็บ
st.set_page_config(page_title="Text Embedding App", page_icon="🧩", layout="centered")

st.title("🧩 แอปพลิเคชัน Text Embedding")
st.write("ระบบแปลงข้อความเป็นเวกเตอร์ตัวเลข (ฟีเจอร์พื้นฐาน)")

MODEL_PATH = "universal_sentence_encoder.tflite"

@st.cache_resource
def load_model():
    if not os.path.exists(MODEL_PATH):
        return None
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = text.TextEmbedderOptions(base_options=base_options)
    return text.TextEmbedder.create_from_options(options)

embedder = load_model()

if embedder is None:
    st.error(f"❌ ไม่พบไฟล์โมเดล `{MODEL_PATH}` ในโฟลเดอร์นี้")
    st.stop()

st.markdown("---")

# กล่องรับข้อความ (ลองใช้ประโยคแนว Rules Horror ดูเพื่อทดสอบความหมายที่ลึกซึ้งขึ้น)
user_input = st.text_area("📝 พิมพ์ข้อความที่ต้องการแปลง:", "ทดสอบระบบ")

if st.button("🚀 สร้าง Embedding"):
    if user_input.strip():
        with st.spinner("กำลังประมวลผล..."):
            
            # 1. ประมวลผลข้อความผ่านโมเดล
            result = embedder.embed(user_input)
            
            # 2. ดึงค่า Vector (รองรับ MediaPipe หลายเวอร์ชัน)
            emb_obj = result.embeddings[0]
            if hasattr(emb_obj, 'float_embedding'):
                vector = emb_obj.float_embedding
            else:
                vector = emb_obj.embedding
                
            st.success("✅ ประมวลผลเสร็จสมบูรณ์!")
            
            # 3. แสดงข้อความและผลรวมตัวเลข เพื่อเช็คว่าระบบอัปเดตข้อความใหม่หรือยัง
            st.info(f"**ข้อความที่คุณให้ประมวลผล:**\n\"{user_input}\"\n\n**ผลรวมของตัวเลขทั้งหมด:** `{sum(vector):.5f}`")
            
            # 4. แสดงผลลัพธ์เวกเตอร์
            st.write(f"**ความยาวของ Vector:** `{len(vector)}` มิติ")
            st.write("**ตัวอย่างค่าตัวเลข (5 มิติแรก):**")
            st.code(str(vector[:5]))
            
            with st.expander("ดูค่าเวกเตอร์ทั้งหมด"):
                st.write(vector)
    else:
        st.warning("⚠️ กรุณาพิมพ์ข้อความก่อนครับ")