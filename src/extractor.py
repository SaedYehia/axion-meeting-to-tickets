import os
import json
import time
from typing import List, Literal
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from groq import Groq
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


def _extract_with_groq(transcript: str) -> dict:
    """مزود احتياطي فائق السرعة عبر Groq في حال ازدحام خوادم Google Gemini."""
    groq_key = os.getenv("GROQ_API_KEY")
    if not groq_key:
        raise ValueError("مفتاح GROQ_API_KEY غير موجود.")

    client = Groq(api_key=groq_key)
    system_prompt = (
        "أنت مدير مشاريع تقني خبير. حلل نص الاجتماع وأعد النتيجة بصيغة JSON فقط "
        "مطابقة تماماً للمخطط التالي بدون أي نص إضافي:\n"
        '{"summary": "ملخص تنفيذي موجز", "tickets": [{"title": "عنوان المهمة", '
        '"description": "وصف المهمة", "assignee": "المسؤول أو غير محدد", '
        '"priority": "عالية أو متوسطة أو منخفضة", "category": "التصنيف"}]}'
    )

    chat_completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"نص الاجتماع:\n{transcript}"},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    raw_data = json.loads(chat_completion.choices[0].message.content)
    validated = MeetingExtraction(**raw_data)
    return validated.model_dump()


def extract_tickets_from_transcript(transcript: str) -> dict:
    """
    تحليل نص الاجتماع واستخراج المهام بصيغة JSON منظمة باستخدام Gemini API
    مع التحويل التلقائي الفوري إلى Groq API عند ازدحام خوادم Google (503).
    """
    gemini_key = os.getenv("GEMINI_API_KEY")
    prompt = f"""
    أنت مدير مشاريع تقني خبير. حلل نص الاجتماع التالي واستخرج منه ملخصاً تنفيذياً
    وقائمة بجميع المهام البرمجية والتنظيمية القابلة للتنفيذ.
    التزم باللغة العربية الفصحى الواضحة، واجعل عناوين المهام دقيقة ومباشرة.

    نص الاجتماع:
    {transcript}
    """

    if gemini_key:
        client = genai.Client(api_key=gemini_key)
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=MeetingExtraction,
                        temperature=0.2,
                    ),
                )
                return json.loads(response.text)
            except Exception as e:
                error_msg = str(e)
                is_transient = any(
                    code in error_msg
                    for code in ["503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "500", "INTERNAL", "404"]
                )
                if is_transient and attempt == 0:
                    time.sleep(1.5)
                    continue
                if is_transient:
                    break
                raise RuntimeError(f"خطأ في تحليل البيانات عبر Gemini: {error_msg}") from e

    # التحويل التلقائي إلى Groq عند ازدحام Gemini لضمان استمرارية الخدمة 100%
    try:
        return _extract_with_groq(transcript)
    except Exception as groq_err:
        raise RuntimeError(f"فشل التحليل عبر المزود الأساسي والاحتياطي: {groq_err}") from groq_err