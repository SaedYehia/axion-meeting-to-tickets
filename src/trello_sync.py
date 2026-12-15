import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.trello.com/1"

def _get_auth_params() -> dict:
    api_key = os.getenv("TRELLO_API_KEY")
    token = os.getenv("TRELLO_TOKEN")
    if not api_key or not token:
        raise ValueError("يرجى التأكد من حفظ TRELLO_API_KEY و TRELLO_TOKEN في ملف .env")
    return {"key": api_key, "token": token}

def get_user_boards() -> list:
    """تجلب جميع لوحات Trello المفتوحة في حسابك."""
    url = f"{BASE_URL}/members/me/boards"
    params = {**_get_auth_params(), "filter": "open", "fields": "id,name,url"}
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    return response.json()

def get_first_list_id(board_id: str) -> str:
    """تجلب معرف أول قائمة (List) داخل اللوحة (مثل To Do)."""
    url = f"{BASE_URL}/boards/{board_id}/lists"
    params = {**_get_auth_params(), "filter": "open", "fields": "id,name"}
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    lists = response.json()
    if not lists:
        raise ValueError("لا توجد أي قائمة داخل هذه اللوحة. أنشئ قائمة 'To Do' أولاً.")
    return lists[0]["id"]

def push_tickets_to_trello(board_id: str, tickets: list) -> list:
    """تُنشئ بطاقة (Card) في Trello لكل مهمة مستخرجة وتُعيد روابط البطاقات."""
    list_id = get_first_list_id(board_id)
    url = f"{BASE_URL}/cards"
    created_cards = []

    priority_icons = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}

    for ticket in tickets:
        icon = priority_icons.get(ticket.priority, "⚪")
        card_name = f"{icon} [{ticket.priority}] {ticket.title}"
        card_desc = (
            f"**👤 المسؤول:** {ticket.assignee}\n"
            f"**⏰ الموعد النهائي:** {ticket.deadline}\n"
            f"**⚡ الأولوية:** {ticket.priority}\n\n"
            f"---\n"
            f"**📝 تفاصيل المهمة:**\n{ticket.description}\n\n"
            f"*تم الاستخراج آلياً بواسطة AXION AI Meeting-to-Tickets*"
        )

        params = {
            **_get_auth_params(),
            "idList": list_id,
            "name": card_name,
            "desc": card_desc,
        }
        response = requests.post(url, params=params, timeout=15)
        response.raise_for_status()
        created_cards.append(response.json())

    return created_cards