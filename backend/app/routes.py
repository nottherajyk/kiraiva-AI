import json
from datetime import date, datetime, timedelta

from fastapi import APIRouter, HTTPException, Request

from .database import connect
from .extractor import extract
from .models import CommitNote, ConfirmOrder, EditNote, ExtractNote, PromiseGroup, PromisePatch, Reason, RestockPatch, Timeframe
from .seed import insert_note, prune_restock, reset, store_intents, sync_actions

router = APIRouter(prefix="/api/v1")
COMPLETED = {"fulfilled", "cancelled"}


def get_row(db, table: str, record_id: int):
    row = db.execute(f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


def note_view(db, row) -> dict:
    note = dict(row)
    note["intents"] = json.loads(note["intents"])
    actions = []
    for demand in db.execute(
        """SELECT d.*, s.product_name, s.reason FROM demand_entries d
           JOIN shelf_items s ON s.id = d.shelf_id WHERE d.note_id = ?""",
        (note["id"],),
    ):
        actions.append({"type": "unmet_demand", **dict(demand)})
    for promise in db.execute("SELECT * FROM promises WHERE note_id = ?", (note["id"],)):
        actions.append({"type": "customer_promise", **dict(promise)})
    note["actions"] = sorted(actions, key=lambda action: action["position"])
    return note


def priority(count: int) -> str:
    if count >= 5:
        return "high"
    if count >= 3:
        return "medium"
    return "low" if count else "resolved"


def shelf_view(db, today: date, search="", reason=None, timeframe="all") -> list[dict]:
    start = {
        "today": today, "week": today - timedelta(days=6), "month": today - timedelta(days=29),
    }.get(timeframe)
    shelf = []
    for row in db.execute(
        """SELECT s.*, r.id AS restock_id FROM shelf_items s LEFT JOIN restock r ON r.shelf_id = s.id
           WHERE (? IS NULL OR s.reason = ?)""",
        (reason, reason),
    ):
        if search.casefold() not in row["product_name"].casefold():
            continue
        entries = db.execute(
            "SELECT * FROM demand_entries WHERE shelf_id = ? ORDER BY occurred_on DESC, id DESC", (row["id"],),
        ).fetchall()
        shown = [
            entry for entry in entries
            if start is None or start <= date.fromisoformat(entry["occurred_on"]) <= today
        ]
        if not shown:
            continue
        active = [entry for entry in entries if entry["cycle"] == row["active_cycle"]]
        active_ids = {entry["id"] for entry in active}
        current = [entry for entry in shown if entry["id"] in active_ids]
        count = sum(entry["customer_count"] for entry in current)
        quantities = {}
        substitutes = []
        missed = []
        for entry in current:
            if entry["requested_quantity"] is not None:
                unit = entry["requested_unit"]
                quantities[unit] = quantities.get(unit, 0) + entry["requested_quantity"]
            if entry["substitute_accepted"]:
                substitutes.append(entry["substitute_accepted"])
            if entry["missed_count"] is not None:
                missed.append(entry["missed_count"])
        shelf.append({
            **dict(row),
            "customer_count": count,
            "active_customer_count": sum(entry["customer_count"] for entry in active),
            "historical_customer_count": sum(entry["customer_count"] for entry in entries),
            "requested_quantities": [{"quantity": value, "unit": unit} for unit, value in quantities.items()],
            "substitutes": list(dict.fromkeys(substitutes)),
            "missed_count": sum(missed) if missed else None,
            "priority": priority(count),
            "last_requested_on": shown[0]["occurred_on"],
        })
    return sorted(shelf, key=lambda item: (-item["customer_count"], -item["historical_customer_count"], item["product_name"]))


def promise_group(promise, today: date) -> PromiseGroup:
    if promise["status"] in COMPLETED:
        return "completed"
    due = promise["due_date"]
    if due == today.isoformat():
        return "due_today"
    if due and due < today.isoformat():
        return "overdue"
    return "upcoming"


def promises_view(db, today: date, product_key=None) -> list[dict]:
    return [
        {**dict(row), "group": promise_group(row, today)}
        for row in db.execute(
            """SELECT * FROM promises WHERE (? IS NULL OR product_key = ?)
               ORDER BY due_date IS NULL, due_date, due_time IS NULL, due_time, id""",
            (product_key, product_key),
        )
    ]


def restock_view(db, today: date) -> list[dict]:
    shelf = {item["id"]: item for item in shelf_view(db, today)}
    items = []
    for row in db.execute("SELECT * FROM restock ORDER BY order_status, id"):
        stock = shelf.get(row["shelf_id"])
        if not stock:
            continue
        linked = [
            promise for promise in promises_view(db, today, stock["product_key"])
            if promise["group"] != "completed"
        ]
        items.append({
            **dict(row),
            "selected": bool(row["selected"]),
            "product_name": stock["product_name"],
            "priority": stock["priority"],
            "customer_count": stock["customer_count"],
            "linked_promises": linked,
        })
    return items


def write_fields(db, table: str, record_id: int, fields: dict) -> None:
    if fields:
        columns = ", ".join(f"{column} = ?" for column in fields)
        db.execute(f"UPDATE {table} SET {columns} WHERE id = ?", (*fields.values(), record_id))


def saved_note(db, note_id: int, today: date) -> dict:
    note = note_view(db, get_row(db, "voice_notes", note_id))
    shelf_ids = {action["shelf_id"] for action in note["actions"] if action["type"] == "unmet_demand"}
    return {
        "note": note,
        "shadow_shelf": [item for item in shelf_view(db, today) if item["id"] in shelf_ids],
        "promises": [promise for promise in promises_view(db, today) if promise["note_id"] == note_id],
    }


@router.get("/health")
def health(request: Request):
    settings = request.app.state.settings
    mode = "live_ai" if settings.providers() else "local_rule_engine"
    return {"status": "ok", "extraction_mode": mode}


@router.get("/dashboard")
def dashboard(request: Request):
    settings = request.app.state.settings
    today = settings.now().date()
    with connect(settings.database_path) as db:
        shelf = [item for item in shelf_view(db, today) if item["customer_count"]]
        promises = [item for item in promises_view(db, today) if item["group"] != "completed"]
        opportunities = [item for item in shelf if item["reason"] == "never_carried"]
        insight = []
        if shelf:
            insight.append({"code": "top_demand", "product_name": shelf[0]["product_name"], "count": shelf[0]["customer_count"]})
        if opportunities:
            item = opportunities[0]
            insight.append({"code": "new_opportunity", "product_name": item["product_name"], "count": item["customer_count"]})
        return {
            "unmet_today": sum(item["customer_count"] for item in shelf_view(db, today, timeframe="today")),
            "high_priority_restocks": sum(item["priority"] == "high" for item in shelf),
            "pending_promises": len(promises),
            "top_insights": insight,
            "shadow_shelf_preview": shelf[:2],
            "promises_preview": promises[:2],
        }


@router.post("/notes/extract")
def extract_note(note: ExtractNote, request: Request):
    settings = request.app.state.settings
    with connect(settings.database_path) as db:
        saved = db.execute(
            "SELECT created_at FROM voice_notes WHERE client_note_id = ?", (note.client_note_id,),
        ).fetchone()
    original_time = datetime.fromisoformat(saved["created_at"]) if saved else None
    return extract(note, settings, now=original_time)


@router.post("/notes/commit")
def commit_note(note: CommitNote, request: Request):
    settings = request.app.state.settings
    now = settings.now()
    with connect(settings.database_path, write=True) as db:
        note_id = insert_note(db, note, now)
        return saved_note(db, note_id, now.date())


@router.get("/notes")
def get_notes(request: Request):
    with connect(request.app.state.settings.database_path) as db:
        rows = db.execute("SELECT * FROM voice_notes ORDER BY created_at DESC, id DESC").fetchall()
        return [note_view(db, row) for row in rows]


@router.patch("/notes/{note_id}")
def patch_note(note_id: int, note: EditNote, request: Request):
    settings = request.app.state.settings
    now = settings.now()
    with connect(settings.database_path, write=True) as db:
        previous = get_row(db, "voice_notes", note_id)
        db.execute(
            "UPDATE voice_notes SET transcript = ?, language = ?, intents = ?, updated_at = ? WHERE id = ?",
            (note.transcript, note.language, store_intents(note.intents), now.isoformat(), note_id),
        )
        day = date.fromisoformat(previous["created_at"][:10])
        sync_actions(db, note_id, note.intents, day, json.loads(previous["intents"]))
        return saved_note(db, note_id, now.date())


@router.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int, request: Request):
    with connect(request.app.state.settings.database_path, write=True) as db:
        get_row(db, "voice_notes", note_id)
        db.execute("DELETE FROM voice_notes WHERE id = ?", (note_id,))
        prune_restock(db)


