"""Africa's Talking SMS integration for NextGen ERP. Secrets are DPAPI-protected on Windows."""
from __future__ import annotations
import json, urllib.parse, urllib.request, urllib.error, re
from datetime import datetime
from secret_store import protect, unprotect

SETTINGS_PREFIX = "sms_at_"
DEFAULTS = {
    "enabled": "0", "environment": "sandbox", "username": "sandbox",
    "api_key": "", "sender_id": "", "notify_received": "1", "notify_ready": "1",
    "received_template": "Hi {customer}, we have received your {device} for service. Ticket: {ticket}. We will notify you when it is ready. Thank you.",
    "ready_template": "Good news {customer}! Your {device} (Ticket {ticket}) is ready for collection. Balance: {balance}. Please present your ticket. Thank you.",
}

def get_settings(store):
    return {key: store.setting(SETTINGS_PREFIX+key, default) for key,default in DEFAULTS.items()}

def save_settings(store, values):
    for key, default in DEFAULTS.items():
        value = str(values.get(key, default))
        if key == "api_key":
            value = protect(value) if not value.startswith(("dpapi:","plain:")) else value
        store.set_setting(SETTINGS_PREFIX+key, value)

def get_api_key(store):
    return unprotect(store.setting(SETTINGS_PREFIX+"api_key", ""))

def normalize_phone(phone):
    text=re.sub(r"[\\s().-]","",str(phone or ""))
    if text.startswith("00"): text="+"+text[2:]
    if text.startswith("0") and len(text)>=9: text="+254"+text[1:]
    elif text.startswith("254"): text="+"+text
    elif text.startswith("7") or text.startswith("1"): text="+254"+text
    return text

def _ensure_tables(store):
    conn=store.workspace_conn
    conn.execute("""CREATE TABLE IF NOT EXISTS sms_history(
        id INTEGER PRIMARY KEY, phone TEXT NOT NULL, message TEXT NOT NULL, environment TEXT NOT NULL,
        status TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', message_id TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS sms_queue(
        id INTEGER PRIMARY KEY, phone TEXT NOT NULL, message TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '', queued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit()

def _log(store, phone, message, cfg, status, detail="", message_id=""):
    _ensure_tables(store)
    store.workspace_conn.execute("INSERT INTO sms_history(phone,message,environment,status,detail,message_id) VALUES(?,?,?,?,?,?)",
        (str(phone),str(message)[:1600],cfg.get("environment","sandbox"),status,str(detail)[:1000],str(message_id)))
    store.workspace_conn.commit()

def _send_once(store, phone, message, timeout=12):
    cfg=get_settings(store); key=get_api_key(store); phone=normalize_phone(phone)
    if cfg["enabled"]!="1": return {"ok":False,"error":"SMS integration is disabled"}
    if not key or not phone: return {"ok":False,"error":"API key and customer phone number are required"}
    username=cfg["username"].strip() or ("sandbox" if cfg["environment"]=="sandbox" else "")
    if not username: return {"ok":False,"error":"Africa's Talking Live username is required"}
    url="https://api.sandbox.africastalking.com/version1/messaging" if cfg["environment"]=="sandbox" else "https://api.africastalking.com/version1/messaging"
    data={"username":username,"to":phone,"message":str(message)}
    if cfg["sender_id"].strip() and cfg["environment"]=="live": data["from"]=cfg["sender_id"].strip()
    request=urllib.request.Request(url,data=urllib.parse.urlencode(data).encode("utf-8"),headers={"apiKey":key,"Accept":"application/json","Content-Type":"application/x-www-form-urlencoded"},method="POST")
    try:
        with urllib.request.urlopen(request,timeout=timeout) as response: payload=json.loads(response.read().decode("utf-8","replace"))
        recipients=payload.get("SMSMessageData",{}).get("Recipients",[]); recipient=recipients[0] if recipients else {}
        status=recipient.get("status","Response received"); code=recipient.get("statusCode")
        ok=bool(recipient) and (code in (None,0,100,101,102) or "sent" in str(status).lower() or "success" in str(status).lower())
        return {"ok":ok,"status":status,"message_id":recipient.get("messageId",""),"cost":recipient.get("cost",""),"response":payload}
    except urllib.error.HTTPError as exc:
        try: detail=exc.read().decode("utf-8","replace")[:1000]
        except Exception: detail=str(exc)
        return {"ok":False,"error":f"HTTP {exc.code}: {detail}"}
    except (urllib.error.URLError,TimeoutError,ValueError) as exc:
        return {"ok":False,"error":str(exc),"offline":True}

def send_sms(store, phone, message, timeout=12, queue_on_offline=True):
    phone=normalize_phone(phone); result=_send_once(store,phone,message,timeout); cfg=get_settings(store)
    _log(store,phone,message,cfg,"sent" if result.get("ok") else "failed",result.get("status") or result.get("error",""),result.get("message_id",""))
    if not result.get("ok") and result.get("offline") and queue_on_offline:
        _ensure_tables(store); store.workspace_conn.execute("INSERT INTO sms_queue(phone,message,last_error) VALUES(?,?,?)",(str(phone),str(message),str(result.get("error","Offline")))); store.workspace_conn.commit()
        result["queued"]=True
    return result

def retry_pending(store, limit=10):
    _ensure_tables(store); conn=store.workspace_conn
    rows=conn.execute("SELECT * FROM sms_queue ORDER BY id LIMIT ?",(int(limit),)).fetchall(); sent=0
    for row in rows:
        result=_send_once(store,row["phone"],row["message"])
        _log(store,row["phone"],row["message"],get_settings(store),"sent" if result.get("ok") else "retry failed",result.get("status") or result.get("error",""),result.get("message_id",""))
        if result.get("ok"):
            conn.execute("DELETE FROM sms_queue WHERE id=?",(row["id"],)); sent+=1
        else:
            conn.execute("UPDATE sms_queue SET attempts=attempts+1,last_error=? WHERE id=?",(str(result.get("error") or result.get("status") or "Failed")[:1000],row["id"]))
    conn.commit()
    return {"sent":sent,"remaining":conn.execute("SELECT COUNT(*) FROM sms_queue").fetchone()[0]}

def history(store, limit=100):
    _ensure_tables(store)
    return store.workspace_conn.execute("SELECT * FROM sms_history ORDER BY id DESC LIMIT ?",(int(limit),)).fetchall()
def render_template(store, key, context):
    template=get_settings(store).get(key,DEFAULTS.get(key,""))
    safe={k:str(v or "") for k,v in context.items()}
    try: return template.format(**safe)
    except (KeyError,ValueError): return template
