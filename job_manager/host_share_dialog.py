"""Dialogs for exporting and importing shareable ``.pmejhst`` host bundles."""

from __future__ import annotations

from typing import Dict, List, Mapping, Optional, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from .host_share import ASKABLE_HOST_FIELDS, PromptSpec
from .models import HostProfile, SubmitPreset
from .theme import apply_theme


class HostExportDialog(QDialog):
    """Choose what to include and which fields become ``{{ASK}}`` on export."""

    def __init__(
        self,
        host: HostProfile,
        presets: Sequence[SubmitPreset],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Export host - {host.name}")
        apply_theme(self)
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)

        intro = QLabel(
            "Export this host profile as a .pmejhst file to share with others. "
            "Local paths and credentials (SSH key paths, Job Server keys, mirror paths) "
            "are always omitted."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        form = QFormLayout()
        self.txt_description = QLineEdit()
        self.txt_description.setPlaceholderText(
            "Optional note shown when someone imports this file"
        )
        form.addRow("Description", self.txt_description)
        layout.addLayout(form)

        self.chk_include_presets = QCheckBox(f"Include presets for this host ({len(presets)})")
        self.chk_include_presets.setChecked(bool(presets))
        self.chk_include_presets.setEnabled(bool(presets))
        layout.addWidget(self.chk_include_presets)

        ask_box = QGroupBox("Ask on import (replace with {{ASK}})")
        ask_layout = QVBoxLayout(ask_box)
        ask_hint = QLabel(
            "Ticked fields are written as {{ASK}} so the importer is prompted for their "
            "own value. Blank fields stay blank without prompting. You can also edit the "
            "exported file to use {{ASK:Label}} or {{ASK:Label|default}} inside any text."
        )
        ask_hint.setWordWrap(True)
        ask_layout.addWidget(ask_hint)

        self._ask_checks: Dict[str, QCheckBox] = {}
        host_dict = host.to_dict()
        for field_name, label in ASKABLE_HOST_FIELDS:
            current_value = str(host_dict.get(field_name) or "").strip()
            text = f"{label} ({current_value})" if current_value else f"{label} (blank)"
            chk = QCheckBox(text)
            chk.setChecked(False)
            self._ask_checks[field_name] = chk
            ask_layout.addWidget(chk)
        layout.addWidget(ask_box)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        box.button(QDialogButtonBox.StandardButton.Ok).setText("Export...")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        layout.addWidget(box)

    def include_presets(self) -> bool:
        return bool(self.chk_include_presets.isEnabled() and self.chk_include_presets.isChecked())

    def description(self) -> str:
        return self.txt_description.text().strip()

    def ask_fields(self) -> List[str]:
        return [name for name, chk in self._ask_checks.items() if chk.isChecked()]


class HostImportPromptDialog(QDialog):
    """Collect values for every ``{{ASK...}}`` placeholder in a ``.pmejhst`` file."""

    def __init__(
        self,
        bundle: Mapping[str, object],
        prompts: Sequence[PromptSpec],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        host_name = str(
            (bundle.get("host") or {}).get("name")
            if isinstance(bundle.get("host"), Mapping)
            else ""
        ).strip()
        self.setWindowTitle(f"Import host - {host_name}" if host_name else "Import host profile")
        apply_theme(self)
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)

        description = str(bundle.get("description") or "").strip()
        if description:
            lbl_desc = QLabel(description)
            lbl_desc.setWordWrap(True)
            lbl_desc.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(lbl_desc)

        hint = QLabel("Fill in the values requested by this host profile:")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        form = QFormLayout()
        self._inputs: Dict[str, QLineEdit] = {}
        for spec in prompts:
            edit = QLineEdit(spec.default)
            if spec.locations:
                edit.setToolTip("Used in: " + ", ".join(spec.locations))
            form.addRow(spec.label, edit)
            self._inputs[spec.key] = edit
        layout.addLayout(form)

        box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        box.button(QDialogButtonBox.StandardButton.Ok).setText("Import")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        layout.addWidget(box)

        if prompts:
            self._inputs[prompts[0].key].setFocus()

    def answers(self) -> Dict[str, str]:
        return {key: edit.text().strip() for key, edit in self._inputs.items()}
