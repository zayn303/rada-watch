"""
Idempotent seed script — safe to run multiple times. Uses upsert on natural keys.
"""
import asyncio
import os
import sys
from pathlib import Path

# allow running from repo root: python scripts/seed_test_data.py
sys.path.insert(0, str(Path(__file__).parent.parent))

from motor.motor_asyncio import AsyncIOMotorClient
from backend.config import settings

MPs = [
    {"mp_id": "mp_001", "name": "Іваненко Олексій Петрович", "faction": "Слуга народу", "district": "Київський округ №1"},
    {"mp_id": "mp_002", "name": "Коваленко Марія Іванівна", "faction": "Батьківщина", "district": "Львівський округ №3"},
    {"mp_id": "mp_003", "name": "Шевченко Дмитро Олегович", "faction": "Опозиційна платформа", "district": "Харківський округ №7"},
    {"mp_id": "mp_004", "name": "Бондаренко Олена Василівна", "faction": "Слуга народу", "district": "Одеський округ №2"},
    {"mp_id": "mp_005", "name": "Мельник Андрій Степанович", "faction": None, "district": "Дніпровський округ №5"},
]

BILLS = [
    {"bill_id": "bill_001", "title": "Про державний бюджет України на 2024 рік", "date": "2024-01-15", "full_text": "Верховна Рада України постановляє затвердити державний бюджет на 2024 рік у розмірі...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_001"},
    {"bill_id": "bill_002", "title": "Про освіту (внесення змін)", "date": "2024-02-10", "full_text": "Внести зміни до Закону України «Про освіту»: стаття 1 викладається у такій редакції...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_002"},
    {"bill_id": "bill_003", "title": "Про мобілізацію та воєнний стан", "date": "2024-03-05", "full_text": None, "text_url": "https://zakon.rada.gov.ua/laws/show/bill_003"},  # 50KB+ scenario
    {"bill_id": "bill_004", "title": "Про охорону здоров'я громадян", "date": "2024-03-20", "full_text": "Закон визначає правові, організаційні та економічні засади охорони здоров'я...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_004"},
    {"bill_id": "bill_005", "title": "Про боротьбу з корупцією", "date": "2024-04-01", "full_text": "Метою цього Закону є встановлення правових та організаційних засад...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_005"},
    {"bill_id": "bill_006", "title": "Про розвиток сільського господарства", "date": "2024-04-15", "full_text": "Закон спрямований на розвиток аграрного сектору економіки України...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_006"},
    {"bill_id": "bill_007", "title": "Про інфраструктуру транспорту", "date": "2024-05-10", "full_text": None, "text_url": "https://zakon.rada.gov.ua/laws/show/bill_007", "scrape_error": "ConnectionTimeout after 3 attempts"},
    {"bill_id": "bill_008", "title": "Про зовнішню політику України", "date": "2024-05-22", "full_text": "Україна будує відносини з іноземними державами на принципах...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_008"},
    {"bill_id": "bill_009", "title": "Про захист довкілля", "date": "2024-06-05", "full_text": "Закон встановлює правові основи охорони навколишнього природного середовища...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_009"},
    {"bill_id": "bill_010", "title": "Про соціальний захист населення", "date": "2024-06-18", "full_text": "Закон визначає основні засади соціального захисту громадян України...", "text_url": "https://zakon.rada.gov.ua/laws/show/bill_010"},
]

PROMISES = [
    {
        "promise_id": "promise_001",
        "mp_id": None,
        "party": "Слуга народу",
        "text": "Знизити рівень корупції в державних органах та запровадити електронне декларування для всіх посадовців",
        "source_url": "https://www.cvk.gov.ua/programs/sluha_narodu_2019.pdf",
        "source_date": "2019-06-01",
        "topic": "corruption",
    },
    {
        "promise_id": "promise_002",
        "mp_id": None,
        "party": "Батьківщина",
        "text": "Збільшити фінансування системи охорони здоров'я до 5% ВВП та запровадити безкоштовні ліки для пенсіонерів",
        "source_url": "https://www.cvk.gov.ua/programs/batkivshchyna_2019.pdf",
        "source_date": "2019-06-01",
        "topic": "health",
    },
]


def _make_votes() -> list[dict]:
    vote_choices = ["yes", "no", "abstain", "absent"]
    votes = []
    vid = 1
    for bill_idx, bill in enumerate(BILLS):
        for mp_idx, mp in enumerate(MPs):
            choice_idx = (bill_idx + mp_idx) % len(vote_choices)
            vote_choice = vote_choices[choice_idx]
            votes.append({
                "vote_id": f"vote_{vid:04d}",
                "bill_id": bill["bill_id"],
                "mp_id": mp["mp_id"],
                "mp_name": mp["name"],
                "faction": mp["faction"],
                "vote": vote_choice,
                "date": bill["date"],
            })
            vid += 1
    return votes  # 10 bills × 5 MPs = 50 votes


async def seed():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB]

    mp_count = 0
    for mp in MPs:
        await db["mps"].update_one({"mp_id": mp["mp_id"]}, {"$set": mp}, upsert=True)
        mp_count += 1

    bill_count = 0
    for bill in BILLS:
        await db["bills"].update_one({"bill_id": bill["bill_id"]}, {"$set": bill}, upsert=True)
        bill_count += 1

    votes = _make_votes()
    vote_count = 0
    for vote in votes:
        await db["votes"].update_one({"vote_id": vote["vote_id"]}, {"$set": vote}, upsert=True)
        vote_count += 1

    promise_count = 0
    for promise in PROMISES:
        await db["promises"].update_one({"promise_id": promise["promise_id"]}, {"$set": promise}, upsert=True)
        promise_count += 1

    client.close()
    print(f"Seeded: {mp_count} mps, {bill_count} bills, {vote_count} votes, {promise_count} promises")


if __name__ == "__main__":
    asyncio.run(seed())
