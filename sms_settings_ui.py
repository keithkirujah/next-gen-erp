"""Africa's Talking SMS configuration dialog."""
from PySide6.QtWidgets import QDialog,QVBoxLayout,QFormLayout,QComboBox,QLineEdit,QCheckBox,QTextEdit,QLabel,QHBoxLayout,QPushButton,QMessageBox,QTableWidget,QTableWidgetItem
from sms_service import get_settings,save_settings,send_sms,retry_pending,history

class SMSSettingsDialog(QDialog):
    def __init__(self,store,parent=None):
        super().__init__(parent); self.store=store
        self.setWindowTitle("SMS notifications · Africa's Talking")
        self.setMinimumWidth(560)
        root=QVBoxLayout(self); form=QFormLayout(); root.addLayout(form)
        cfg=get_settings(store)
        self.enabled=QCheckBox("Enable SMS notifications"); self.enabled.setChecked(cfg["enabled"]=="1")
        self.environment=QComboBox(); self.environment.addItem("Sandbox (testing)", "sandbox"); self.environment.addItem("Live (paid SMS)", "live")
        idx=self.environment.findData(cfg["environment"]); self.environment.setCurrentIndex(max(0,idx))
        self.username=QLineEdit(cfg["username"]); self.username.setPlaceholderText("sandbox or Live account username")
        self.environment.currentIndexChanged.connect(self._environment_changed)
        self.key=QLineEdit(); self.key.setEchoMode(QLineEdit.Password); self.key.setPlaceholderText("Paste API key here (stored protected on Windows)")
        self.sender=QLineEdit(cfg["sender_id"]); self.sender.setPlaceholderText("Optional approved sender ID (Live)")
        self.received=QCheckBox("Send SMS when device is received"); self.received.setChecked(cfg["notify_received"]=="1")
        self.ready=QCheckBox("Send SMS when device is ready"); self.ready.setChecked(cfg["notify_ready"]=="1")
        self.received_template=QTextEdit(); self.received_template.setPlainText(cfg["received_template"]); self.received_template.setMaximumHeight(82)
        self.ready_template=QTextEdit(); self.ready_template.setPlainText(cfg["ready_template"]); self.ready_template.setMaximumHeight(82)
        form.addRow(self.enabled); form.addRow("Environment",self.environment); form.addRow("Username",self.username); form.addRow("API key",self.key); form.addRow("Sender ID",self.sender); form.addRow(self.received); form.addRow("Received message",self.received_template); form.addRow(self.ready); form.addRow("Ready message",self.ready_template)
        note=QLabel("Sandbox uses the sandbox endpoint and username. Live messages may incur charges and may require an approved Sender ID. Message variables: {customer}, {device}, {ticket}, {balance}.")
        note.setWordWrap(True); root.addWidget(note)
        buttons=QHBoxLayout(); test=QPushButton("Test SMS"); retry=QPushButton("Retry queued"); hist=QPushButton("SMS history"); save=QPushButton("Save settings"); cancel=QPushButton("Cancel"); buttons.addWidget(test); buttons.addWidget(retry); buttons.addWidget(hist); buttons.addStretch(); buttons.addWidget(save); buttons.addWidget(cancel); root.addLayout(buttons)
        retry.clicked.connect(self.retry_queue); hist.clicked.connect(self.show_history)
        test.clicked.connect(self.test_sms); save.clicked.connect(self.save); cancel.clicked.connect(self.reject)
    def _environment_changed(self,index):
        env=self.environment.currentData()
        if env=="sandbox":
            if not self.username.text().strip() or self.username.text().strip()=="sandbox": self.username.setText("sandbox")
        elif self.username.text().strip()=="sandbox":
            self.username.clear()
    def values(self):
        return {"enabled":"1" if self.enabled.isChecked() else "0","environment":self.environment.currentData(),"username":self.username.text().strip(),"api_key":self.key.text().strip(),"sender_id":self.sender.text().strip(),"notify_received":"1" if self.received.isChecked() else "0","notify_ready":"1" if self.ready.isChecked() else "0","received_template":self.received_template.toPlainText(),"ready_template":self.ready_template.toPlainText()}
    def save(self):
        values=self.values()
        if self.key.text().strip(): save_settings(self.store,values)
        else:
            # Preserve a previously saved protected key when leaving the password blank.
            values["api_key"]=self.store.setting("sms_at_api_key","")
            save_settings(self.store,values)
        QMessageBox.information(self,"SMS settings saved","Settings saved. The selected environment is "+values["environment"].upper()+".")
        self.accept()
    def retry_queue(self):
        self.save_settings_quietly()
        result=retry_pending(self.store)
        QMessageBox.information(self,"Queued SMS retry",f"Sent: {result['sent']}\nStill queued: {result['remaining']}")
    def save_settings_quietly(self):
        values=self.values()
        if self.key.text().strip(): save_settings(self.store,values)
        else:
            values["api_key"]=self.store.setting("sms_at_api_key","")
            save_settings(self.store,values)
    def show_history(self):
        rows=history(self.store)
        dlg=QDialog(self); dlg.setWindowTitle("SMS delivery history"); dlg.resize(760,420)
        layout=QVBoxLayout(dlg); table=QTableWidget(len(rows),6); table.setHorizontalHeaderLabels(["DATE","PHONE","ENVIRONMENT","STATUS","DETAIL","MESSAGE"])
        for r,row in enumerate(rows):
            values=[row["created_at"],row["phone"],row["environment"],row["status"],row["detail"],row["message"]]
            for col,value in enumerate(values): table.setItem(r,col,QTableWidgetItem(str(value)))
        table.horizontalHeader().setStretchLastSection(True); layout.addWidget(table)
        close=QPushButton("Close"); close.clicked.connect(dlg.accept); layout.addWidget(close); dlg.exec()
    def test_sms(self):
        values=self.values()
        if not values["api_key"]:
            QMessageBox.warning(self,"API key needed","Enter the API key first, then Save or Test.")
            return
        save_settings(self.store,values)
        phone,ok=__import__("PySide6.QtWidgets",fromlist=["QInputDialog"]).QInputDialog.getText(self,"Test SMS","Recipient phone (international format, e.g. +2547…):")
        if not ok or not phone.strip(): return
        result=send_sms(self.store,phone.strip(),"NextGen ERP SMS test. Environment: "+values["environment"].upper())
        QMessageBox.information(self,"SMS test result",result.get("status","Sent") if result.get("ok") else result.get("error","SMS failed"))
