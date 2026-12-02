"""
Dedicated Game Editor Suite for Hades and Hades II.

Full parity with hadessaveeditor.app:
- General (God Mode level, God Mode, Hell Mode, Runs, Grasp, Location)
- Resources (Common, Ores, Boss Rewards, Alchemy)
- Garden (Harvested, Grown Crops, Seeds)
- Gifts & Indulgences (Nectar, Bath Salts, Twin Lures, Ambrosia, Witch's Delight, Obol Points, etc.)
- Fish (All 27 regional fish species)
- Current Run (Health, Max Health, Magick, Max Magick, Death Defiances, Fates Rerolls)
- Arcana Cards (All 25 Cards with Rank & Unlock states)
- Keepsakes (All 33 Keepsakes with Rank & Chamber counts)
- Unlocks (Testaments, Boss Difficulty Upgrades, and Hidden Aspects)
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from cedit.games import hades as hades_profile
from cedit.games import hades2 as hades2_profile
from cedit.games import hades_suite
from cedit.lib import hades_lib
from cedit.lib.base import GAME_WINDOW_MIN, GAME_WINDOW_SIZE, backup_file

# The fields, and how each is read and written, live in hades_suite (no UI), shared with hub's cedit plugin.
HADES2_SECTIONS = hades_suite.SECTIONS


class FixTextureDialog(QDialog):
    """
    Utility to fix the Hades II low-VRAM automatic texture downscaling bug.
    Swaps 1080p and 720p directories in Movies and Packages so the game loads
    high-res assets even on integrated/low VRAM GPUs.
    """
    def __init__(self, parent=None, initial_path=None):
        super().__init__(parent)
        self.setWindowTitle("Fix Texture - Hades II Resolution Fix")
        self.resize(650, 420)
        self.content_dir = hades_lib.resolve_hades2_content_dir(initial_path)
        self._build_ui()
        self._refresh_status()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Header Info Banner
        info_group = QGroupBox("Why this fix exists")
        info_layout = QVBoxLayout(info_group)
        info_label = QLabel(
            "When running on devices with lower VRAM, Apple Silicon, or integrated graphics, "
            "Hades II automatically forces 720p textures and video packages to prevent memory pressure, "
            "even if in-game graphics settings are set to High.<br><br>"
            "This fix swaps the <b>720p</b> and <b>1080p</b> directories inside <code>Content/Movies</code> "
            "and <code>Content/Packages</code>, ensuring the game engine loads the full 1080p high-resolution "
            "assets whenever it attempts to load downscaled assets."
        )
        info_label.setWordWrap(True)
        info_layout.addWidget(info_label)
        layout.addWidget(info_group)

        # Path Selection Group
        path_box = QGroupBox("Hades II Content Directory")
        path_layout = QHBoxLayout(path_box)
        self.path_edit = QLineEdit()
        self.path_edit.setText(str(self.content_dir) if self.content_dir else "")
        self.path_edit.textChanged.connect(self._on_path_changed)
        path_layout.addWidget(self.path_edit)

        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_folder)
        path_layout.addWidget(browse_btn)
        layout.addWidget(path_box)

        # Status & Diagnostics Box
        self.status_box = QGroupBox("Current Asset Status")
        status_layout = QVBoxLayout(self.status_box)

        self.badge_label = QLabel()
        self.badge_label.setStyleSheet("font-size: 13px; font-weight: bold; padding: 6px; border-radius: 4px;")
        status_layout.addWidget(self.badge_label)

        self.details_label = QLabel()
        self.details_label.setWordWrap(True)
        status_layout.addWidget(self.details_label)
        layout.addWidget(self.status_box)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.swap_btn = QPushButton()
        self.swap_btn.setStyleSheet("font-weight: bold; padding: 8px 16px;")
        self.swap_btn.clicked.connect(self._toggle_swap)
        btn_layout.addWidget(self.swap_btn, stretch=1)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def _on_path_changed(self):
        txt = self.path_edit.text().strip()
        self.content_dir = hades_lib.resolve_hades2_content_dir(txt)
        self._refresh_status()

    def _browse_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Select Hades II Content or Game Folder", str(self.content_dir or ""))
        if d:
            self.path_edit.setText(d)

    def _refresh_status(self):
        if not self.content_dir or not self.content_dir.is_dir():
            self.badge_label.setText("CONTENT DIRECTORY NOT FOUND")
            self.badge_label.setStyleSheet("background-color: #552222; color: #ff9999; padding: 6px; font-weight: bold;")
            self.details_label.setText("Please click Browse... to locate your Hades II installation folder.")
            self.swap_btn.setEnabled(False)
            self.swap_btn.setText("Force High-Res (Unavailable)")
            return

        status = hades_lib.get_hades2_texture_status(self.content_dir)
        if not status.get("valid"):
            self.badge_label.setText("INVALID CONTENT DIRECTORY")
            self.badge_label.setStyleSheet("background-color: #552222; color: #ff9999; padding: 6px; font-weight: bold;")
            self.details_label.setText(f"Error: {status.get('error')}")
            self.swap_btn.setEnabled(False)
            self.swap_btn.setText("Force High-Res (Unavailable)")
            return

        self.swap_btn.setEnabled(True)
        if status.get("is_swapped"):
            self.badge_label.setText("ACTIVE: HIGH-RES 1080p FORCING IS ENABLED")
            self.badge_label.setStyleSheet("background-color: #1e4620; color: #73d13d; border: 1px solid #389e0d; padding: 6px; font-weight: bold;")
            self.details_label.setText(
                "<b>Asset Mapping:</b><br>"
                "• <code>Content/Movies/720p</code> ➔ contains <b>1080p</b> high-res movies<br>"
                "• <code>Content/Packages/720p</code> ➔ contains <b>1080p</b> high-res textures & sprites<br>"
                "<i>When the game requests 720p graphics for low VRAM, it automatically receives 1080p assets.</i>"
            )
            self.swap_btn.setText("Restore Default Textures (Revert to Vanilla 720p/1080p)")
            self.swap_btn.setStyleSheet("background-color: #d46b08; color: white; font-weight: bold; padding: 8px 16px;")
        else:
            self.badge_label.setText("INACTIVE: DEFAULT (VANILLA) MAPPING")
            self.badge_label.setStyleSheet("background-color: #2b303b; color: #d8dee9; border: 1px solid #4c566a; padding: 6px; font-weight: bold;")
            self.details_label.setText(
                "<b>Asset Mapping:</b><br>"
                "• <code>Content/Movies/720p</code> ➔ contains 720p standard movies<br>"
                "• <code>Content/Packages/720p</code> ➔ contains 720p downscaled textures<br>"
                "<i>Low VRAM or integrated graphics will load lower resolution textures.</i>"
            )
            self.swap_btn.setText("Force High-Res Textures (Swap 720p <-> 1080p)")
            self.swap_btn.setStyleSheet("background-color: #2b78e4; color: white; font-weight: bold; padding: 8px 16px;")

    def _toggle_swap(self):
        if not self.content_dir:
            return
        ok, msg = hades_lib.swap_hades2_texture_folders(self.content_dir)
        if ok:
            now_swapped = hades_lib.get_hades2_texture_status(self.content_dir).get("is_swapped", False)
            if now_swapped:
                notice = (
                    "<b>High-Res 1080p Textures are now FORCED!</b><br><br>"
                    "<b>What was changed:</b><br>"
                    "• <code>Movies/720p</code> and <code>Movies/1080p</code> folders have been swapped.<br>"
                    "• <code>Packages/720p</code> and <code>Packages/1080p</code> folders have been swapped.<br><br>"
                    "<b>Effect:</b><br>"
                    "Hades II will now display full 1080p high-resolution textures, sprites, and videos.<br><br>"
                    "<b>Important:</b> Please restart Hades II if it is currently running."
                )
            else:
                notice = (
                    "<b>Default Texture Mapping Restored!</b><br><br>"
                    "<b>What was changed:</b><br>"
                    "• <code>Movies</code> and <code>Packages</code> folders have been restored to vanilla layout.<br><br>"
                    "<b>Important:</b> Please restart Hades II if it is currently running."
                )
            QMessageBox.information(self, "Fix Texture Status", notice)
        else:
            QMessageBox.critical(self, "Fix Texture Error", msg)
        self._refresh_status()


class HadesEditorWindow(QDialog):
    def __init__(self, parent=None, game_key="hades2", initial_path=None):
        super().__init__(parent)
        self.game_key = game_key
        self.profile = hades2_profile.PROFILE if game_key == "hades2" else hades_profile.PROFILE
        self.sections = HADES2_SECTIONS

        self.setWindowTitle(f"{self.profile.display_name} Save Editor Suite")
        self.resize(*GAME_WINDOW_SIZE)
        self.setMinimumSize(*GAME_WINDOW_MIN)

        self.current_path = initial_path
        self.data: dict[str, Any] | None = None
        self._inputs: dict[str, tuple[str, QWidget]] = {}

        self._build_ui()

        if self.current_path and os.path.isfile(self.current_path):
            self._load_file(self.current_path)
        else:
            self._discover_and_load_default()

    def _build_ui(self):
        root = QVBoxLayout(self)

        # Top Bar
        top_bar = QHBoxLayout()
        self.file_label = QLabel("Save File: (none)")
        self.file_label.setStyleSheet("font-weight: bold;")
        top_bar.addWidget(self.file_label, stretch=1)

        open_btn = QPushButton("Open...")
        open_btn.clicked.connect(self._browse_save)
        top_bar.addWidget(open_btn)

        self.discover_combo = QComboBox()
        self.discover_combo.addItem("Discovered Saves...")
        self.discover_combo.currentIndexChanged.connect(self._on_discover_selected)
        top_bar.addWidget(self.discover_combo)

        reload_btn = QPushButton("Reload")
        reload_btn.clicked.connect(self._reload_file)
        top_bar.addWidget(reload_btn)

        if self.game_key == "hades2":
            self.fix_tex_btn = QPushButton("Fix Textures...")
            self.fix_tex_btn.setToolTip("Force 1080p high-resolution textures on low VRAM / Apple Silicon devices")
            self.fix_tex_btn.clicked.connect(self._open_fix_textures)
            top_bar.addWidget(self.fix_tex_btn)
            self._update_fix_texture_btn()

        save_btn = QPushButton("Save Changes")
        save_btn.setStyleSheet("background-color: #2b78e4; color: white; font-weight: bold; padding: 6px 14px;")
        save_btn.clicked.connect(self._save_file)
        top_bar.addWidget(save_btn)

        root.addLayout(top_bar)

        # Main Tabs
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, stretch=1)

        for sec in self.sections:
            tab = self._build_section_tab(sec["groups"])
            self.tabs.addTab(tab, sec["title"])

        # Tester Bar
        tester_bar = QHBoxLayout()
        tester_label = QLabel("Tester Quick Presets:")
        tester_label.setStyleSheet("font-weight: bold; color: #777;")
        tester_bar.addWidget(tester_label)

        btn_add10_all = QPushButton("+10 All Materials")
        btn_add10_all.clicked.connect(lambda: self._batch_add_resources(10))
        tester_bar.addWidget(btn_add10_all)

        btn_add100_curr = QPushButton("+1,000 All Currencies")
        btn_add100_curr.clicked.connect(lambda: self._batch_add_currencies(1000))
        tester_bar.addWidget(btn_add100_curr)

        btn_max_arcana = QPushButton("Max All Arcana (Rank 3)")
        btn_max_arcana.clicked.connect(self._batch_max_arcana)
        tester_bar.addWidget(btn_max_arcana)

        btn_max_aspects = QPushButton("Max All Aspects (Rank 5)")
        btn_max_aspects.clicked.connect(self._batch_max_aspects)
        tester_bar.addWidget(btn_max_aspects)

        btn_max_familiars = QPushButton("Max All Familiars")
        btn_max_familiars.clicked.connect(self._batch_max_familiars)
        tester_bar.addWidget(btn_max_familiars)

        btn_max_affinity = QPushButton("Max Relationships (10 Hearts)")
        btn_max_affinity.clicked.connect(self._batch_max_affinity)
        tester_bar.addWidget(btn_max_affinity)

        btn_unlock_incantations = QPushButton("Complete All Incantations")
        btn_unlock_incantations.clicked.connect(self._batch_unlock_incantations)
        tester_bar.addWidget(btn_unlock_incantations)

        tester_bar.addStretch(1)
        root.addLayout(tester_bar)

    def _build_section_tab(self, groups: list[tuple[str, list[tuple]]]) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        widget = QWidget()
        layout = QVBoxLayout(widget)

        for group_title, items in groups:
            group_box = QGroupBox(group_title)
            grid = QGridLayout(group_box)
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(8)

            grid.addWidget(QLabel("<b>Field / Item</b>"), 0, 0)
            grid.addWidget(QLabel("<b>Internal Key</b>"), 0, 1)
            grid.addWidget(QLabel("<b>Value / State</b>"), 0, 2)
            grid.addWidget(QLabel("<b>Quick Adjustments</b>"), 0, 3)

            for row, (field_key, display_name, field_type, min_v, max_v) in enumerate(items, start=1):
                name_lbl = QLabel(display_name)
                name_lbl.setStyleSheet("font-weight: 500;")
                key_lbl = QLabel(f"<code>{field_key}</code>")
                key_lbl.setStyleSheet("color: #777;")

                if field_type == "arcana_card":
                    spin = QSpinBox()
                    spin.setRange(1, 3)
                    spin.setValue(1)
                    spin.setFixedWidth(70)

                    chk = QCheckBox("Unlocked")
                    self._inputs[field_key] = ("arcana_card", (spin, chk))

                    ctrl_box = QHBoxLayout()
                    ctrl_box.addWidget(QLabel("Rank:"))
                    ctrl_box.addWidget(spin)
                    ctrl_box.addWidget(chk)
                    ctrl_box.addStretch(1)
                    ctrl_widget = QWidget()
                    ctrl_widget.setLayout(ctrl_box)

                    grid.addWidget(name_lbl, row, 0)
                    grid.addWidget(key_lbl, row, 1)
                    grid.addWidget(ctrl_widget, row, 2)
                    grid.addWidget(QLabel(""), row, 3)

                elif field_type in ("res", "keepsake", "state_num", "header_int", "run_hero", "run_meta", "aspect_rank", "familiar_rank", "gift_tier", "shrine_vow"):
                    spin = QSpinBox()
                    spin.setRange(min_v, max_v)
                    spin.setValue(min_v)
                    spin.setFixedWidth(110 if max_v > 100 else 70)
                    self._inputs[field_key] = (field_type, spin)

                    btn_box = QHBoxLayout()
                    btn_box.setSpacing(4)
                    if max_v > 10:
                        deltas = [-10, -1, 1, 10, 100] if max_v > 100 else [-10, -1, 1, 10]
                    else:
                        deltas = [-1, 1]
                    for d in deltas:
                        btn = QPushButton(f"+{d}" if d > 0 else str(d))
                        btn.setFixedWidth(36)
                        btn.clicked.connect(lambda _, s=spin, delta=d, lo=min_v, hi=max_v: s.setValue(max(lo, min(hi, s.value() + delta))))
                        btn_box.addWidget(btn)

                    if max_v <= 10:
                        max_btn = QPushButton(f"Max ({max_v})")
                        max_btn.setFixedWidth(64)
                        max_btn.clicked.connect(lambda _, s=spin, mv=max_v: s.setValue(mv))
                        btn_box.addWidget(max_btn)

                    btn_widget = QWidget()
                    btn_widget.setLayout(btn_box)

                    grid.addWidget(name_lbl, row, 0)
                    grid.addWidget(key_lbl, row, 1)
                    grid.addWidget(spin, row, 2)
                    grid.addWidget(btn_widget, row, 3)

                elif field_type in ("header_bool", "weapon_unlock", "world_upgrade", "familiar_bool"):
                    chk = QCheckBox("Active / Unlocked")
                    self._inputs[field_key] = (field_type, chk)
                    grid.addWidget(name_lbl, row, 0)
                    grid.addWidget(key_lbl, row, 1)
                    grid.addWidget(chk, row, 2)
                    grid.addWidget(QLabel(""), row, 3)

                elif field_type == "header_str":
                    line = QLineEdit()
                    self._inputs[field_key] = (field_type, line)
                    grid.addWidget(name_lbl, row, 0)
                    grid.addWidget(key_lbl, row, 1)
                    grid.addWidget(line, row, 2)
                    grid.addWidget(QLabel(""), row, 3)

            layout.addWidget(group_box)

        layout.addStretch(1)
        scroll.setWidget(widget)
        return scroll

    def _discover_and_load_default(self):
        found = self.profile.discover_saves()
        self.discover_combo.blockSignals(True)
        self.discover_combo.clear()
        self.discover_combo.addItem("Discovered Saves...")
        for s in found:
            self.discover_combo.addItem(os.path.basename(s), s)
        self.discover_combo.blockSignals(False)

        if found:
            self._load_file(found[0])

    def _on_discover_selected(self, index: int):
        if index > 0:
            path = self.discover_combo.itemData(index)
            if path and os.path.isfile(path):
                self._load_file(path)

    def _open_fix_textures(self):
        dialog = FixTextureDialog(self)
        dialog.exec()
        self._update_fix_texture_btn()

    def _update_fix_texture_btn(self):
        if hasattr(self, "fix_tex_btn") and self.game_key == "hades2":
            content_dir = hades_lib.resolve_hades2_content_dir()
            if content_dir:
                status = hades_lib.get_hades2_texture_status(content_dir)
                if status.get("is_swapped"):
                    self.fix_tex_btn.setText("Fix Textures [HD: ON]")
                    self.fix_tex_btn.setStyleSheet("background-color: #1e4620; color: #73d13d; font-weight: bold;")
                else:
                    self.fix_tex_btn.setText("Fix Textures [HD: OFF]")
                    self.fix_tex_btn.setStyleSheet("")

    def _browse_save(self):
        start_dir = self.profile.find_default_save_dir() or str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, "Open Hades Save File", start_dir, "Hades Saves (*.sav);;All Files (*.*)")
        if path:
            self._load_file(path)

    def _load_file(self, path: str):
        try:
            with open(path, "rb") as f:
                raw = f.read()
            self.data = self.profile.loads(raw)
            self.current_path = path
            self.file_label.setText(f"Save File: {path}")
            self._populate_ui()
        except Exception as e:
            QMessageBox.critical(self, "Error Loading Save", f"Failed to load {path}: {e}")

    def _populate_ui(self):
        if not self.data:
            return
        values = hades_suite.read_fields(self.data)
        for field_key, (f_type, widget) in self._inputs.items():
            value = values.get(field_key)
            if f_type == "arcana_card":
                spin, chk = widget
                spin.setValue(value["level"])
                chk.setChecked(value["unlocked"])
            elif f_type in hades_suite.BOOL_KINDS:
                widget.setChecked(bool(value))
            elif f_type == "header_str":
                widget.setText(str(value))
            else:
                widget.setValue(int(value))

    def _collect_ui_to_data(self):
        if not self.data:
            return
        values = {}
        for field_key, (f_type, widget) in self._inputs.items():
            if f_type == "arcana_card":
                spin, chk = widget
                values[field_key] = {"level": spin.value(), "unlocked": chk.isChecked()}
            elif f_type in hades_suite.BOOL_KINDS:
                values[field_key] = widget.isChecked()
            elif f_type == "header_str":
                values[field_key] = widget.text()
            else:
                values[field_key] = widget.value()
        hades_suite.write_fields(self.data, values)

    def _save_file(self):
        if not self.current_path or not self.data:
            QMessageBox.warning(self, "No Save Open", "Please open a save file first.")
            return

        try:
            self._collect_ui_to_data()
            backup = backup_file(self.current_path)
            raw_out = self.profile.dumps(self.data)
            with open(self.current_path, "wb") as f:
                f.write(raw_out)
            msg = f"Successfully saved changes to {os.path.basename(self.current_path)}!"
            if backup:
                msg += f" (Backup: {os.path.basename(backup)})"
            QMessageBox.information(self, "Saved", msg)
        except Exception as e:
            QMessageBox.critical(self, "Error Saving File", f"Failed to save file: {e}")

    def _reload_file(self):
        if self.current_path:
            self._load_file(self.current_path)

    def _batch_add_resources(self, amount: int):
        for field_key, (f_type, widget) in self._inputs.items():
            if f_type == "res" and not field_key.startswith("Fish") and field_key not in ("MetaCurrency", "MemPointsCommon", "MetaCardPointsCommon"):
                widget.setValue(min(widget.maximum(), widget.value() + amount))

    def _batch_add_currencies(self, amount: int):
        for field_key in ["MetaCurrency", "MemPointsCommon", "MetaCardPointsCommon", "MetaFabric", "CardUpgradePoints", "WeaponPointsRare", "MixerShadow", "MajorTalentPoints"]:
            if field_key in self._inputs:
                _, widget = self._inputs[field_key]
                widget.setValue(min(widget.maximum(), widget.value() + amount))

    def _batch_max_arcana(self):
        for _field_key, (f_type, widget) in self._inputs.items():
            if f_type == "arcana_card":
                spin, chk = widget
                spin.setValue(3)
                chk.setChecked(True)

    def _batch_max_aspects(self):
        for _field_key, (f_type, widget) in self._inputs.items():
            if f_type == "aspect_rank":
                widget.setValue(5)
            elif f_type == "weapon_unlock":
                widget.setChecked(True)

    def _batch_max_familiars(self):
        for _field_key, (f_type, widget) in self._inputs.items():
            if f_type == "familiar_rank":
                widget.setValue(5)
            elif f_type == "familiar_bool":
                widget.setChecked(True)

    def _batch_max_affinity(self):
        for _field_key, (f_type, widget) in self._inputs.items():
            if f_type == "gift_tier":
                widget.setValue(10)

    def _batch_unlock_incantations(self):
        for _field_key, (f_type, widget) in self._inputs.items():
            if f_type == "world_upgrade":
                widget.setChecked(True)

    def _batch_unlock_aspects(self):
        for _field_key, (f_type, widget) in self._inputs.items():
            if f_type in ("weapon_unlock", "world_upgrade"):
                widget.setChecked(True)


def launch_hades(parent=None):
    win = HadesEditorWindow(parent, game_key="hades")
    win.show()


def launch_hades2(parent=None):
    win = HadesEditorWindow(parent, game_key="hades2")
    win.show()