import streamlit as st
from pathlib import Path

from mediapipe.tasks import python
from mediapipe.tasks.python import text

st.set_page_config(page_title="AI Text Analyzer", page_icon="🧩", layout="centered")

st.title("🧩 ระบบวิเคราะห์ข้อความด้วย AI")
st.write("โมเดล `universal_sentence_encoder` (กรุณาใช้ **ภาษาอังกฤษ** ในการทดสอบ)")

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

tab1, tab2, tab3 = st.tabs(["🔤 1. แปลงข้อความเป็นตัวเลข", "⚖️ 2. เปรียบเทียบ 2 ประโยค", "🧠 3. แนวโน้มอารมณ์ (ทดลอง)"])

# ==========================================
# แท็บที่ 1: แปลงข้อความเป็น Vector
# ==========================================
with tab1:
    st.header("ดึงค่า Vector จากข้อความ")

    # ใช้ st.form เพื่อแก้ปัญหาพิมพ์แล้วข้อมูลไม่อัปเดต
    with st.form("form_tab1"):
        user_input = st.text_area(
            "📝 พิมพ์ข้อความภาษาอังกฤษที่นี่:",
            "Do not open the door after midnight.",
            key="text1",
        )
        submit1 = st.form_submit_button("🚀 สร้าง Embedding", key="btn1")

        if submit1:
            if user_input.strip():
                with st.spinner("กำลังประมวลผล..."):
                    res = embedder.embed(user_input)
                    emb = res.embeddings[0]
                    vector = emb.float_embedding if hasattr(emb, 'float_embedding') else emb.embedding

                    st.success("✅ ประมวลผลเสร็จสมบูรณ์!")
                    st.info(f"**ผลรวมตัวเลข (ถ้าข้อความเปลี่ยน เลขนี้ต้องเปลี่ยน):** `{sum(vector):.5f}`")
                    st.write(f"**ความยาว:** `{len(vector)}` มิติ")
                    with st.expander("ดูค่าเวกเตอร์ทั้งหมด"):
                        st.write(vector)
            else:
                st.warning("⚠️ กรุณาพิมพ์ข้อความก่อนครับ")

# ==========================================
# แท็บที่ 2: เปรียบเทียบความคล้ายคลึง
# ==========================================
with tab2:
    st.header("เปรียบเทียบความหมาย")

    with st.form("form_tab2"):
        col1, col2 = st.columns(2)
        with col1:
            text1 = st.text_area(
                "ประโยคที่ 1 (English):",
                "Do not talk to strangers.",
                key="text2_1",
            )
        with col2:
            text2 = st.text_area(
                "ประโยคที่ 2 (English):",
                "Never speak to people you don't know.",
                key="text2_2",
            )

        submit2 = st.form_submit_button("⚖️ คำนวณความเหมือน", key="btn2")

        if submit2:
            if text1.strip() and text2.strip():
                with st.spinner("กำลังเปรียบเทียบ..."):
                    res1 = embedder.embed(text1)
                    res2 = embedder.embed(text2)

                    emb1 = res1.embeddings[0]
                    emb2 = res2.embeddings[0]

                    similarity = text.TextEmbedder.cosine_similarity(emb1, emb2)
                    percent = similarity * 100

                    st.markdown("### 📊 ผลลัพธ์ความคล้ายคลึง:")
                    if percent > 90:
                        st.success(f"**{percent:.2f}%** (ความหมายเหมือนกันมาก!)")
                    elif percent > 50:
                        st.info(f"**{percent:.2f}%** (มีความเกี่ยวข้องกันบ้าง)")
                    else:
                        st.warning(f"**{percent:.2f}%** (ความหมายต่างกัน)")

                    st.progress(max(0.0, min(1.0, similarity)))
            else:
                st.warning("⚠️ กรุณาพิมพ์ข้อความให้ครบทั้ง 2 ช่องครับ")

# ==========================================
# แท็บที่ 3: วิเคราะห์อารมณ์
# ==========================================
with tab3:
    st.header("ประเมินแนวโน้มอารมณ์แบบ Similarity")
    st.write("ระบบเปรียบเทียบข้อความกับประโยคตัวอย่างเชิงบวกและลบ ฟีเจอร์นี้เป็น heuristic สำหรับการสาธิต ไม่ใช่โมเดลวิเคราะห์อารมณ์โดยตรง")

    with st.form("form_tab3"):
        user_sentiment = st.text_area(
            "📝 พิมพ์ข้อความภาษาอังกฤษ:",
            "I am very happy and excited today!",
            key="text3",
        )
        submit3 = st.form_submit_button("🔍 วิเคราะห์อารมณ์", key="btn3")

        if submit3:
            if user_sentiment.strip():
                with st.spinner("กำลังวิเคราะห์..."):

                    # 1. เปลี่ยนประโยคมาตรฐานเป็นภาษาอังกฤษให้ตรงกับที่โมเดลเข้าใจ
                    pos_anchor = "This is very good, happy, excellent, wonderful, positive, impressive, fun."
                    neg_anchor = "This is very bad, sad, angry, terrible, negative, scary, depressed, worst."

                    input_emb = embedder.embed(user_sentiment).embeddings[0]
                    pos_emb = embedder.embed(pos_anchor).embeddings[0]
                    neg_emb = embedder.embed(neg_anchor).embeddings[0]

                    sim_pos = text.TextEmbedder.cosine_similarity(input_emb, pos_emb)
                    sim_neg = text.TextEmbedder.cosine_similarity(input_emb, neg_emb)

                    st.markdown("### 📊 ผลการวิเคราะห์:")
                    if sim_pos > sim_neg:
                        st.success("🟢 **แนวโน้มจากประโยคตัวอย่าง: เชิงบวก (Positive)**")
                    else:
                        st.error("🔴 **แนวโน้มจากประโยคตัวอย่าง: เชิงลบ (Negative)**")

                    st.info(f"**คะแนนความคล้ายคลึง:**\n- ความเป็นเชิงบวก: `{sim_pos*100:.2f}%`\n- ความเป็นเชิงลบ: `{sim_neg*100:.2f}%`")
            else:
                st.warning("⚠️ กรุณาพิมพ์ข้อความก่อนครับ")
