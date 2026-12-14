"""Post-update confirmation, changelog and guided What's New walkthrough."""
import html
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextBrowser,
    QFrame, QProgressBar
)


def _plain_release_items(markdown):
    items = []
    for line in str(markdown or "").splitlines():
        line = line.strip()
        if line.startswith("- "):
            value = line[2:].strip()
            if value:
                items.append(value)
    return items


def _where_to_find(item):
    value = item.lower()
    routes = (
        (("repair", "ticket", "device"), "Repair Tickets"),
        (("stock", "inventory", "product"), "Inventory"),
        (("sale", "pos", "receipt", "credit"), "Sales / Point of Sale"),
        (("invoice", "print", "receipt"), "Printing / Documents"),
        (("backup", "recovery", "restore"), "Database and Backup"),
        (("user", "role", "permission", "team"), "User Management / Role Permissions"),
        (("dashboard", "report", "insight"), "Dashboard / Reports"),
        (("sms", "message"), "Integrations"),
        (("theme", "appearance", "colour", "color"), "System Settings"),
        (("update", "upgrade", "version"), "Update Centre"),
    )
    for words, destination in routes:
        if any(word in value for word in words):
            return destination
    return "Explore the relevant workspace from the left navigation."


class WhatsNewDialog(QDialog):
    def __init__(self, marker, parent=None):
        super().__init__(parent)
        self.marker = marker
        self.items = _plain_release_items(marker.get("release_notes", ""))
        self.pages = []
        self.index = 0
        self.setWindowTitle("NextGen ERP | What's New")
        self.setMinimumSize(760, 560)
        self.resize(860, 640)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog { background:#0b1220; color:#edf3ff; }
            QLabel { color:#edf3ff; }
            QLabel#muted { color:#9aabc5; }
            QFrame#surface { background:#111d31; border:1px solid #263b59; border-radius:14px; }
            QTextBrowser { background:transparent; color:#dce7f7; border:0; font-size:11pt; }
            QPushButton { background:#1b2b45; color:#edf3ff; border:1px solid #355071; border-radius:8px; padding:10px 18px; font-weight:700; }
            QPushButton#primary { background:#3478f6; border-color:#3478f6; }
            QPushButton:disabled { color:#65758d; }
            QProgressBar { border:0; background:#1c2a40; border-radius:4px; height:7px; }
            QProgressBar::chunk { background:#39d9c2; border-radius:4px; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 22)
        root.setSpacing(14)
        brand = QLabel("⬡  NEXTGEN ERP  /  RELEASE UPDATE")
        brand.setStyleSheet("color:#69b6ff;font-size:9pt;font-weight:900;letter-spacing:1px;")
        root.addWidget(brand)
        self.heading = QLabel()
        self.heading.setWordWrap(True)
        self.heading.setStyleSheet("font-size:22pt;font-weight:900;")
        root.addWidget(self.heading)
        self.subheading = QLabel()
        self.subheading.setObjectName("muted")
        self.subheading.setWordWrap(True)
        root.addWidget(self.subheading)
        self.surface = QFrame()
        self.surface.setObjectName("surface")
        surface_layout = QVBoxLayout(self.surface)
        surface_layout.setContentsMargins(20, 18, 20, 18)
        self.content = QTextBrowser()
        self.content.setOpenExternalLinks(False)
        surface_layout.addWidget(self.content)
        root.addWidget(self.surface, 1)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        root.addWidget(self.progress)
        footer = QHBoxLayout()
        self.counter = QLabel()
        self.counter.setObjectName("muted")
        footer.addWidget(self.counter)
        footer.addStretch()
        self.back = QPushButton("Back")
        self.back.clicked.connect(self.previous_page)
        footer.addWidget(self.back)
        self.next = QPushButton("Next")
        self.next.setObjectName("primary")
        self.next.clicked.connect(self.next_page)
        footer.addWidget(self.next)
        root.addLayout(footer)

        version = html.escape(str(marker.get("version", "Updated")))
        installed = html.escape(str(marker.get("installed_at", "Just now")))
        count = html.escape(str(marker.get("verified_files", "—")))
        self.pages.append((
            "Update installed successfully",
            "The new application files were installed and checked before this screen appeared.",
            f"""<h2 style="color:#39d9c2">Your update is verified</h2>
            <p>NextGen ERP has started with the updated application.</p>
            <table cellspacing="10">
            <tr><td><b>Installed version</b></td><td>{version}</td></tr>
            <tr><td><b>Files installed and verified</b></td><td>{count}</td></tr>
            <tr><td><b>Installation time</b></td><td>{installed}</td></tr>
            </table>
            <p style="color:#9aabc5">This confirmation is shown after a successful update, not merely after downloading or opening the update package.</p>"""
        ))
        notes = str(marker.get("release_notes", "")).strip()
        note_html = self._markdown_html(notes) if notes else "<p>No release notes were included in this update package.</p>"
        self.pages.append((
            "Release changelog",
            "A summary of the changes included in this installed release.",
            note_html
        ))
        if self.items:
            for number, item in enumerate(self.items, 1):
                safe_item = html.escape(item)
                destination = html.escape(_where_to_find(item))
                self.pages.append((
                    f"What's new · {number:02d}",
                    "A short guided tour of this release. You can revisit the relevant workspace after finishing.",
                    f"""<div style="color:#69b6ff;font-weight:800;font-size:10pt">WHAT CHANGED</div>
                    <h2 style="color:#f1f6ff">{safe_item}</h2>
                    <hr style="border:0;border-top:1px solid #263b59">
                    <div style="color:#39d9c2;font-weight:800">WHERE TO EXPLORE IT</div>
                    <p>{destination}</p>"""
                ))
        else:
            self.pages.append((
                "Explore your updated system",
                "Your updated workspaces are ready.",
                "<h2>You're all set.</h2><p>Explore your enabled modules from the left navigation. Your business records and settings remain in place.</p>"
            ))
        self._render()

    @staticmethod
    def _markdown_html(markdown):
        blocks = []
        in_list = False
        for raw in markdown.splitlines():
            line = raw.strip()
            if not line:
                if in_list:
                    blocks.append("</ul>")
                    in_list = False
                continue
            if line.startswith("#"):
                if in_list:
                    blocks.append("</ul>")
                    in_list = False
                level = min(3, len(line) - len(line.lstrip("#")))
                blocks.append(f"<h{level} style='color:#69b6ff'>{html.escape(line[level:].strip())}</h{level}>")
            elif line.startswith("- "):
                if not in_list:
                    blocks.append("<ul>")
                    in_list = True
                blocks.append(f"<li>{html.escape(line[2:])}</li>")
            else:
                if in_list:
                    blocks.append("</ul>")
                    in_list = False
                blocks.append(f"<p>{html.escape(line)}</p>")
        if in_list:
            blocks.append("</ul>")
        return "".join(blocks)

    def _render(self):
        title, subtitle, body = self.pages[self.index]
        self.heading.setText(title)
        self.subheading.setText(subtitle)
        self.content.setHtml(body)
        self.progress.setMaximum(len(self.pages))
        self.progress.setValue(self.index + 1)
        self.counter.setText(f"STEP {self.index + 1} OF {len(self.pages)}")
        self.back.setEnabled(self.index > 0)
        final = self.index == len(self.pages) - 1
        self.next.setText("Finish" if final else "Next")
    
    def previous_page(self):
        if self.index > 0:
            self.index -= 1
            self._render()

    def next_page(self):
        if self.index < len(self.pages) - 1:
            self.index += 1
            self._render()
        else:
            self.accept()


def show_pending_update(app_data_dir):
    """Show the first-login update walkthrough; retain it if the user closes early."""
    marker_path = Path(app_data_dir) / "pending_whats_new.json"
    if not marker_path.is_file():
        return False
    try:
        marker = json.loads(marker_path.read_text(encoding="utf-8-sig"))
        if not isinstance(marker, dict) or marker.get("status") != "installed":
            return False
    except (OSError, ValueError, TypeError):
        return False
    dialog = WhatsNewDialog(marker)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return False
    try:
        marker_path.unlink()
    except OSError:
        # The dialog can still be completed; a leftover marker only means it may
        # be shown again at the next sign-in.
        pass
    return True
