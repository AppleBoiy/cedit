"""DREDGE's editor logic, without any UI: the same rules as games/dredge_window.py's DredgeEditorWindow, for
hub's cedit plugin (and anything else that wants to drive a DREDGE edit without Qt).

A DredgeEditor holds one inspected save (lib/dredge_client's inspect_save result, the "snapshot"), the edits
queued against it - variable changes and inventory operations (move / remove / duplicate / spawn) - and checks
every placement against the item's real footprint, the boat's current hull-tier cargo layout and the other
items, exactly as the window does. apply() validates the queue and hands it to the .NET bridge, which does the
real load -> patch -> verify -> backup -> atomic-replace.

Kept in step with dredge_window.py by hand for now (the window still has its own copy of this logic); the
equivalence of the two was checked by running both on the same synthetic snapshot.
"""
from __future__ import annotations

import os
import tempfile

from cedit.lib import dredge_client as bridge

CONTAINERS = ["inventory", "storage", "overflowStorage", "nonSpatialItems"]
VARIABLE_GROUPS = ["decimals", "integers", "floats", "strings", "booleans"]


def rotate_dims(dims, rotation):
    """Port of upstream grid.mjs rotateDimensions: list of {x,y} cell offsets."""
    cells = [dict(c) for c in dims] if dims else [{"x": 0, "y": 0}]
    turns = (rotation % 360) // 90
    for _ in range(turns):
        cells = [{"x": c.get("y", 0), "y": -c.get("x", 0)} for c in cells]
    return cells