@router.get("/shadow-shelf")
def get_shelf(request: Request, search: str = "", reason: Reason | None = None, timeframe: Timeframe = "all"):
    settings = request.app.state.settings
    with connect(settings.database_path) as db:
        return shelf_view(db, settings.now().date(), search.strip(), reason, timeframe)


@router.post("/shadow-shelf/{item_id}/restock-toggle")
def restock_toggle(item_id: int, request: Request):
    settings = request.app.state.settings
    with connect(settings.database_path, write=True) as db:
        get_row(db, "shelf_items", item_id)
        active = db.execute(
            """SELECT 1 FROM demand_entries d JOIN shelf_items s ON s.id = d.shelf_id
               WHERE s.id = ? AND s.active_cycle = d.cycle LIMIT 1""",
            (item_id,),
        ).fetchone()
        if not active:
            raise HTTPException(409, "This demand cycle is already resolved")
        existing = db.execute("SELECT id FROM restock WHERE shelf_id = ?", (item_id,)).fetchone()
        if existing:
            db.execute("DELETE FROM restock WHERE shelf_id = ?", (item_id,))
        else:
            db.execute("INSERT INTO restock(shelf_id) VALUES (?)", (item_id,))
        return next(item for item in shelf_view(db, settings.now().date()) if item["id"] == item_id)


