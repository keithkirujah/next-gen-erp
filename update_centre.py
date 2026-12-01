"""NextGen ERP update centre: integrity checks, staged install, splash, and rollback."""
import json, hashlib, os, re, subprocess, tempfile, zipfile, sys
from pathlib import Path
from datetime import datetime
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog, QListWidget, QMessageBox, QPlainTextEdit, QProgressBar, QInputDialog
from PySide6.QtCore import QTimer

CURRENT_VERSION = "2.0.0-dev"
MAX_PACKAGE_BYTES = 350 * 1024 * 1024
MAX_UNPACKED_BYTES = 900 * 1024 * 1024
SAFE_ROOTS = {"assets", "profiles", "ui", "modules", "_internal"}
SAFE_EXTS = {".py", ".json", ".svg", ".png", ".ico", ".bat", ".md", ".exe", ".dll", ".pyd", ".dat", ".bin", ".qm", ".zip", ".conf", ".txt", ".ttf", ".woff", ".jpg", ".jpeg", ".webp", ".gif", ".qss", ".xml"}
PROTECTED = {"nextgen_erp.db", "settings.json", "workspace.db", "system.db", "secrets.json"}
BACKUP_HOME = Path(os.getenv("APPDATA", str(Path.home()))) / "NextGenERP" / "update_backups"

def _safe_rel(path):
    normalized = str(path).replace("\\", "/")
    p = Path(normalized)
    return not p.is_absolute() and ".." not in p.parts and not p.drive and not normalized.startswith("/") and bool(normalized.strip()) and ":" not in normalized

def inspect_package(package):
    package = Path(package)
    if package.stat().st_size > MAX_PACKAGE_BYTES: raise ValueError("Update package exceeds 350 MB.")
    with zipfile.ZipFile(package) as z:
        infos=z.infolist()
        if len(infos)>12000: raise ValueError("Package contains too many files.")
        if sum(i.file_size for i in infos)>MAX_UNPACKED_BYTES: raise ValueError("Package expands beyond the 900 MB safety limit.")
        names=z.namelist()
        if len(names)!=len(set(names)): raise ValueError("Package contains duplicate paths.")
        if "update_manifest.json" not in names: raise ValueError("This is not a NextGen ERP update package (manifest missing).")
        manifest=json.loads(z.read("update_manifest.json").decode("utf-8"))
        if manifest.get("package_type")!="full_update": raise ValueError("Unsupported package type. Only full application updates are supported.")
        version=str(manifest.get("version","")).strip()
        if not re.fullmatch(r"[0-9A-Za-z.+_-]{1,40}",version): raise ValueError("Invalid version label.")
        files=manifest.get("files")
        if not isinstance(files,dict) or not files: raise ValueError("Manifest must list files and SHA-256 hashes.")
        # Normalize common packager variants: some manifests mistakenly include the
        # payload/ prefix, and Windows builds may name the launcher with spaces.
        normalized_files={}
        for raw_rel,digest in files.items():
            rel=str(raw_rel).replace("\\","/")
            while rel.startswith("./"): rel=rel[2:]
            if rel.lower().startswith("payload/"): rel=rel[8:]
            if rel in normalized_files: raise ValueError("Duplicate normalized package path: "+rel)
            normalized_files[rel]=digest
        main_exes={"nextgenerp.exe","nextgen erp.exe","nextgen-erp.exe"}
        if not any(Path(rel).name.lower() in main_exes for rel in normalized_files):
            raise ValueError("Full update package must include the NextGen ERP application executable.")
        verified=[]
        for rel,digest in normalized_files.items():
            if not _safe_rel(rel): raise ValueError("Unsafe package path: "+str(rel))
            rp=Path(rel)
            root_exe=(len(rp.parts)==1 and rp.name.lower() in main_exes)
            if (rp.suffix.lower() not in SAFE_EXTS and rp.parts[0].lower()!="_internal") or rp.name.lower() in PROTECTED or rp.suffix.lower()==".db": raise ValueError("Protected or unsupported file: "+str(rel))
            if len(rp.parts)>1 and rp.parts[0].lower() not in SAFE_ROOTS: raise ValueError("Path outside permitted application folders: "+str(rel))
            if len(rp.parts)==1 and not root_exe and rp.suffix.lower() not in {".md",".txt",".json",".ico"}: raise ValueError("Unsupported file at application root: "+str(rel))
            payload="payload/"+rel
            if payload not in names: raise ValueError("Missing payload file: "+str(rel))
            data=z.read(payload)
            if not isinstance(digest,str) or hashlib.sha256(data).hexdigest().lower()!=digest.lower(): raise ValueError("SHA-256 mismatch: "+str(rel))
            verified.append((rel,data))
        notes=z.read("release_notes.md").decode("utf-8",errors="replace") if "release_notes.md" in names else str(manifest.get("release_notes",""))
        return manifest,verified,notes

