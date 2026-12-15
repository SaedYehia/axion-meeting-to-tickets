import os
import json
from typing import List, Literal
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv

# 1. تحميل مفاتيح API من ملف .env
load_dotenv()

# 2. تعريف هيكل البيانات (Schema) لكل مهمة برمجية باستخدام Pydantic
class Ticket(BaseModel):
    title: str = Field(description="عنوان قصير وواضح للمهمة البرمجية")
    description: str = Field(description="وصف تقني مختصر يشرح المطلوب تنفيذه بناءً على الاجتماع")
    assignee: str = Field(description="اسم الشخص المسؤول عن المهمة، أو 'غير محدد' إذا لم يُذكر")
    priority: Literal["High", "Medium", "Low"] = Field(description="مستوى أولوية المهمة")
    deadline: str = Field(description="الموعد النهائي المذكور في الاجتماع، أو 'غير محدد'")

class MeetingExtraction(BaseModel):
    summary: str = Field(description="ملخص عام للاجتماع في جملة أو جملتين")
    tickets: List[Ticket] = Field(description="قائمة المهام البرمجية المستخرجة فقط")

def extract_tickets_from_transcript(transcript_text: str) -> MeetingExtraction:
    """
    ترسل النص المفرغ إلى Gemini API وتستخرج المهام بصيغة JSON منظمة.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("لم يتم العثور على GEMINI_API_KEY في ملف .env")

    client = genai.Client(api_key=api_key)

    system_instruction = (
        "أنت مدير مشاريع تقني خبير (Technical Project Manager) في شركة AXION AI. "
        "مهمتك تحليل نصوص اجتماعات الفرق البرمجية، وتجاهل التحيات والدردشة الجانبية، "
        "واستخراج المهام البرمجية القابلة للتنفيذ فقط بدقة عالية."
    )

    print("🧠 جاري تحليل النص واستخراج المهام البرمجية عبر Gemini ...")

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"استخرج المهام من نص الاجتماع التالي:\n\n{transcript_text}",
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=MeetingExtraction,
            temperature=0.1,  # تقليل العشوائية لضمان الالتزام الدقيق بالنص
        ),
    )

    # تحويل الرد النصي المنظم إلى كائن Pydantic جاهز للاستخدام
    return MeetingExtraction.model_validate_json(response.text)

if __name__ == "__main__":
    transcript_path = os.path.join("outputs", "transcript.txt")
    json_output_path = os.path.join("outputs", "tickets.json")

    if not os.path.exists(transcript_path):
        print(f"❌ ملف النص غير موجود: {transcript_path}. شغّل transcriber.py أولاً.")
    else:
        try:
            with open(transcript_path, "r", encoding="utf-8") as f:
                transcript_content = f.read()

            result = extract_tickets_from_transcript(transcript_content)

            print("\n✅ تم استخراج المهام بنجاح!\n")
            print(f"📌 ملخص الاجتماع: {result.summary}\n")
            print("📋 المهام المستخرجة:")
            print("-" * 50)
            for idx, ticket in enumerate(result.tickets, start=1):
                print(f"{idx}. [{ticket.priority}] {ticket.title}")
                print(f"   👤 المسؤول: {ticket.assignee} | ⏰ الموعد: {ticket.deadline}")
                print(f"   📝 الوصف: {ticket.description}\n")
            print("-" * 50)

            # حفظ المهام بصيغة JSON منظمة في مجلد outputs
            with open(json_output_path, "w", encoding="utf-8") as f:
                json.dump(result.model_dump(), f, ensure_ascii=False, indent=4)
            print(f"💾 تم حفظ ملف المهام المنظمة في: {json_output_path}")

        except Exception as e:
            print(f"\n❌ حدث خطأ أثناء استخراج المهام: {e}")