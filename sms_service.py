"""Africa's Talking SMS integration for NextGen ERP. Secrets are DPAPI-protected on Windows."""
from __future__ import annotations
import json, urllib.parse, urllib.request, urllib.error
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

def send_sms(store, phone, message, timeout=12):
    cfg=get_settings(store)
    if cfg["enabled"] != "1":
        return {"ok":False,"error":"SMS integration is disabled"}
    key=get_api_key(store)
    phone=str(phone or "").strip()
    if not key or not phone:
        return {"ok":False,"error":"API key and customer phone number are required"}
    username=cfg["username"].strip() or ("sandbox" if cfg["environment"]=="sandbox" else "")
    if not username:
        return {"ok":False,"error":"Africa's Talking Live username is required"}
    url="https://api.sandbox.africastalking.com/version1/messaging" if cfg["environment"]=="sandbox" else "https://api.africastalking.com/version1/messaging"
    data={"username":username,"to":phone,"message":str(message)}
    if cfg["sender_id"].strip() and cfg["environment"]=="live":
        data["from"]=cfg["sender_id"].strip()
    request=urllib.request.Request(url, data=urllib.parse.urlencode(data).encode("utf-8"),
        headers={"apiKey":key,"Accept":"application/json","Content-Type":"application/x-www-form-urlencoded"},method="POST")
    try:
        with urllib.request.urlopen(request,timeout=timeout) as response:
            payload=json.loads(response.read().decode("utf-8","replace"))
        recipients=payload.get("SMSMessageData",{}).get("Recipients",[])
        recipient=recipients[0] if recipients else {}
        status=recipient.get("status","")
        code=recipient.get("statusCode")
        success=bool(recipient) and (code in (None,0,100,101,102) or "sent" in str(status).lower() or "success" in str(status).lower())
        return {"ok":success,"status":status or "Response received","message_id":recipient.get("messageId",""),"cost":recipient.get("cost",""),"response":payload}
    except urllib.error.HTTPError as exc:
        try: detail=exc.read().decode("utf-8","replace")[:1000]
        except Exception: detail=str(exc)
        return {"ok":False,"error":f"HTTP {exc.code}: {detail}"}
    except (urllib.error.URLError,TimeoutError,ValueError) as exc:
        return {"ok":False,"error":str(exc)}

def render_template(store, key, context):
    template=get_settings(store).get(key,DEFAULTS.get(key,""))
    safe={k:str(v or "") for k,v in context.items()}
    try: return template.format(**safe)
    except (KeyError,ValueError): return template