def _psq(s): return "'" + str(s).replace("'","''") + "'"

def _spawn_splash(stage, app_root, records, backup, mode, launch):
    """Records contain relative path, staged source, backup source, existed-before flag."""
    packed=json.dumps([{"rel":row[0],"src":str(row[1]),"dst":str(Path(app_root)/row[0]),"bak":str(row[2]),"existed":bool(row[3]),"restore_exists":bool(row[4]) if len(row)>4 else bool(row[3]),"sha256":hashlib.sha256((Path(app_root)/row[0]).read_bytes()).hexdigest() if row[3] and (Path(app_root)/row[0]).is_file() else ""} for row in records])
    ps=r'''
$ErrorActionPreference="Stop"
$readyPath=$PSCommandPath+".elevation-ready"
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
$isAdmin=$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if(-not $isAdmin){ throw "The update helper was started without an Administrator token. Windows elevation did not complete." }
# Python launches this script directly with the Windows runas verb when needed.
# This avoids a nested PowerShell Start-Process hand-off and guarantees one UAC prompt.
Set-Content -LiteralPath $readyPath -Value "approved" -Encoding ASCII
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$items=ConvertFrom-Json -InputObject __ITEMS__; $mode=__MODE__; $start=__START__; $backup=__BACKUP__; $ownerPid=__OWNER_PID__
$f=New-Object Windows.Forms.Form; $f.FormBorderStyle="None"; $f.StartPosition="CenterScreen"; $f.Size=New-Object Drawing.Size(700,390); $f.BackColor=[Drawing.Color]::FromArgb(13,20,35); $f.TopMost=$true; $f.ShowInTaskbar=$false
$brand=New-Object Windows.Forms.Label; $brand.Text="⬡  NEXTGEN ERP"; $brand.Font=New-Object Drawing.Font("Segoe UI",17,[Drawing.FontStyle]::Bold); $brand.ForeColor=[Drawing.Color]::FromArgb(92,180,255); $brand.Location=New-Object Drawing.Point(34,28); $brand.AutoSize=$true; $f.Controls.Add($brand)
$tag=New-Object Windows.Forms.Label; $tag.Text="BUSINESS OPERATIONS, EVOLVING"; $tag.Font=New-Object Drawing.Font("Segoe UI",8,[Drawing.FontStyle]::Bold); $tag.ForeColor=[Drawing.Color]::FromArgb(120,143,173); $tag.Location=New-Object Drawing.Point(37,61); $tag.AutoSize=$true; $f.Controls.Add($tag)
$title=New-Object Windows.Forms.Label; $title.Text="Your system is getting better."; $title.Font=New-Object Drawing.Font("Segoe UI",15,[Drawing.FontStyle]::Bold); $title.ForeColor=[Drawing.Color]::White; $title.Location=New-Object Drawing.Point(34,94); $title.AutoSize=$true; $f.Controls.Add($title)
$stat=New-Object Windows.Forms.Label; $stat.Text="Preparing a safe change..."; $stat.Font=New-Object Drawing.Font("Segoe UI",10); $stat.ForeColor=[Drawing.Color]::FromArgb(195,208,226); $stat.Location=New-Object Drawing.Point(36,260); $stat.Size=New-Object Drawing.Size(480,28); $f.Controls.Add($stat)
$bar=New-Object Windows.Forms.ProgressBar; $bar.Location=New-Object Drawing.Point(36,300); $bar.Size=New-Object Drawing.Size(590,12); $bar.Style="Continuous"; $bar.Maximum=[Math]::Max(1,$items.Count); $f.Controls.Add($bar)
$pct=New-Object Windows.Forms.Label; $pct.Text="0%"; $pct.Font=New-Object Drawing.Font("Segoe UI",9,[Drawing.FontStyle]::Bold); $pct.ForeColor=[Drawing.Color]::FromArgb(94,180,255); $pct.Location=New-Object Drawing.Point(635,296); $pct.Size=New-Object Drawing.Size(40,22); $f.Controls.Add($pct)
$foot=New-Object Windows.Forms.Label; $foot.Text="Verified files   •   Recovery point   •   Business data protected"; $foot.Font=New-Object Drawing.Font("Segoe UI",8); $foot.ForeColor=[Drawing.Color]::FromArgb(110,132,160); $foot.Location=New-Object Drawing.Point(36,344); $foot.AutoSize=$true; $f.Controls.Add($foot)
$features=@(@("01","SALES & POS"),@("02","INVENTORY"),@("03","REPAIRS"),@("04","REPORTS"),@("05","TEAM WORKSPACES"))
$x=36;foreach($feature in $features){$panel=New-Object Windows.Forms.Panel;$panel.Location=New-Object Drawing.Point($x,180);$panel.Size=New-Object Drawing.Size(116,58);$panel.BackColor=[Drawing.Color]::FromArgb(24,42,67);$f.Controls.Add($panel);$number=New-Object Windows.Forms.Label;$number.Text=$feature[0];$number.Font=New-Object Drawing.Font("Segoe UI",8,[Drawing.FontStyle]::Bold);$number.ForeColor=[Drawing.Color]::FromArgb(92,180,255);$number.Location=New-Object Drawing.Point(10,7);$number.AutoSize=$true;$panel.Controls.Add($number);$name=New-Object Windows.Forms.Label;$name.Text=$feature[1];$name.Font=New-Object Drawing.Font("Segoe UI",8,[Drawing.FontStyle]::Bold);$name.ForeColor=[Drawing.Color]::White;$name.Location=New-Object Drawing.Point(10,30);$name.AutoSize=$true;$panel.Controls.Add($name);$x+=124}
$f.Show(); $f.Refresh()
try {
 if($ownerPid -gt 0){$wait=0;while(Get-Process -Id $ownerPid -ErrorAction SilentlyContinue){$stat.Text="Waiting for NextGen ERP to close safely...";$f.Refresh();Start-Sleep -Seconds 1;$wait++;if($wait -gt 120){throw "The original NextGen ERP process (PID $ownerPid) did not close within 120 seconds. No update files were installed."}}}
 $changed=@()
 if($mode -eq "install" -or $mode -eq "rollback"){ $stat.Text="Creating and verifying recovery point..."; $f.Refresh(); New-Item -ItemType Directory -Force -Path $backup|Out-Null; foreach($x in $items){if($x.existed){New-Item -ItemType Directory -Force -Path (Split-Path $x.bak)|Out-Null;Copy-Item -LiteralPath $x.dst -Destination $x.bak -Force;if($x.sha256){$actual=(Get-FileHash -LiteralPath $x.bak -Algorithm SHA256).Hash;if($actual -ne $x.sha256){throw "Recovery backup verification failed: $($x.rel)"}}}}}
 $n=0;foreach($x in $items){$n++;$bar.Value=$n;$pct.Text=([Math]::Round(($n/$items.Count)*100)).ToString()+"%";$stat.Text="$n / $($items.Count)  ·  $($x.rel)";$f.Refresh();$changed += $x;if($mode -eq "install"){New-Item -ItemType Directory -Force -Path (Split-Path $x.dst)|Out-Null;Copy-Item -LiteralPath $x.src -Destination $x.dst -Force}else{if($x.restore_exists -and (Test-Path -LiteralPath $x.src)){New-Item -ItemType Directory -Force -Path (Split-Path $x.dst)|Out-Null;Copy-Item -LiteralPath $x.src -Destination $x.dst -Force}elseif(Test-Path -LiteralPath $x.dst){Remove-Item -LiteralPath $x.dst -Force}}}
 $pct.Text="100%";$stat.Text="Completed successfully. Restarting NextGen ERP...";$title.Text="Update complete. Welcome back."; $f.Refresh();Start-Sleep -Milliseconds 1000;if($start -and (Test-Path -LiteralPath $start)){Start-Process -FilePath $start}
} catch {
 $stat.Text="A problem occurred. Restoring previous files...";$title.Text="Recovery mode activated";$f.Refresh();foreach($x in $changed){try{if($x.existed -and (Test-Path -LiteralPath $x.bak)){New-Item -ItemType Directory -Force -Path (Split-Path $x.dst)|Out-Null;Copy-Item -LiteralPath $x.bak -Destination $x.dst -Force}elseif(Test-Path -LiteralPath $x.dst){Remove-Item -LiteralPath $x.dst -Force}}catch{}}
 $_|Out-String|Set-Content -Path (Join-Path $env:TEMP "NextGenERP_update_error.log");$stat.Text="Rollback complete. The previous application files were restored.";$title.Text="Your stable version is back."; $f.Refresh();[Windows.Forms.MessageBox]::Show("The update did not complete. Previous application files were restored. Business data was not changed.","NextGen ERP recovery","OK","Warning")|Out-Null;Start-Sleep -Milliseconds 800;if($start -and (Test-Path -LiteralPath $start)){Start-Process -FilePath $start}
}
$f.Close()
'''
    ps=ps.replace("__ITEMS__",_psq(packed)).replace("__MODE__",_psq(mode)).replace("__START__",_psq(launch)).replace("__BACKUP__",_psq(backup)).replace("__OWNER_PID__",str(os.getpid()))
    file=Path(stage)/"NextGenERP_Update.ps1"; file.write_text(ps,encoding="utf-8")
    # Ask for elevation before closing the ERP. The helper writes its handshake
    # whether it was already elevated or successfully launched through UAC.
    ready=Path(str(file)+".elevation-ready")
    try: ready.unlink()
    except FileNotFoundError: pass
    # Use ShellExecuteW's native "runas" verb for the UAC hand-off. Starting
    # an unelevated PowerShell first and asking it to Start-Process another
    # PowerShell can lose the elevation handshake on some Windows installations.
    import ctypes
    import shutil
    powershell=shutil.which("powershell.exe") or str(Path(os.environ.get("SystemRoot",r"C:\\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe")
    parameters=subprocess.list2cmdline(["-NoProfile","-ExecutionPolicy","Bypass","-WindowStyle","Hidden","-File",str(file)])
    already_admin=False
    try: already_admin=bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception: pass
    if already_admin:
        proc=subprocess.Popen(
            [powershell,"-NoProfile","-ExecutionPolicy","Bypass","-WindowStyle","Hidden","-File",str(file)],
            cwd=str(stage),creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)
        )
    else:
        result=ctypes.windll.shell32.ShellExecuteW(None,"runas",powershell,parameters,str(stage),0)
        if result<=32:
            detail="Windows refused the Administrator hand-off (ShellExecute error "+str(result)+")."
            if result==5: detail="Windows denied or cancelled the Administrator hand-off."
            raise RuntimeError(detail+" No application files were changed; the ERP will remain open.")
        proc=None
    deadline=__import__("time").monotonic()+90
    while __import__("time").monotonic()<deadline:
        if ready.is_file():
            result=ready.read_text(encoding="ascii",errors="ignore").strip()
            try: ready.unlink()
            except OSError: pass
            if result!="approved":
                raise RuntimeError("Windows Administrator permission was declined. No application files were changed; the ERP will remain open.")
            return
        if proc is not None and proc.poll() is not None:
            raise RuntimeError("The Windows update helper exited before confirming Administrator permission (exit code "+str(proc.returncode)+"). No application files were changed; the ERP will remain open.")
        __import__("time").sleep(0.2)
    try:
        proc.terminate()
    except Exception:
        pass
    raise RuntimeError("Windows did not complete the Administrator permission prompt within 90 seconds. The helper was stopped; no update files were installed and the ERP will remain open.")

class UpdateCentreDialog(QDialog):
    def __init__(self,parent=None,app_root=None,launcher=None):
        frozen=bool(getattr(sys,"frozen",False))
        self.app_root=Path(app_root or (Path(sys.executable).resolve().parent if frozen else Path(__file__).resolve().parent))
        self.launcher=Path(launcher or (Path(sys.executable).resolve() if frozen else self.app_root/"START_ERP.bat"))
        super().__init__(parent);self.setWindowTitle("NextGen ERP · Update Centre");self.setMinimumSize(820,600);self.resize(900,680)
        root=QVBoxLayout(self);root.setContentsMargins(24,22,24,20);root.setSpacing(12)
        hero=QLabel("<h1>Update Centre</h1><p>Upgrade without uninstalling. Business records, settings and workspaces remain in place.</p>");hero.setWordWrap(True);root.addWidget(hero)
        self.status=QLabel("● Ready · "+CURRENT_VERSION);self.status.setStyleSheet("font-weight:700;padding:9px;");root.addWidget(self.status)
        split=QHBoxLayout();self.files=QListWidget();self.files.setMinimumWidth(340);split.addWidget(self.files,1);self.notes=QPlainTextEdit();self.notes.setReadOnly(True);self.notes.setPlaceholderText("Release notes show here after validation.");split.addWidget(self.notes,2);root.addLayout(split,1)
        self.progress=QProgressBar();self.progress.setVisible(False);root.addWidget(self.progress)
        row=QHBoxLayout();self.pick=QPushButton("Select update ZIP…");self.install=QPushButton("Install update & restart");self.install.setObjectName("primary");self.install.setEnabled(False);self.rollback=QPushButton("Roll back…");self.close_btn=QPushButton("Close")
        row.addWidget(self.pick);row.addWidget(self.install);row.addWidget(self.rollback);row.addStretch();row.addWidget(self.close_btn);root.addLayout(row)
        self.pick.clicked.connect(self.pick_package);self.install.clicked.connect(self.install_package);self.rollback.clicked.connect(self.rollback_version);self.close_btn.clicked.connect(self.reject);self.verified=None;self.refresh_backups()
    def refresh_backups(self):
        self.files.clear();self.files.addItem("CURRENT INSTALL · "+CURRENT_VERSION);backup_list=[]
        if BACKUP_HOME.exists():
            for p in BACKUP_HOME.iterdir():
                m=p/"rollback_manifest.json"
                if p.is_dir() and m.exists():
                    try:backup_list.append((p,json.loads(m.read_text(encoding="utf-8"))))
                    except Exception:pass
        backup_list.sort(key=lambda x:x[1].get("created_at",""),reverse=True)
        self.files.addItem("RECOVERY POINTS · "+str(len(backup_list)))
        for p,m in backup_list:self.files.addItem("↶ "+str(m.get("version_before","Stable version"))+" · "+str(m.get("created_at",""))+" · "+p.name)
        self.files.addItem("A recovery point is created automatically before every update.")
    def pick_package(self):
        path,_=QFileDialog.getOpenFileName(self,"Select update package","","NextGen ERP update (*.zip)")
        if not path:return
        try:manifest,files,notes=inspect_package(path)
        except Exception as e:QMessageBox.critical(self,"Package rejected",str(e));self.install.setEnabled(False);self.verified=None;return
        self.verified=(manifest,files,Path(path));self.files.clear();self.files.addItem("UPDATE READY · "+str(manifest.get("version"))+" · "+str(len(files))+" files")
        for rel,_ in files:self.files.addItem("  • "+rel)
        self.notes.setPlainText(notes or "No release notes provided.");self.status.setText("✓ SHA-256 checks passed. Publisher authenticity is not cryptographically verified.");self.install.setEnabled(True)
    def install_package(self):
        if not self.verified:return
        manifest,files,package=self.verified
        confirm=QMessageBox.question(self,"Upgrade safely",f"Install version {manifest.get('version')}?\\n\\n• {len(files)} application files update\\n• Current files saved to a recovery point first\\n• Business databases/settings are excluded\\n• Failed updates automatically restore old files",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if confirm!=QMessageBox.Yes:return
        try:
            stamp=datetime.now().strftime("%Y%m%d_%H%M%S");backup=BACKUP_HOME/("restore_"+stamp+"_"+str(os.getpid())+"_"+str(manifest["version"]));stage=Path(tempfile.mkdtemp(prefix="NextGenERP_update_",dir=os.getenv("TEMP",tempfile.gettempdir())));payload=stage/"payload";payload.mkdir();records=[]
            main_exes={"nextgenerp.exe","nextgen erp.exe","nextgen-erp.exe"}
            for rel,data in files:
                # Keep the installed launcher name stable (some existing installs use spaces).
                install_rel=rel
                if Path(rel).name.lower() in main_exes and self.launcher.suffix.lower()==".exe":
                    install_rel=self.launcher.name
                dest=payload/install_rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);current=self.app_root/install_rel;records.append((install_rel,dest,backup/install_rel,current.exists()))
            meta={"created_at":datetime.now().isoformat(timespec="seconds"),"version_before":CURRENT_VERSION,"version_after":str(manifest["version"]),"package_name":package.name,"files":[{"path":rel,"existed":ex,"sha256":hashlib.sha256((self.app_root/rel).read_bytes()).hexdigest() if ex else ""} for rel,src,bak,ex in records]}
            backup.mkdir(parents=True,exist_ok=True);(backup/"rollback_manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
            _spawn_splash(stage,self.app_root,records,backup,"install",str(self.launcher));QMessageBox.information(self,"Administrator permission granted","Windows Administrator permission has been approved once for this update. NextGen ERP will now close, then the branded updater will install and verify the files. You should not receive repeated permission prompts during this update.");self.accept();QTimer.singleShot(250,QApplication.instance().quit)
        except Exception as e:QMessageBox.critical(self,"Could not stage update",str(e))
    def rollback_version(self):
        options=[]
        if BACKUP_HOME.exists():
            for p in BACKUP_HOME.iterdir():
                m=p/"rollback_manifest.json"
                if p.is_dir() and m.exists():
                    try:options.append((p,json.loads(m.read_text(encoding="utf-8"))))
                    except Exception:pass
        options.sort(key=lambda x:x[1].get("created_at",""),reverse=True)
        if not options:QMessageBox.information(self,"No recovery point","There are no update recovery points yet.");return
        labels=[f"{m.get('version_before','Previous stable')} ← {m.get('version_after','Update')} · {m.get('created_at','')}" for p,m in options];choice,ok=QInputDialog.getItem(self,"Choose stable version","Restore application files from:",labels,0,False)
        if not ok:return
        folder,meta=options[labels.index(choice)];records=[]
        for entry in meta.get("files",[]):
            rel=entry.get("path","")
            if not _safe_rel(rel):QMessageBox.critical(self,"Recovery data invalid","Rollback manifest contains an unsafe path.");return
            saved=folder/rel
            if entry.get("existed") and not saved.is_file():QMessageBox.critical(self,"Recovery point incomplete",f"Missing saved file: {rel}");return
            if entry.get("existed") and entry.get("sha256"):
                if hashlib.sha256(saved.read_bytes()).hexdigest().lower()!=str(entry["sha256"]).lower():QMessageBox.critical(self,"Recovery point corrupted",f"Integrity check failed for {rel}. This backup will not be used.");return
            current_file=self.app_root/rel
            records.append((rel,saved,current_file,bool(current_file.is_file()),bool(entry.get("existed"))))
        if not records:QMessageBox.information(self,"Empty recovery point","This recovery point contains no application files.");return
        if QMessageBox.warning(self,"Confirm rollback",f"Restore files from {meta.get('version_before','the previous stable version')}?\\n\\nYour business data is not rolled back. A recovery point of the current version will be made first.",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        try:
            probe=self.app_root/(".nextgen_rollback_permission_test_"+str(os.getpid()))
            try:probe.write_text("ok",encoding="utf-8");probe.unlink()
            except OSError:QMessageBox.warning(self,"Windows permission required","This installation folder is protected. No files have been changed. Run NextGen ERP as Administrator, or use the per-user installation.");return
            stamp=datetime.now().strftime("%Y%m%d_%H%M%S");current=BACKUP_HOME/("rollback_current_"+stamp);current.mkdir(parents=True,exist_ok=True)
            # The splash backs up the currently installed files into this new recovery
            # point, then copies the selected recovery files into the installation.
            rollback_records=[(rel,restore_src,current/rel,current_exists,restore_exists) for rel,restore_src,current_file,current_exists,restore_exists in records]
            current_meta={"created_at":datetime.now().isoformat(timespec="seconds"),"version_before":CURRENT_VERSION,"version_after":"Rollback target "+str(meta.get("version_before")),"files":[{"path":rel,"existed":current_exists,"sha256":hashlib.sha256(current_file.read_bytes()).hexdigest() if current_exists else ""} for rel,restore_src,current_file,current_exists,restore_exists in records]}
            (current/"rollback_manifest.json").write_text(json.dumps(current_meta,indent=2),encoding="utf-8")
            stage=Path(tempfile.mkdtemp(prefix="NextGenERP_rollback_",dir=os.getenv("TEMP",tempfile.gettempdir())))
            _spawn_splash(stage,self.app_root,rollback_records,current,"rollback",str(self.launcher))
            QMessageBox.information(self,"Rollback staged","The recovery process will restore the selected application files and relaunch NextGen ERP. Business data remains unchanged.")
            self.accept();QTimer.singleShot(250,QApplication.instance().quit)
        except Exception as e:QMessageBox.critical(self,"Rollback could not be staged",str(e))
