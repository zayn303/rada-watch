from fastapi import APIRouter, Query
from backend.db import get_db

router = APIRouter(prefix="/api")


@router.get("/bills")
async def list_bills(date: str = Query(None)):
    db = get_db()
    query = {}
    if date:
        query["date"] = date
    cursor = db["bills"].find(query, {"_id": 0}).sort("bill_id", 1)
    return await cursor.to_list(length=200)


@router.get("/bills/{bill_id}/faction-votes")
async def faction_votes(bill_id: str):
    db = get_db()

    bill = await db["bills"].find_one({"bill_id": bill_id}, {"_id": 0})

    pipeline = [
        {"$match": {"bill_id": bill_id}},
        {"$group": {
            "_id": {"faction": "$faction", "vote": "$vote"},
            "count": {"$sum": 1}
        }},
        {"$group": {
            "_id": "$_id.faction",
            "votes": {"$push": {"vote": "$_id.vote", "count": "$count"}}
        }},
        {"$sort": {"_id": 1}}
    ]

    cursor = db["votes"].aggregate(pipeline)
    raw = await cursor.to_list(length=100)

    factions = []
    for doc in raw:
        row = {
            "faction": doc["_id"] or "Не визначено",
            "yes": 0, "no": 0, "abstain": 0, "not_voting": 0, "absent": 0
        }
        for v in doc["votes"]:
            key = v["vote"] or "absent"
            if key in row:
                row[key] = v["count"]
        factions.append(row)

    factions.sort(key=lambda x: -(x["yes"] + x["no"] + x["abstain"] + x["not_voting"] + x["absent"]))

    return {
        "bill_id": bill_id,
        "title": bill.get("title") if bill else bill_id,
        "date": bill.get("date") if bill else None,
        "factions": factions,
    }


@router.get("/dates")
async def available_dates():
    db = get_db()
    dates = await db["votes"].distinct("date")
    return sorted(dates, reverse=True)
