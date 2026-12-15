import os
import json
import time
from typing import List, Literal
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()


class Ticket(BaseModel):
    title: str = Field(description="عنوان مختصر وواضح للمهمة البرمجية أو التنظيمية")
    description: str = Field(description="وصف تفصيلي للمطلوب تنفيذه وسياق المهمة من الاجتماع")
    assignee: str = Field(description="اسم الشخص المسؤول عن المهمة، أو 'غير محدد' إذا لم يُذكر")
    priority: Literal["عالية", "متوسطة", "منخفضة"] = Field(description="أولوية تنفيذ المهمة")
    category: str = Field(description="تصنيف المهمة مثل: برمجة، تصميم، اختبار، إدارة")


class MeetingExtraction(BaseModel):
    summary: str = Field(description="ملخص تنفيذي موجز لأهم ما دار في الاجتماع")
    tickets: List[Ticket] = Field(description="قائمة المهام القابلة للتنفيذ المستخرجة من الاجتماع")


def extract_tickets_from_transcript(transcript: str) -> dict:
    """
    تحليل نص الاجتماع واستخراج المهام بصيغة JSON منظمة باستخدام Gemini API
    مع ميزة إعادة المحاولة التلقائية عند حدوث ضغط مؤقت على الخوادم (503).
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("مفتاح GEMINI_API_KEY غير موجود في ملف .env أو إعدادات Secrets.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
    أنت مدير مشاريع تقني خبير. حلل نص الاجتماع التالي واستخرج منه ملخصاً تنفيذياً
    وقائمة بجميع المهام البرمجية والتنظيمية القابلة للتنفيذ.
    التزم باللغة العربية الفصحى الواضحة، واجعل عناوين المهام دقيقة ومباشرة.

    نص الاجتماع:
    {transcript}
    """

    # قائمة النماذج بالترتيب: الأساسي أولاً، ثم الاحتياطي في حال استمرار الضغط
    models_sequence = [
        "gemini-2.5-flash",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
    ]

    last_error = None

    for attempt, model_name in enumerate(models_sequence, start=1):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=MeetingExtraction,
                    temperature=0.2,
                ),
            )
            return json.loads(response.text)

        except Exception as e:
            last_error = e
            error_msg = str(e)
            # إعادة المحاولة فقط في حالات الضغط المؤقت أو انقطاع الاستجابة
            is_transient = any(
                code in error_msg
                for code in ["503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "500", "INTERNAL"]
            )
            if is_transient and attempt < len(models_sequence):
                time.sleep(2 * attempt)
                continue
            raise RuntimeError(f"فشل استخراج المهام بعد {attempt} محاولات: {error_msg}") from e

    raise RuntimeError(f"فشل استخراج المهام: {last_error}")