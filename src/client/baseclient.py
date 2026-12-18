import json
import websocket

from src.client import config
from src.messagehandler.messageData import Message
from src.messagehandler.commands import Commands


class BaseClient(object):

    def __init__(self, chatroom_id=None, app_key=None, cluster=None) -> None:
        websocket.enableTrace(False)
        if app_key is None or cluster is None:
            app_key, cluster = config.fetch_pusher_credentials()
        self.chatroom_id = chatroom_id if chatroom_id is not None else config.resolve_chatroom_id()
        self.channel = f"chatrooms.{self.chatroom_id}.v2"
        self.ws = websocket.WebSocketApp(url=config.websocket_url(app_key, cluster),
                                         on_open=self.on_open,
                                         on_close=self.on_close,
                                         on_error=self.on_error,
                                         on_message=self.on_message)

    def get_client(self):
        return self.ws

    def on_open(self, ws):
        ws.send(json.dumps({
            "event": "pusher:subscribe",
            "data": {"auth": "", "channel": self.channel},
        }))

    def on_close(self, ws, close_status_code, close_msg):
        print(f"### closed ({close_status_code}) {close_msg or ''} ###")

    def on_error(self, ws, error):
        print(error)

    def on_message(self, ws, message):
        payload = json.loads(message)
        event = payload.get("event")

        # Pusher-Protokoll: Server-Ping muss mit Pong beantwortet werden,
        # sonst trennt Pusher die Verbindung nach dem activity_timeout.
        if event == "pusher:ping":
            ws.send(json.dumps({"event": "pusher:pong", "data": {}}))
            return
        if event == "pusher:error":
            print(f"Pusher-Fehler: {payload.get('data')}")
            return
        if event == "pusher_internal:subscription_succeeded":
            print(f"Verbunden mit {payload.get('channel')}")
            return

        message = Message(payload)
        if message.messagecontent is not None:
            Commands(message=message)
