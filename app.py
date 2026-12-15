import os
import json
import tempfile
import streamlit as st
from src.transcriber import transcribe_audio
from src.extractor import extract_tickets_from_transcript
from src.trello_sync import get_user_boards, push_tickets_to_trello

st.set_page_config(
    page_title="AXION AI | Meeting-to-Tickets",
    page_icon="🎯",
    layout="wide"
)

# تحسين اتجاه النصوص العربية RTL في الواجهة
st.markdown("""
<style>
    .stTextArea textarea, .stMarkdown, .stAlert {
        direction: rtl;
        text-align: right;
    }
</style>
""", unsafe_allow_html=True)

st.title("🎯 AI Meeting-to-Tickets")
st.caption("Powered by **AXION AI** — حوّل تسجيلات اجتماعاتك إلى مهام برمجية منظمة خلال ثوانٍ")
st.divider()

with st.sidebar:
    st.header("🎙️ مصدر الاجتماع")
    input_mode = st.radio(
        "اختر طريقة إدخال الصوت:",
        ["رفع ملف صوتي جديد", "استخدام عينة الاختبار (test_meeting.m4a)"]
    )
    st.info("الصيغ المدعومة: MP3, M4A, WAV, OGG, WEBM")

audio_path = None
temp_file_created = False

if input_mode == "رفع ملف صوتي جديد":
    uploaded_file = st.file_uploader(
        "ارفع تسجيل الاجتماع الصوتي هنا:",
        type=["mp3", "m4a", "wav", "ogg", "webm"]
    )
    if uploaded_file is not None:
        st.audio(uploaded_file)
        suffix = os.path.splitext(uploaded_file.name)[1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded_file.read())
            audio_path = tmp.name
            temp_file_created = True
else:
    sample_file = os.path.join("samples", "test_meeting.m4a")
    if os.path.exists(sample_file):
        st.success("✅ تم تحميل عينة الاختبار الجاهزة")
        st.audio(sample_file)
        audio_path = sample_file
    else:
        st.warning("⚠️ ملف العينة samples/test_meeting.m4a غير موجود.")

if audio_path:
    if st.button("🚀 تحليل الاجتماع واستخراج المهام", type="primary", use_container_width=True):
        try:
            with st.status("جاري معالجة الاجتماع...", expanded=True) as status:
                st.write("🎧 جاري تفريغ الصوت إلى نص عبر Groq Whisper...")
                transcript = transcribe_audio(audio_path)

                st.write("🧠 جاري تحليل النص واستخراج المهام عبر Gemini...")
                extraction = extract_tickets_from_transcript(transcript)

                st.session_state["transcript"] = transcript
                st.session_state["extraction"] = extraction
                status.update(label="✅ اكتملت المعالجة بنجاح!", state="complete", expanded=False)

        except Exception as e:
            st.error(f"❌ حدث خطأ أثناء المعالجة: {e}")
        finally:
            if temp_file_created and os.path.exists(audio_path):
                os.remove(audio_path)

# عرض النتائج المحفوظة في الجلسة
if "extraction" in st.session_state:
    transcript = st.session_state["transcript"]
    extraction = st.session_state["extraction"]

    col1, col2 = st.columns([1, 1.3], gap="large")

    with col1:
        st.subheader("📝 النص المفرغ للاجتماع")
        st.text_area("Transcript", value=transcript, height=380, label_visibility="collapsed")

    with col2:
        st.subheader("📋 المهام البرمجية المستخرجة")
        st.info(f"**ملخص الاجتماع:** {extraction.summary}")

        priority_colors = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}

        for idx, ticket in enumerate(extraction.tickets, start=1):
            badge = priority_colors.get(ticket.priority, "⚪")
            with st.container(border=True):
                st.markdown(f"#### {idx}. {ticket.title}")
                st.markdown(f"{badge} **الأولوية:** `{ticket.priority}` &nbsp;|&nbsp; 👤 **المسؤول:** `{ticket.assignee}` &nbsp;|&nbsp; ⏰ **الموعد:** `{ticket.deadline}`")
                st.write(ticket.description)

        st.divider()
        st.subheader("📌 المزامنة مع Trello")

        try:
            boards = get_user_boards()
            if boards:
                board_options = {b["name"]: b["id"] for b in boards}
                selected_board_name = st.selectbox("اختر لوحة Trello المستهدفة:", list(board_options.keys()))

                if st.button("📤 إرسال جميع المهام إلى Trello الآن", type="primary", use_container_width=True):
                    with st.spinner("جاري إنشاء البطاقات في Trello..."):
                        cards = push_tickets_to_trello(board_options[selected_board_name], extraction.tickets)
                    st.success(f"🎉 تم إنشاء {len(cards)} بطاقات بنجاح في لوحة '{selected_board_name}'!")
                    for c in cards:
                        st.markdown(f"- 🔗 [{c['name']}]({c['url']})")
            else:
                st.warning("لم يتم العثور على لوحات مفتوحة في حسابك على Trello.")
        except Exception as e:
            st.error(f"⚠️ تعذر الاتصال بـ Trello: {e}")

        st.divider()
        json_data = json.dumps(extraction.model_dump(), ensure_ascii=False, indent=4)
        st.download_button(
            label="💾 تحميل المهام بصيغة JSON",
            data=json_data,
            file_name="axion_tickets.json",
            mime="application/json",
            use_container_width=True
        )