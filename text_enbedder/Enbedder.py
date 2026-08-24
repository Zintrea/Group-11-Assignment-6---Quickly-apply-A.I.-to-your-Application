import streamlit as st
from pathlib import Path

from mediapipe.tasks import python
from mediapipe.tasks.python import text

st.set_page_config(page_title="Text Embedding & Similarity", page_icon="🧩", layout="centered")

st.title("🧩 ระบบวิเคราะห์ข้อความด้วย AI")
st.write("แปลงข้อความเป็นเวกเตอร์ เปรียบเทียบความหมาย และวิเคราะห์อารมณ์")

MODEL_PATH = Path(__file__).absolute().parent / "universal_sentence_encoder.tflite"

@st.cache_resource
def load_model():
    if not MODEL_PATH.is_file():
        return None
    base_options = python.BaseOptions(model_asset_path=str(MODEL_PATH))
    options = text.TextEmbedderOptions(base_options=base_options)
    return text.TextEmbedder.create_from_options(options)

embedder = load_model()

if embedder is None:
    st.error(f"❌ ไม่พบไฟล์โมเดล `{MODEL_PATH.name}`")
    st.stop()

st.markdown("---")

# เพิ่มแท็บที่ 3 เข้าไปตรงนี้ครับ
tab1, tab2, tab3 = st.tabs(["🔤 1. แปลงข้อความเป็นตัวเลข", "⚖️ 2. เปรียบเทียบ 2 ประโยค", "🧠 3. แนวโน้มอารมณ์ (ทดลอง)"])

# ==========================================
# แท็บที่ 1: แปลงข้อความเป็น Vector (ฟีเจอร์เดิม)
# ==========================================
with tab1:
    st.header("ดึงค่า Vector จากข้อความ")
    user_input = st.text_area("📝 พิมพ์ข้อความที่นี่ (พิมพ์เสร็จอย่าลืมคลิกที่ว่าง 1 ครั้งก่อนกดปุ่ม):", "", key="text1")
    
    if st.button("🚀 สร้าง Embedding", key="btn1"):
        if user_input.strip():
            with st.spinner("กำลังประมวลผล..."):
                res = embedder.embed(user_input)
                emb = res.embeddings[0]
                vector = emb.float_embedding if hasattr(emb, 'float_embedding') else emb.embedding
                
                st.success("✅ ประมวลผลเสร็จสมบูรณ์!")
                st.info(f"**ผลรวมตัวเลข (เช็คการเปลี่ยนแปลง):** `{sum(vector):.5f}`")
                st.write(f"**ความยาว:** `{len(vector)}` มิติ")
                with st.expander("ดูค่าเวกเตอร์ทั้งหมด"):
                    st.write(vector)
        else:
            st.warning("⚠️ กรุณาพิมพ์ข้อความก่อนครับ")

# ==========================================
# แท็บที่ 2: เปรียบเทียบความคล้ายคลึง (ฟีเจอร์เดิม)
# ==========================================
with tab2:
    st.header("เปรียบเทียบความหมาย")
    st.write("ดูว่า 2 ประโยคนี้มีความหมายไปในทิศทางเดียวกันหรือไม่")
    
    col1, col2 = st.columns(2)
    with col1:
        text1 = st.text_area("ประโยคที่ 1:", "", key="text2_1")
    with col2:
        text2 = st.text_area("ประโยคที่ 2:", "", key="text2_2")
        
    if st.button("⚖️ คำนวณความเหมือน", key="btn2"):
        if text1.strip() and text2.strip():
            with st.spinner("กำลังเปรียบเทียบ..."):
                res1 = embedder.embed(text1)
                res2 = embedder.embed(text2)
                
                emb1 = res1.embeddings[0]
                emb2 = res2.embeddings[0]
                
                similarity = text.TextEmbedder.cosine_similarity(emb1, emb2)
                percent = similarity * 100
                
                st.markdown("### 📊 ผลลัพธ์ความคล้ายคลึง:")
                if percent > 80:
                    st.success(f"**{percent:.2f}%** (ความหมายไปในทางเดียวกันมาก!)")
                elif percent > 50:
                    st.info(f"**{percent:.2f}%** (มีความเกี่ยวข้องกันบ้าง)")
                else:
                    st.warning(f"**{percent:.2f}%** (ความหมายต่างกัน)")
                    
                st.progress(max(0.0, min(1.0, similarity)))
        else:
            st.warning("⚠️ กรุณาพิมพ์ข้อความให้ครบทั้ง 2 ช่องครับ")

# ==========================================
# แท็บที่ 3: วิเคราะห์อารมณ์ (ฟีเจอร์ใหม่ที่เพิ่มเข้ามา)
# ==========================================
with tab3:
    st.header("ประเมินแนวโน้มอารมณ์แบบ Similarity")
    st.write("ระบบเปรียบเทียบข้อความกับประโยคตัวอย่างเชิงบวกและลบ ฟีเจอร์นี้เป็น heuristic สำหรับการสาธิต ไม่ใช่โมเดลวิเคราะห์อารมณ์โดยตรง")

    user_sentiment = st.text_area("📝 พิมพ์ข้อความที่ต้องการวิเคราะห์อารมณ์:", "", key="text3")

    if st.button("🔍 วิเคราะห์อารมณ์", key="btn3"):
        if user_sentiment.strip():
            with st.spinner("กำลังวิเคราะห์..."):
                
                # 1. ประโยคมาตรฐาน
                pos_anchor = "เรื่องนี้ดีมาก มีความสุข ยอดเยี่ยม ประทับใจ รู้สึกดี สนุก"
                neg_anchor = "เรื่องนี้แย่มาก เศร้า โกรธ น่ากลัว เลวร้าย รู้สึกแย่ ท้อแท้"
                
                # 2. แปลงเป็น Vector
                input_emb = embedder.embed(user_sentiment).embeddings[0]
                pos_emb = embedder.embed(pos_anchor).embeddings[0]
                neg_emb = embedder.embed(neg_anchor).embeddings[0]
                
                # 3. เทียบความเหมือน
                sim_pos = text.TextEmbedder.cosine_similarity(input_emb, pos_emb)
                sim_neg = text.TextEmbedder.cosine_similarity(input_emb, neg_emb)
                
                # 4. แสดงผลลัพธ์
                st.markdown("### 📊 ผลการวิเคราะห์:")
                if sim_pos > sim_neg:
                    st.success("🟢 **แนวโน้มจากประโยคตัวอย่าง: เชิงบวก (Positive)**")
                else:
                    st.error("🔴 **แนวโน้มจากประโยคตัวอย่าง: เชิงลบ (Negative)**")
                    
                st.info(f"**คะแนนความคล้ายคลึง:**\n- ความเป็นเชิงบวก: `{sim_pos*100:.2f}%`\n- ความเป็นเชิงลบ: `{sim_neg*100:.2f}%`")
        else:
            st.warning("⚠️ กรุณาพิมพ์ข้อความก่อนครับ")