class DredgeEditor:
    def __init__(self, managed_dir=None, item_catalog=None, grid_configs=None):
        self.managed_dir = managed_dir if managed_dir is not None else bridge.find_managed_dir()
        self.item_catalog = item_catalog if item_catalog is not None else bridge.load_item_catalog()
        self.grid_configs = grid_configs if grid_configs is not None else bridge.load_grid_configs()
        self.save_path = None
        self.snapshot = None
        self.pending_vars = {}
        self.pending_ops = []

    # ------------------------------------------------------------ loading

    def load(self, path):
        """Inspect a save through the bridge (building it first if needed). Raises DredgeBridgeError, or
        ValueError when no Managed folder is known."""
        if not self.managed_dir:
            raise ValueError(
                "No Managed directory found or set. Point it at your DREDGE install's .../DREDGE_Data/Managed "
                "(or .../Contents/Resources/Data/Managed on macOS).")
        result = bridge.inspect_save(path, self.managed_dir)
        self.save_path = str(path)
        self.snapshot = result
        self.pending_vars = {}
        self.pending_ops = []
        return result

    # ------------------------------------------------------------ variables

    def variables(self):
        """Every variable, with any pending value and whether it's changed."""
        out = []
        variables = (self.snapshot or {}).get("variables", {})
        for group in VARIABLE_GROUPS:
            for key, value in (variables.get(group) or {}).items():
                pending = self.pending_vars.get(group, {})
                out.append({"group": group, "key": key, "value": pending.get(key, value), "changed": key in pending})
        return out

    def set_variable(self, group, key, raw=None):
        """Queue a variable change: booleans toggle, others parse `raw` for their group."""
        original = ((self.snapshot or {}).get("variables", {}).get(group) or {}).get(key)
        current = self.pending_vars.get(group, {}).get(key, original)
        if group == "booleans":
            value = not current
        elif group == "strings":
            value = raw
        elif group == "integers":
            value = int(str(raw).strip())
        else:   # decimals, floats
            value = float(str(raw).strip())
        self.pending_vars.setdefault(group, {})[key] = value
        return value

    # ------------------------------------------------------------ items and the grid

    def current_items(self, container):
        if not self.snapshot:
            return []
        if container == "nonSpatialItems":
            return self.snapshot.get("nonSpatialItems", [])
        return (self.snapshot.get(container) or {}).get("items", [])

    def effective_xyz(self, container, index, item):
        """An item's x/y/z, honoring any not-yet-applied pending move op."""
        item_id = item.get("values", {}).get("id")
        for op in reversed(self.pending_ops):
            if op.get("container") == container and op.get("index") == index and op.get("id") == item_id \
                    and op.get("action") == "move":
                return op["x"], op["y"], op["z"]
        values = item.get("values", {})
        return values.get("x", 0), values.get("y", 0), values.get("z", 0)

    def asset_info(self, item_id):
        entry = self.item_catalog.get(item_id) or {}
        return {
            "id": entry.get("id", item_id),
            "name": entry.get("name") or item_id,
            "sprite": entry.get("sprite"),
            "dimensions": entry.get("dimensions") or [{"x": 0, "y": 0}],
            "itemType": entry.get("itemType", -1),
            "itemSubtype": entry.get("itemSubtype", -1),
        }

    def shape_size_label(self, item_id):
        dims = self.asset_info(item_id)["dimensions"]
        width = max(c["x"] for c in dims) - min(c["x"] for c in dims) + 1
        height = max(c["y"] for c in dims) - min(c["y"] for c in dims) + 1
        return f"{width}x{height}"

    def footprint(self, item_id, x, y, z):
        cells = rotate_dims(self.asset_info(item_id)["dimensions"], z)
        return [(x + c["x"], y + c["y"]) for c in cells]

    def current_hull_tier(self):
        pending = self.pending_vars.get("integers", {}).get("hull-tier")
        if pending is not None:
            return pending
        return (self.snapshot.get("variables", {}).get("integers", {}) or {}).get("hull-tier", 1)

    def grid_config_for(self, container):
        name = bridge.grid_config_name_for(container, self.current_hull_tier())
        return self.grid_configs.get(name) if name else None

    def grid_size(self, container):
        config = self.grid_config_for(container)
        if config and config.get("rows") and config.get("columns"):
            return config["rows"], config["columns"]
        grid_info = self.snapshot.get(container) or {}
        return grid_info.get("rows") or 20, grid_info.get("columns") or 20

    def removed(self, container):
        return {op["index"] for op in self.pending_ops if op["action"] == "remove" and op["container"] == container}

    def occupied_cells(self, container, exclude_idx=None):
        removed = self.removed(container)
        occupied = {}
        for idx, item in enumerate(self.current_items(container)):
            if idx in removed or idx == exclude_idx:
                continue
            x, y, z = self.effective_xyz(container, idx, item)
            item_id = item.get("values", {}).get("id", "?")
            for cell in self.footprint(item_id, x, y, z):
                occupied[cell] = idx
        return occupied

    def placement_ok(self, container, idx, item_id, x, y, z):
        rows, cols = self.grid_size(container)
        cells = self.footprint(item_id, x, y, z)
        for cx, cy in cells:
            if not (0 <= cx < cols and 0 <= cy < rows):
                return False, "out of bounds"
        config = self.grid_config_for(container)
        if config:
            asset = self.asset_info(item_id)
            for cx, cy in cells:
                if not bridge.cell_accepts(config, cx, cy, asset["itemType"], asset["itemSubtype"]):
                    return False, "not a usable slot here (blocked, or wrong item type for this cell)"
        occupied = self.occupied_cells(container, exclude_idx=idx)
        for cell in cells:
            if cell in occupied:
                return False, "space already occupied"
        return True, ""

    def first_free_cell(self, container, item_id, exclude_idx=None):
        rows, cols = self.grid_size(container)
        for y in range(rows):
            for x in range(cols):
                ok, _ = self.placement_ok(container, exclude_idx, item_id, x, y, 0)
                if ok:
                    return x, y
        return None

    def item_rows(self, container):
        """The item table: every item not queued for removal, with name, id, size and position."""
        rows = []
        removed = self.removed(container)
        for idx, item in enumerate(self.current_items(container)):
            if idx in removed:
                continue
            item_id = item.get("values", {}).get("id", "?")
            spatial = container != "nonSpatialItems"
            x, y, z = self.effective_xyz(container, idx, item) if spatial else (0, 0, 0)
            rows.append({"index": idx, "name": self.asset_info(item_id)["name"], "id": item_id,
                         "size": self.shape_size_label(item_id) if spatial else "-", "x": x, "y": y, "z": z})
        return rows

    def grid(self, container):
        """What the grid shows: its size, the cells no item can use, and each item's painted cells."""
        if container == "nonSpatialItems" or not self.snapshot:
            return None
        rows, cols = self.grid_size(container)
        config = self.grid_config_for(container)
        blocked = [[x, y] for y in range(rows) for x in range(cols)
                   if config and not bridge.cell_accepts(config, x, y, -1, -1)]
        removed = self.removed(container)
        items = []
        for idx, item in enumerate(self.current_items(container)):
            if idx in removed:
                continue
            item_id = item.get("values", {}).get("id", "?")
            x, y, z = self.effective_xyz(container, idx, item)
            items.append({"index": idx, "id": item_id, "name": self.asset_info(item_id)["name"],
                          "x": x, "y": y, "z": z, "cells": [list(c) for c in self.footprint(item_id, x, y, z)]})
        return {"rows": rows, "cols": cols, "blocked": blocked, "items": items}

    def item_at_cell(self, container, col, row):
        for idx, item in enumerate(self.current_items(container)):
            item_id = item.get("values", {}).get("id", "?")
            x, y, z = self.effective_xyz(container, idx, item)
            if (col, row) in self.footprint(item_id, x, y, z):
                return idx
        return None

    # ------------------------------------------------------------ queued edits

    def move(self, container, index, x, y, rotate=None):
        """Queue a move (and/or rotation). Returns (ok, message); a spot that isn't free leaves it where it was."""
        item = self.current_items(container)[index]
        item_id = item.get("values", {}).get("id")
        cur_x, cur_y, cur_z = self.effective_xyz(container, index, item)
        new_x, new_y = max(0, x), max(0, y)
        new_z = cur_z if rotate is None else rotate
        if (new_x, new_y, new_z) == (cur_x, cur_y, cur_z):
            return True, ""
        ok, reason = self.placement_ok(container, index, item_id, new_x, new_y, new_z)
        if not ok:
            return False, f"Can't place {item_id} there - {reason}."
        self.pending_ops = [op for op in self.pending_ops
                            if not (op["action"] == "move" and op["container"] == container
                                    and op["index"] == index and op["id"] == item_id)]
        self.pending_ops.append({"action": "move", "container": container, "index": index, "id": item_id,
                                 "x": new_x, "y": new_y, "z": new_z})
        return True, f"Queued move: {item_id} -> ({new_x}, {new_y}, {new_z}°)."

    def rotate(self, container, index):
        item = self.current_items(container)[index]
        x, y, z = self.effective_xyz(container, index, item)
        return self.move(container, index, x, y, rotate=(z + 90) % 360)

    def remove(self, container, index):
        item_id = self.current_items(container)[index].get("values", {}).get("id")
        self.pending_ops = [op for op in self.pending_ops if not (op["container"] == container and op["index"] == index)]
        self.pending_ops.append({"action": "remove", "container": container, "index": index, "id": item_id})
        return f"Queued removal of {item_id}."

    def duplicate(self, container, index, target):
        if target not in CONTAINERS:
            return False, f"Unknown container {target!r}."
        item_id = self.current_items(container)[index].get("values", {}).get("id")
        op = {"action": "duplicate", "container": container, "index": index, "id": item_id, "target": target}
        if target != "nonSpatialItems":
            spot = self.first_free_cell(target, item_id)
            if spot is None:
                return False, f"No free space for {item_id} in {target}."
            op["x"], op["y"], op["z"] = spot[0], spot[1], 0
        self.pending_ops.append(op)
        return True, "Duplicate queued. It will appear after you Save & Apply Patch and reload."

    def catalog_rows(self):
        return sorted(((info.get("name") or item_id), item_id, self.shape_size_label(item_id))
                      for item_id, info in self.item_catalog.items())

    def spawn(self, container, item_id):
        if not self.item_catalog:
            return False, ("No item catalog loaded (data/dredge/manifest.json is missing or empty), so cedit "
                           "doesn't know any real item names/ids/shapes. Run the upstream project's "
                           "tools/extract_game_assets.py against your local install and drop manifest.json there "
                           "to enable spawning.")
        if container == "nonSpatialItems":
            return False, "Can't spawn directly into cabin (non-spatial) items here."
        spot = self.first_free_cell(container, item_id)
        if spot is None:
            return False, f"No free space for {item_id} in {container}."
        self.pending_ops.append({"action": "spawn", "id": item_id, "target": container, "x": spot[0], "y": spot[1], "z": 0})
        return True, f"Spawn of {self.asset_info(item_id)['name']} queued. It will appear after you Save & Apply Patch and reload."

    def has_changes(self):
        return bool(self.pending_vars or self.pending_ops)

    def apply(self):
        """Validate everything queued, then write it through the bridge (which backs the save up first).
        Raises ValueError if the patch is rejected before touching the file, DredgeBridgeError if the bridge
        fails (nothing written). Returns the bridge's result."""
        if not self.snapshot or not self.save_path:
            raise ValueError("Load a save first.")
        if not self.has_changes():
            raise ValueError("No changes to apply.")
        checked_vars = bridge.validate_patch(self.snapshot.get("variables", {}), self.pending_vars)
        checked_ops = bridge.validate_inventory_ops(self.snapshot, self.pending_ops, self.item_catalog)
        patch = {"variables": checked_vars, "inventoryOps": checked_ops}
        with tempfile.TemporaryDirectory(prefix="dredge-editor-") as tmpdir:
            result = bridge.edit_save(self.save_path, self.managed_dir, patch, os.path.join(tmpdir, "patch.json"))
        self.snapshot = result.get("save", result)
        self.pending_vars = {}
        self.pending_ops = []
        return result
