import streamlit as st
import os
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import text

st.set_page_config(page_title="MediaPipe Text Embedding", page_icon="🧩", layout="centered")

st.title("🧩 แอปพลิเคชัน Text Embedding")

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
    st.error(f"❌ ไม่พบไฟล์โมเดล `{MODEL_PATH}`")
    st.stop()

# --- สร้าง Tabs ---
tab1, tab2 = st.tabs(["🔤 1. แปลงข้อความ", "⚖️ 2. เปรียบเทียบความเหมือน"])

# ฟังก์ชันดึงค่า Vector อัตโนมัติ
def get_vector(text_input):
    result = embedder.embed(text_input)
    emb_obj = result.embeddings[0]
    if hasattr(emb_obj, 'float_embedding'):
        return emb_obj.float_embedding
    elif hasattr(emb_obj, 'embedding'):
        return emb_obj.embedding
    return None

# ======= TAB 1: แปลงข้อความ =======
with tab1:
    st.header("🔤 แปลงข้อความเป็นเวกเตอร์")
    user_input = st.text_area("📝 พิมพ์ข้อความที่ต้องการแปลง:", "ทดสอบการสร้างระบบ AI")

    if st.button("🚀 สร้าง Embedding", key="btn_tab1"):
        if user_input.strip():
            with st.spinner("กำลังประมวลผล..."):
                vector = get_vector(user_input)
                if vector:
                    st.success("✅ ประมวลผลเสร็จสมบูรณ์!")
                    
                    # เพิ่มผลรวมเวกเตอร์ เพื่อให้เห็นความเปลี่ยนแปลงชัดเจน
                    st.info(f"**ข้อความที่ระบบประมวลผล:** '{user_input}'\n\n**ผลรวมค่าเวกเตอร์ทั้งหมด:** `{sum(vector):.5f}` (ถ้าข้อความต่างกัน เลขนี้ต้องเปลี่ยน)")
                    
                    st.write(f"**ความยาวของ Vector:** `{len(vector)}` มิติ")
                    st.write("**ตัวอย่างค่าตัวเลข (5 มิติแรก):**")
                    st.code(str(vector[:5]))
                    
                    with st.expander("ดูค่าเวกเตอร์ทั้งหมด"):
                        st.write(vector)
        else:
            st.warning("⚠️ กรุณาพิมพ์ข้อความก่อนครับ")

