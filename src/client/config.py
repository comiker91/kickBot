"""Laufzeit-Konfiguration für den Kick-Chat-Client.

Kick vergibt den Pusher-App-Key inzwischen dynamisch (Stand 12/2026:
POST https://web.kick.com/api/v1/realtime/connection). Der fest eingetragene
Key aus 2023 ist ungültig, deshalb wird er hier zur Laufzeit geholt und nur
im Notfall auf einen bekannten Fallback zurückgegriffen.
"""
import json
import os
import urllib.error
import urllib.request
import uuid

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
REALTIME_URL = "https://web.kick.com/api/v1/realtime/connection"
CHANNEL_URL = "https://kick.com/api/v2/channels/{slug}"

# Zuletzt bekannte Werte (geprüft 18.12.2026), nur Fallback.
FALLBACK_APP_KEY = "34bf7a0ff419a2a775b9"
FALLBACK_CLUSTER = "us2"


def _request(url, data=None, timeout=15):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_realtime_response(payload):
    """Liefert (app_key, cluster) aus der Antwort von /v1/realtime/connection oder None."""
    connections = ((payload or {}).get("data") or {}).get("connections") or []
    for conn in connections:
        if conn.get("provider") != "pusher":
            continue
        creds = conn.get("credentials") or {}
        if creds.get("app_key") and creds.get("cluster"):
            return creds["app_key"], creds["cluster"]
    return None


def fetch_pusher_credentials():
    """App-Key und Cluster: Umgebungsvariablen > Kick-API > Fallback."""
    env_key = os.environ.get("KICK_PUSHER_KEY")
    if env_key:
        return env_key, os.environ.get("KICK_PUSHER_CLUSTER", FALLBACK_CLUSTER)
    body = {
        "client": {"id": str(uuid.uuid4()), "type": "web"},
        "capabilities": {"accepted_providers": [{"provider": "pusher"}]},
    }
    try:
        creds = parse_realtime_response(_request(REALTIME_URL, data=body))
        if creds:
            return creds
    except (urllib.error.URLError, ValueError, OSError) as exc:
        print(f"Realtime-Konfiguration nicht abrufbar ({exc}), nutze Fallback-Key")
    return FALLBACK_APP_KEY, FALLBACK_CLUSTER


def resolve_chatroom_id():
    """Chatroom-ID aus KICK_CHATROOM_ID oder per Kanalname (KICK_CHANNEL)."""
    chatroom_id = os.environ.get("KICK_CHATROOM_ID")
    if chatroom_id:
        return int(chatroom_id)
    slug = os.environ.get("KICK_CHANNEL")
    if slug:
        data = _request(CHANNEL_URL.format(slug=slug.strip().lower()))
        return int(data["chatroom"]["id"])
    raise SystemExit("Bitte KICK_CHATROOM_ID oder KICK_CHANNEL setzen (siehe README).")


def websocket_url(app_key, cluster):
    return f"wss://ws-{cluster}.pusher.com/app/{app_key}?protocol=7&client=js&version=8.4.0&flash=false"
