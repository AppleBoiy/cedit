"""
Octopath Traveler's editor logic, shared by every front end (the hub plugin's helper draws it).

Everything here works on the parsed save that games/octopath.py loads (a dict) and changes it in place;
games/octopath.dumps() later reconciles the dict against the original bytes and writes it, so every rule the
writer enforces (catalog membership, equipment categories, count bounds, empty inventory slots) holds for
what is set here too. The setters check the same rules up front so a bad value is refused when it's typed,
not when the file is saved. A ValueError carries the message to show.

Mirrors what AppleBoiy/octopath-save-editor offers: money and the starting traveler, every traveler's level,
EXP, HP/SP, job points and stat bonuses, first (fixed) and second (editable) job, the eleven equipment slots
limited to items that fit, the searchable inventory with equipment stats and effects, H'aanit's captures,
and one-click Max presets.
"""

from cedit.lib import octopath_lib as lib

CHARACTER_FIELDS = [
    ("level", "Level"), ("exp", "EXP"), ("raw_hp", "HP"), ("raw_mp", "SP"), ("job_points", "Job points"),
]
BONUS_FIELDS = [
    ("hp_bonus", "HP"), ("mp_bonus", "SP (max)"), ("bp_bonus", "BP"), ("sp_bonus", "SP"),
    ("physical_attack_bonus", "Phys. attack"), ("physical_defense_bonus", "Phys. defense"),
    ("elemental_attack_bonus", "Elem. attack"), ("elemental_defense_bonus", "Elem. defense"),
    ("accuracy_bonus", "Accuracy"), ("evasion_bonus", "Evasion"), ("critical_bonus", "Critical"),
    ("speed_bonus", "Speed"),
]
PRESETS = [("money", "Max money"), ("levels", "Level 99 for everyone")]


def profile_of(data):
    return lib.GAME_PROFILES[data["game"]]


def _int(value, what):
    text = str(value).strip().replace(",", "")
    try:
        return int(text)
    except ValueError as e:
        raise ValueError(f"'{value}' isn't a whole number; {what} left unchanged.") from e


def _bounded(field, value):
    lo, hi = lib.FIELD_LIMITS[field]
    if not lo <= value <= hi:
        raise ValueError(f"Must be between {lo:,} and {hi:,}.")
    return value


def _character(data, character_id):
    for row in data["characters"]:
        if row["id"] == int(character_id):
            return row
    raise ValueError(f"No traveler {character_id}.")


def _item_catalog(data):
    return lib.load_item_catalog(profile_of(data).item_catalog_path)


def describe_item(data, item_id):
    """Stats and effect lines for an equipment item, or None."""
    detail = lib.load_item_details().get(int(item_id)) if data["game"] == "ot1" else None
    if not detail:
        return None
    stats = ", ".join(f"{s['label']} {s['value']}" for s in detail.get("stats", []))
    return {"stats": stats, "effect": detail.get("effect", "")}


# ---------------------------------------------------------------- reading

def read_overview(data):
    profile = profile_of(data)
    return {
        "game": data["game"], "gameName": data["game_name"], "money": data["money"], "hero": data["hero"],
        "travelers": [{"id": cid, "name": name} for cid, name in profile.character_names.items()],
        "moneyMax": lib.FIELD_LIMITS["money"][1],
        "capture": data["capture"]["available"], "jobsEditable": bool(profile.job_names),
        "inventoryCapacity": data["inventory_capacity"],
        "inventoryEmpty": data["inventory_empty_slots"] - _pending_new(data),
        "presets": [{"id": i, "label": label} for i, label in PRESETS],
    }


def _pending_new(data):
    """Inventory rows added in this editing session (they don't have a slot until the file is saved)."""
    return len([row for row in data["inventory"] if row.get("_new") and row["count"] > 0])


