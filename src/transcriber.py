import os
from groq import Groq
from dotenv import load_dotenv

# 1. تحميل مفاتيح API من ملف .env
load_dotenv()

def transcribe_audio(audio_file_path: str) -> str:
    """
    تأخذ مسار الملف الصوتي وترسله إلى Groq Whisper API
    لتفريغه إلى نص مكتوب بدقة عالية.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("لم يتم العثور على GROQ_API_KEY في ملف .env")

    # إنشاء عميل الاتصال بـ Groq
    client = Groq(api_key=api_key)

    print(f"⏳ جاري تفريغ الملف الصوتي: {audio_file_path} ...")

    # فتح الملف الصوتي وإرساله للنموذج
    with open(audio_file_path, "rb") as audio_file:
        transcription = client.audio.transcriptions.create(
            file=(os.path.basename(audio_file_path), audio_file.read()),
            model="whisper-large-v3",
            # توجيه بسيط يساعد النموذج على كتابة المصطلحات التقنية بالإنجليزية بشكل صحيح
            prompt="اجتماع فريق برمجي باللغة العربية مع مصطلحات تقنية مثل Daily Standup, Bug, Authentication API, High Priority, Dashboard, Backend, Medium, Documentation, Endpoints, GitHub, Low Priority.",
            response_format="text"
        )

    return transcription

if __name__ == "__main__":
    # تحديد مسار ملف الاختبار ومسار حفظ النتيجة
    sample_path = os.path.join("samples", "test_meeting.m4a")
    output_path = os.path.join("outputs", "transcript.txt")

    if not os.path.exists(sample_path):
        print(f"❌ الملف غير موجود في المسار: {sample_path}")
    else:
        try:
            # تشغيل دالة التفريغ
            text_result = transcribe_audio(sample_path)
            
            print("\n✅ تم تفريغ الصوت بنجاح! النص المستخرج:\n")
            print("-" * 50)
            print(text_result)
            print("-" * 50)

            # حفظ النص في مجلد outputs لاستخدامه في المرحلة القادمة
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(text_result)
            print(f"\n💾 تم حفظ النص في: {output_path}")

        except Exception as e:
            print(f"\n❌ حدث خطأ أثناء التفريغ: {e}")