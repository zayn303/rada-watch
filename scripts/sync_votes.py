"""
Sync MP votes for a given date from Rada OGD datasets.

Usage:
    python scripts/sync_votes.py [YYYY-MM-DD]   # default: yesterday

Data sources (all require User-Agent: OpenData):
    MPs:         /ogd/mps/skl9/mps09-data.json
    Fractions:   /ogd/mps/skl9/mps-data.json
    Agenda:      /ogd/zal/ppz/skl9/plenary_agenda-skl9.json
    Named votes: /ogd/zal/ppz/skl9/plenary_result_by_name-skl9.csv  (330MB, streamed)
    Vote totals: /ogd/zal/ppz/skl9/plenary_result_event-skl9.csv
"""
import asyncio
import csv
import io
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import httpx
from motor.motor_asyncio import AsyncIOMotorClient
from backend.config import settings

OGD_BASE = "https://data.rada.gov.ua"
HEADERS = {"User-Agent": "OpenData"}

RESULT_MAP = {
    "1": "yes",
    "2": "no",
    "3": "abstain",
    "4": "not_voting",
    "0": "absent",
}


async def fetch_json(client: httpx.AsyncClient, path: str) -> list | dict:
    resp = await client.get(f"{OGD_BASE}{path}", headers=HEADERS)
    resp.raise_for_status()
    return resp.json()


async def load_mps(client: httpx.AsyncClient) -> dict[str, dict]:
    print("Loading MPs...", end=" ", flush=True)
    data = await fetch_json(client, "/ogd/mps/skl9/mps09-data.json")
    mp_map = {str(mp["id"]): mp for mp in data}
    print(f"{len(mp_map)} MPs loaded")
    return mp_map


async def load_fractions(client: httpx.AsyncClient) -> dict[str, str]:
    print("Loading fractions...", end=" ", flush=True)
    data = await fetch_json(client, "/ogd/mps/skl9/mps-data.json")
    fr_map = {
        str(f["id"]): f["name"]
        for f in data.get("fr_associations", [])
        if f.get("is_fr") in (1, 31)
    }
    print(f"{len(fr_map)} fractions loaded")
    return fr_map


async def load_agenda(client: httpx.AsyncClient, date_str: str) -> dict[str, str]:
    print("Loading agenda...", end=" ", flush=True)
    data = await fetch_json(client, "/ogd/zal/ppz/skl9/plenary_agenda-skl9.json")
    agenda = {
        str(item["id_question"]): item.get("name_question", "")
        for item in data
        if item.get("date_agenda") == date_str
    }
    print(f"{len(agenda)} agenda items for {date_str}")
    return agenda


async def stream_named_votes(client: httpx.AsyncClient, date_str: str) -> list[dict]:
    url = f"{OGD_BASE}/ogd/zal/ppz/skl9/plenary_result_by_name-skl9.csv"
    print(f"Streaming named votes CSV (330MB), filtering {date_str}...", flush=True)

    rows = []
    header = None
    buffer = b""

    async with client.stream("GET", url, headers=HEADERS) as resp:
        resp.raise_for_status()
        async for chunk in resp.aiter_bytes(chunk_size=65536):
            buffer += chunk
            lines = buffer.split(b"\n")
            buffer = lines[-1]
            for line in lines[:-1]:
                decoded = line.decode("utf-8", errors="replace").strip()
                if not decoded:
                    continue
                if header is None:
                    header = next(csv.reader([decoded]))
                    continue
                row = next(csv.reader([decoded]))
                if row and row[0] == date_str:
                    rows.append(dict(zip(header, row)))

    print(f"  -> {len(rows)} vote rows for {date_str}")
    return rows


async def stream_vote_events(client: httpx.AsyncClient, date_str: str) -> dict[str, dict]:
    url = f"{OGD_BASE}/ogd/zal/ppz/skl9/plenary_result_event-skl9.csv"
    print("Streaming vote event totals...", end=" ", flush=True)

    events = {}
    header = None
    buffer = b""

    async with client.stream("GET", url, headers=HEADERS) as resp:
        resp.raise_for_status()
        async for chunk in resp.aiter_bytes(chunk_size=65536):
            buffer += chunk
            lines = buffer.split(b"\n")
            buffer = lines[-1]
            for line in lines[:-1]:
                decoded = line.decode("utf-8", errors="replace").strip()
                if not decoded:
                    continue
                if header is None:
                    header = next(csv.reader([decoded]))
                    continue
                row = next(csv.reader([decoded]))
                if row and row[0] == date_str:
                    d = dict(zip(header, row))
                    events[d["id_event"]] = d

    print(f"{len(events)} events")
    return events


async def sync(target_date: date):
    date_str = target_date.strftime("%Y-%m-%d")
    print(f"\nSyncing votes for {date_str}")
    print("=" * 50)

    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB]

    async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as http:
        mp_map, fr_map, agenda = await asyncio.gather(
            load_mps(http),
            load_fractions(http),
            load_agenda(http, date_str),
        )
        named_votes, event_totals = await asyncio.gather(
            stream_named_votes(http, date_str),
            stream_vote_events(http, date_str),
        )

    if not named_votes:
        print(f"No votes found for {date_str} — parliament may not have sat.")
        client.close()
        return

    # Upsert bills from agenda
    bill_count = 0
    for q_id, q_name in agenda.items():
        await db["bills"].update_one(
            {"bill_id": q_id},
            {"$set": {"bill_id": q_id, "title": q_name, "date": date_str}},
            upsert=True,
        )
        bill_count += 1

    # Upsert votes
    vote_count = 0
    for row in named_votes:
        mp_id = row.get("id_mp", "")
        event_id = row.get("id_event", "")
        q_id = row.get("id_question", "")
        fr_id = row.get("id_fraction", "")
        result_code = row.get("result", "")

        mp = mp_map.get(mp_id, {})
        vote_doc = {
            "vote_id": f"{event_id}_{mp_id}",
            "bill_id": q_id,
            "mp_id": mp_id,
            "mp_name": mp.get("full_name"),
            "faction": fr_map.get(fr_id),
            "vote": RESULT_MAP.get(result_code, "absent"),
            "date": date_str,
            "event_id": event_id,
            "district": mp.get("district_text"),
        }

        # attach totals if available
        ev = event_totals.get(event_id, {})
        if ev:
            vote_doc["event_totals"] = {
                "for": ev.get("for"),
                "against": ev.get("against"),
                "abstain": ev.get("abstain"),
                "not_voting": ev.get("not_voting"),
                "absent": ev.get("absent"),
                "passed": ev.get("voting_result") == "1",
            }

        await db["votes"].update_one(
            {"vote_id": vote_doc["vote_id"]},
            {"$set": vote_doc},
            upsert=True,
        )
        vote_count += 1

    client.close()
    print(f"\nDone: {bill_count} bills, {vote_count} votes upserted for {date_str}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target = date.fromisoformat(sys.argv[1])
    else:
        target = date.today() - timedelta(days=1)

    asyncio.run(sync(target))