def read_character(data, character_id):
    row = _character(data, character_id)
    profile = profile_of(data)
    return {
        "id": row["id"], "name": row["name"],
        "fields": [{"key": k, "label": label, "value": row[k], "min": lib.FIELD_LIMITS[k][0],
                    "max": lib.FIELD_LIMITS[k][1]} for k, label in CHARACTER_FIELDS],
        "bonuses": [{"key": k, "label": label, "value": row[k], "min": lib.FIELD_LIMITS[k][0],
                     "max": lib.FIELD_LIMITS[k][1]} for k, label in BONUS_FIELDS],
        "firstJob": row.get("first_job_name") or (f"Job {row['first_job_id']}" if row.get("first_job_id") is not None else ""),
        "secondJob": row.get("second_job_id"),
        "secondJobOffered": "second_job_id" in row["_offsets"] and bool(profile.job_names),
        "jobs": [{"id": i, "name": name} for i, name in sorted(profile.job_names.items())],
        "equipment": [{"slot": s["slot"], "key": s["slot_key"], "category": s["category"], "id": s["id"],
                       "name": s["name"], "detail": describe_item(data, s["id"]) if s["id"] else None}
                      for s in row["equipment"]],
    }


def equipment_choices(data, slot_key):
    """Items that fit a slot, by name."""
    if slot_key not in lib.EQUIPMENT_SLOT_KEYS:
        raise ValueError(f"Unknown equipment slot {slot_key}.")
    category = lib.equipment_slot_category(slot_key)
    rows = []
    for item_id, item in _item_catalog(data).items():
        if item.get("category") == category:
            detail = describe_item(data, item_id)
            rows.append({"id": item_id, "name": item["name"], "extra": detail["stats"] if detail else ""})
    return sorted(rows, key=lambda r: (r["name"], r["id"]))


def read_inventory(data):
    rows = []
    for row in data["inventory"]:
        if row["count"] <= 0:
            continue  # removed here; the file's slot is freed when it's saved
        detail = describe_item(data, row["id"])
        rows.append({"id": row["id"], "name": row["name"], "category": row["category"],
                     "editable": row["editable"], "count": row["count"],
                     "stats": detail["stats"] if detail else "", "effect": detail["effect"] if detail else ""})
    rows.sort(key=lambda r: (r["category"], r["name"], r["id"]))
    return rows


def inventory_catalog(data):
    """Every item that can be added: editable items not already in the inventory."""
    owned = {row["id"] for row in data["inventory"] if row["count"] > 0}
    rows = []
    for item_id, item in _item_catalog(data).items():
        if item.get("editable") and item_id not in owned:
            detail = describe_item(data, item_id)
            rows.append({"id": item_id, "name": item["name"], "category": item.get("category", ""),
                         "extra": detail["stats"] if detail else ""})
    return sorted(rows, key=lambda r: (r["category"], r["name"], r["id"]))


def read_capture(data):
    if not data["capture"]["available"]:
        return {"available": False, "slots": []}
    slots = []
    for s in data["capture"]["slots"]:
        slots.append({"index": s["index"], "id": s["id"], "name": s["name"], "types": s["types"],
                      "strength": s["strength"], "skills": s["skills"], "special": s["special"],
                      "count": s["count"], "used": s["used"]})
    return {"available": True, "slots": slots, "countMax": lib.CAPTURE_COUNT_LIMIT[1]}


def monster_catalog(data):
    path = profile_of(data).capture_catalog_path
    if path is None:
        return []
    return sorted(({"id": i, "name": m["name"], "extra": ", ".join(m.get("types", []))}
                   for i, m in lib.load_monster_catalog(path).items()), key=lambda r: (r["name"], r["id"]))


# ---------------------------------------------------------------- writing

def set_money(data, value):
    data["money"] = _bounded("money", _int(value, "money"))


def set_hero(data, value):
    data["hero"] = _bounded("hero", _int(value, "the starting traveler"))
    data["hero_name"] = profile_of(data).character_names.get(data["hero"], "Unknown")


def set_character_field(data, character_id, key, value):
    if key not in lib.CHARACTER_PROPERTIES:
        raise ValueError(f"Unknown field {key}.")
    _character(data, character_id)[key] = _bounded(key, _int(value, key))


