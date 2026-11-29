"""Build a portable full-update ZIP for the in-app Update Centre.
Usage: python packaging/create_update_package.py --source dist/NextGenERP --version 2.1.0 --notes release_notes.md
"""
import argparse, hashlib, json, re, zipfile
from pathlib import Path

SAFE_EXTS={".py",".json",".svg",".png",".ico",".bat",".md",".exe",".dll",".pyd",".dat",".bin",".qm",".zip",".conf",".txt",".ttf",".woff",".jpg",".jpeg",".webp",".gif",".qss",".xml"}
SAFE_ROOTS={"assets","profiles","ui","modules","_internal"}
PROTECTED={"nextgen_erp.db","settings.json","workspace.db","system.db","secrets.json"}
MAIN_EXES={"nextgenerp.exe","nextgen erp.exe","nextgen-erp.exe"}

def make_package(source, version, output, notes=""):
    source=Path(source).resolve(); output=Path(output).resolve()
    if not source.is_dir(): raise ValueError("Source must be the built application folder (e.g. dist/NextGenERP).")
    if not re.fullmatch(r"[0-9A-Za-z.+_-]{1,40}",version): raise ValueError("Version must be a simple release label.")
    entries=[]
    for p in source.rglob("*"):
        if not p.is_file(): continue
        rel=p.relative_to(source).as_posix()
        if rel.startswith(".") or p.name.lower() in PROTECTED or p.suffix.lower()==".db": continue
        if p.suffix.lower() not in SAFE_EXTS and not rel.startswith("_internal/"): continue
        parts=Path(rel).parts
        if len(parts)>1 and parts[0].lower() not in SAFE_ROOTS: continue
        entries.append((rel,p.read_bytes()))
    if not entries: raise ValueError("No allowed application files found in source folder.")
    launchers={rel for rel,data in entries if Path(rel).name.lower() in MAIN_EXES and len(Path(rel).parts)==1}
    if not launchers: raise ValueError("Full update requires the NextGen ERP launcher in the source root (NextGenERP.exe, Next Gen ERP.exe, or NextGen-ERP.exe).")
    manifest={"package_type":"full_update","version":version,"files":{rel:hashlib.sha256(data).hexdigest() for rel,data in entries},"release_notes":notes,"launcher_files":sorted(launchers)}
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        z.writestr("update_manifest.json",json.dumps(manifest,indent=2))
        z.writestr("release_notes.md",notes or f"NextGen ERP {version} update.")
        for rel,data in entries:z.writestr("payload/"+rel,data)
    print(f"Created {output} ({len(entries)} files, {output.stat().st_size:,} bytes)")
    print("Business database, settings and user backup folders were excluded.")
    return output

if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Create a hash-verified NextGen ERP in-app update ZIP.")
    parser.add_argument("--source",required=True,help="Built app folder, such as dist/NextGenERP")
    parser.add_argument("--version",required=True,help="Release version, e.g. 2.1.0")
    parser.add_argument("--output",required=True,help="Output update ZIP path")
    parser.add_argument("--notes",default="",help="Release notes text or path to a Markdown file")
    args=parser.parse_args()
    notes=args.notes
    note_path=Path(notes)
    if notes and note_path.is_file():notes=note_path.read_text(encoding="utf-8")
    make_package(args.source,args.version,args.output,notes)
