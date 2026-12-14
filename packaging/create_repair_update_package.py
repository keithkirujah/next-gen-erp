"""Create the standalone NextGen ERP repair-and-update ZIP."""
import argparse, hashlib, json, zipfile
from pathlib import Path
EXCLUDED={"nextgen_erp.db","settings.json","workspace.db","system.db","secrets.json"}
def _latest_release_notes(changelog):
    path=Path(changelog)
    if not path.is_file():
        return "## What's new\n- Your NextGen ERP application has been updated."
    lines=path.read_text(encoding="utf-8-sig").splitlines()
    section=[]
    started=False
    for line in lines:
        if line.startswith("#"):
            if started:
                break
            started=True
        if started:
            section.append(line)
    return "\n".join(section).strip() or "## What's new\n- Your NextGen ERP application has been updated."


def build(source,version,output,runner,changelog="CHANGELOG.md"):
    source=Path(source).resolve(); output=Path(output).resolve(); runner=Path(runner).resolve()
    if not source.is_dir() or not (source/"NextGen ERP.exe").is_file():
        raise ValueError("Expected built application folder with NextGen ERP.exe.")
    files={}; payload=[]
    for p in sorted(source.rglob("*")):
        if not p.is_file(): continue
        rel=p.relative_to(source).as_posix()
        if p.name.lower() in EXCLUDED or p.suffix.lower()==".db": continue
        data=p.read_bytes(); files[rel]=hashlib.sha256(data).hexdigest(); payload.append((rel,data))
    if not payload: raise ValueError("No application payload files found.")
    manifest={"package_type":"repair_and_update","version":version,"files":files,"release_notes":_latest_release_notes(changelog)}
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        z.write(runner/"RUN_REPAIR_AND_UPDATE.bat","RUN_REPAIR_AND_UPDATE.bat")
        z.write(runner/"RepairAndUpdate.ps1","RepairAndUpdate.ps1")
        z.writestr("repair_manifest.json",json.dumps(manifest,indent=2))
        z.writestr("README.txt","Extract this ZIP, close NextGen ERP, run RUN_REPAIR_AND_UPDATE.bat, approve the single Administrator prompt, then select the folder containing the existing ERP launcher. Business databases and settings are excluded. Backups are stored in %APPDATA%\\NextGenERP\\repair_update_backups.")
        for rel,data in payload: z.writestr("payload/"+rel,data)
    with zipfile.ZipFile(output) as z:
        bad=z.testzip()
        if bad: raise ValueError("ZIP CRC failed: "+bad)
        names=set(z.namelist())
        for required in ("RUN_REPAIR_AND_UPDATE.bat","RepairAndUpdate.ps1","repair_manifest.json","payload/NextGen ERP.exe"):
            if required not in names: raise ValueError("Missing required entry: "+required)
        check=json.loads(z.read("repair_manifest.json"))
        for rel,digest in check["files"].items():
            if hashlib.sha256(z.read("payload/"+rel)).hexdigest()!=digest: raise ValueError("SHA-256 failed: "+rel)
    print(f"Verified {output}: {len(payload)} payload files.")
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",required=True); ap.add_argument("--version",required=True)
    ap.add_argument("--runner",required=True); ap.add_argument("--output",required=True); ap.add_argument("--changelog",default="CHANGELOG.md")
    a=ap.parse_args(); build(a.source,a.version,a.output,a.runner,a.changelog)