def set_second_job(data, character_id, job_id):
    row = _character(data, character_id)
    profile = profile_of(data)
    if "second_job_id" not in row["_offsets"] or not profile.job_names:
        raise ValueError(f"Second job isn't editable in {profile.name}.")
    if job_id in (None, "", lib.NO_SECOND_JOB):
        row["second_job_id"], row["second_job_name"] = None, None
        return
    job_id = int(job_id)
    if job_id not in profile.job_names:
        raise ValueError(f"Unknown job id {job_id}.")
    row["second_job_id"], row["second_job_name"] = job_id, profile.job_names[job_id]


def set_equipment(data, character_id, slot_key, item_id):
    """Equip an item (checked against the slot), or None to unequip."""
    row = _character(data, character_id)
    slot = next((s for s in row["equipment"] if s["slot_key"] == slot_key), None)
    if slot is None:
        raise ValueError(f"{row['name']} has no {slot_key} slot in this save.")
    if item_id in (None, "", 0):
        slot["id"], slot["name"] = None, None
        return
    item_id = int(item_id)
    item = _item_catalog(data).get(item_id)
    if item is None:
        raise ValueError(f"Unknown item id {item_id}.")
    category = lib.equipment_slot_category(slot_key)
    if item.get("category") != category:
        raise ValueError(f"{item['name']} cannot be equipped in the {category} slot.")
    slot["id"], slot["name"] = item_id, item["name"]


def set_inventory_count(data, item_id, value):
    """Change an owned item's count, or add a new item (needs a free slot); 0 removes it."""
    item_id = int(item_id)
    count = _int(value, "the count")
    lo, hi = lib.INVENTORY_COUNT_LIMIT
    if not lo <= count <= hi:
        raise ValueError(f"Must be between {lo} and {hi}.")
    item = _item_catalog(data).get(item_id)
    if item is None:
        raise ValueError(f"Unknown item id {item_id}.")
    if not item.get("editable", False):
        raise ValueError(f"{item['name']} is progression-linked and read-only.")
    row = next((r for r in data["inventory"] if r["id"] == item_id), None)
    if row is None:
        if count == 0:
            return
        if data["inventory_empty_slots"] - _pending_new(data) <= 0:
            raise ValueError(f"The inventory has no free slot for {item['name']}.")
        data["inventory"].append({"id": item_id, "name": item["name"], "category": item.get("category", "Unknown"),
                                  "editable": True, "count": count, "_new": True})
    else:
        if row["count"] == 0 and count > 0 and row.get("_new") and not data["inventory_empty_slots"] - _pending_new(data):
            raise ValueError(f"The inventory has no free slot for {item['name']}.")
        row["count"] = count   # a row at 0 stays so saving frees its slot


def set_capture(data, index, key, value):
    if not data["capture"]["available"]:
        raise ValueError("This game has no capture roster.")
    slot = next((s for s in data["capture"]["slots"] if s["index"] == int(index)), None)
    if slot is None:
        raise ValueError(f"No capture slot {index}.")
    if key == "id":
        if value in (None, "", lib.CAPTURE_EMPTY_ID):
            slot.update(id=None, name=None, types=[], strength=None, skills=[], special=None)
            return
        monster = lib.load_monster_catalog(profile_of(data).capture_catalog_path).get(int(value))
        if monster is None:
            raise ValueError(f"Unknown monster id {value}.")
        slot.update(id=int(value), name=monster["name"], types=monster.get("types", []),
                    strength=monster.get("strength"), skills=monster.get("skills", []),
                    special=monster.get("special"))
    elif key == "count":
        count = _int(value, "the count")
        lo, hi = lib.CAPTURE_COUNT_LIMIT
        if not lo <= count <= hi:
            raise ValueError(f"Must be between {lo:,} and {hi:,}.")
        slot["count"] = count
    elif key == "used":
        slot["used"] = bool(value)
    else:
        raise ValueError(f"Unknown capture field {key}.")


def apply_preset(data, preset):
    if preset == "money":
        data["money"] = lib.FIELD_LIMITS["money"][1]
    elif preset == "levels":
        for row in data["characters"]:
            row["level"] = lib.FIELD_LIMITS["level"][1]
    else:
        raise ValueError(f"Unknown preset {preset}.")