@router.post("/shadow-shelf/{item_id}/mark-restocked")
def mark_restocked(item_id: int, request: Request):
    settings = request.app.state.settings
    now = settings.now()
    with connect(settings.database_path, write=True) as db:
        get_row(db, "shelf_items", item_id)
        db.execute(
            """UPDATE shelf_items SET active_cycle = active_cycle + 1, restocked_at = ?
               WHERE id = ? AND EXISTS (SELECT 1 FROM demand_entries d
                   WHERE d.shelf_id = shelf_items.id AND d.cycle = shelf_items.active_cycle)""",
            (now.isoformat(), item_id),
        )
        prune_restock(db)
        result = next((item for item in shelf_view(db, now.date()) if item["id"] == item_id), None)
        if result is None:
            raise HTTPException(404, "Demand record not found")
        return result


@router.get("/promises")
def get_promises(request: Request, group: PromiseGroup | None = None):
    settings = request.app.state.settings
    with connect(settings.database_path) as db:
        promises = promises_view(db, settings.now().date())
        if group:
            return [promise for promise in promises if promise["group"] == group]
        return promises


@router.patch("/promises/{promise_id}")
def patch_promise(promise_id: int, patch: PromisePatch, request: Request):
    settings = request.app.state.settings
    today = settings.now().date()
    with connect(settings.database_path, write=True) as db:
        get_row(db, "promises", promise_id)
        write_fields(db, "promises", promise_id, patch.model_dump(mode="json", exclude_unset=True))
        promise = get_row(db, "promises", promise_id)
        return {**dict(promise), "group": promise_group(promise, today)}


@router.get("/restock")
def get_restock(request: Request):
    settings = request.app.state.settings
    with connect(settings.database_path) as db:
        return restock_view(db, settings.now().date())


@router.post("/restock/confirm-sent")
def confirm_sent(request: Request, order: ConfirmOrder | None = None):
    settings = request.app.state.settings
    now = settings.now()
    with connect(settings.database_path, write=True) as db:
        selected = db.execute("SELECT * FROM restock WHERE selected = 1 AND order_status = 'draft'").fetchall()
        if order and order.item_ids is not None:
            expected = set(order.item_ids)
            actual = {item["id"] for item in selected}
            if expected != actual:
                already_sent = {
                    item["id"] for item in db.execute("SELECT id FROM restock WHERE order_status = 'sent_confirmed'")
                }
                if expected and expected <= already_sent:
                    return {"confirmed_count": 0, "items": restock_view(db, now.date())}
                raise HTTPException(409, "Order selection changed. Generate the order again.")
        if any(not item["order_quantity"] or not item["order_unit"] for item in selected):
            raise HTTPException(422, "Every selected item needs an order quantity and unit")
        db.executemany(
            "UPDATE restock SET order_status = 'sent_confirmed', sent_at = ? WHERE id = ?",
            [(now.isoformat(), item["id"]) for item in selected],
        )
        return {"confirmed_count": len(selected), "items": restock_view(db, now.date())}


@router.patch("/restock/{item_id}")
def patch_restock(item_id: int, patch: RestockPatch, request: Request):
    settings = request.app.state.settings
    with connect(settings.database_path, write=True) as db:
        row = get_row(db, "restock", item_id)
        fields = patch.model_dump(exclude_unset=True)
        if any(row[key] != value for key, value in fields.items() if key != "selected"):
            fields.update(order_status="draft", sent_at=None)
        write_fields(db, "restock", item_id, fields)
        return next(item for item in restock_view(db, settings.now().date()) if item["id"] == item_id)


@router.post("/demo/reset")
def reset_demo(request: Request):
    settings = request.app.state.settings
    with connect(settings.database_path, write=True) as db:
        reset(db, settings.now())
        return {"status": "ok"}
