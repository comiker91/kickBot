import json

CHAT_MESSAGE_EVENT = "App\\Events\\ChatMessageEvent"
MOD_BADGES = {"broadcaster", "moderator"}


class Message(object):
    """Chatnachricht aus dem Kick-Websocket.

    Unterstützt das aktuelle v2-Format (Kanal ``chatrooms.<id>.v2``, Event
    ``App\\Events\\ChatMessageEvent`` mit ``content``/``sender``) und zur
    Sicherheit das alte Format von 2023 (``message.message``/``message.role``).
    Alle anderen Events ergeben ``messagecontent = None``.
    """

    def __init__(self, websocketmessage: dict) -> None:
        self.messagecontent = None
        self.isMod = False
        self.username = None

        self.websocketmessage = websocketmessage
        self.event = websocketmessage.get("event")

        raw = websocketmessage.get("data")
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except ValueError:
                return
        if not isinstance(raw, dict):
            return
        self.data = raw

        if self.event == CHAT_MESSAGE_EVENT and "content" in raw:
            self._parse_v2(raw)
        elif isinstance(raw.get("message"), dict):
            self._parse_legacy(raw["message"])

    def _parse_v2(self, data: dict) -> None:
        self.message = data
        self.messageID = data.get("id")
        self.messagecontent = data.get("content")
        self.type = data.get("type")
        self.chatroom_id = data.get("chatroom_id")
        self.created_at = data.get("created_at")
        self.metadata = data.get("metadata")

        sender = data.get("sender") or {}
        self.sender = sender
        self.username = sender.get("username")
        badges = (sender.get("identity") or {}).get("badges") or []
        badge_types = {b.get("type") for b in badges if isinstance(b, dict)}
        self.role = next((b for b in ("broadcaster", "moderator") if b in badge_types), None)
        self.isMod = bool(badge_types & MOD_BADGES)

    def _parse_legacy(self, message: dict) -> None:
        self.message = message
        self.messageID = message.get("id")
        self.messagecontent = message.get("message")
        self.role = message.get("role")
        self.isMod = self.role in ("Channel Host", "Moderator")
        self.chatroom_id = message.get("chatroom_id")
        self.created_at = message.get("created_at")
        self.type = message.get("type")
