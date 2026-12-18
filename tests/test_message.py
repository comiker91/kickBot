import json
import unittest
from unittest import mock

from src.client import config
from src.messagehandler.messageData import Message
from src.messagehandler.commands import Commands


def v2_event(content, badges=()):
    data = {
        "id": "01a28804-62b2-7c28-be2e-1e1eac288d7d",
        "chatroom_id": 668,
        "content": content,
        "type": "message",
        "created_at": "2026-12-18T07:18:38+00:00",
        "sender": {"id": 1, "username": "tester", "slug": "tester",
                   "identity": {"color": "#BAFEA3", "badges": [{"type": b, "text": b} for b in badges]}},
        "metadata": {"message_ref": "x"},
    }
    return {"event": "App\\Events\\ChatMessageEvent", "channel": "chatrooms.668.v2", "data": json.dumps(data)}


class MessageTest(unittest.TestCase):
    def test_v2_message(self):
        m = Message(v2_event("!discord"))
        self.assertEqual(m.messagecontent, "!discord")
        self.assertEqual(m.username, "tester")
        self.assertEqual(m.chatroom_id, 668)
        self.assertFalse(m.isMod)

    def test_v2_moderator_and_broadcaster(self):
        self.assertTrue(Message(v2_event("hi", ["moderator"])).isMod)
        b = Message(v2_event("hi", ["broadcaster", "subscriber"]))
        self.assertTrue(b.isMod)
        self.assertEqual(b.role, "broadcaster")

    def test_legacy_message(self):
        legacy = {"event": "App\\Events\\ChatMessageSentEvent", "data": json.dumps(
            {"message": {"id": "1", "message": "!discord", "role": "Moderator", "chatroom_id": 214448,
                         "created_at": 0, "type": "message"}})}
        m = Message(legacy)
        self.assertEqual(m.messagecontent, "!discord")
        self.assertTrue(m.isMod)

    def test_other_events_ignored(self):
        for ev in [{"event": "pusher:ping", "data": {}},
                   {"event": "pusher:connection_established", "data": "{\"socket_id\":\"1.2\"}"},
                   {"event": "App\\Events\\PollUpdateEvent", "data": "{\"poll\":{}}"},
                   {"event": "App\\Events\\MessageDeletedEvent", "data": "{\"id\":\"x\",\"message\":{\"id\":\"y\"}}"},
                   {"event": "broken", "data": "not json"}]:
            self.assertIsNone(Message(ev).messagecontent, ev["event"])

    def test_discord_command(self):
        with mock.patch("builtins.print") as p:
            Commands(Message(v2_event("  !Discord ")))
        p.assert_called_once_with("DISCORD")


class ConfigTest(unittest.TestCase):
    def test_parse_realtime_response(self):
        payload = {"data": {"connections": [
            {"provider": "centrifugo", "credentials": {"url": "wss://x"}},
            {"provider": "pusher", "credentials": {"app_key": "abc", "cluster": "us2"}}]}}
        self.assertEqual(config.parse_realtime_response(payload), ("abc", "us2"))
        self.assertIsNone(config.parse_realtime_response({"data": {"connections": []}}))

    def test_env_override_and_fallback(self):
        with mock.patch.dict("os.environ", {"KICK_PUSHER_KEY": "k", "KICK_PUSHER_CLUSTER": "eu"}):
            self.assertEqual(config.fetch_pusher_credentials(), ("k", "eu"))
        with mock.patch.dict("os.environ", {}, clear=True), \
                mock.patch.object(config, "_request", side_effect=OSError("offline")), \
                mock.patch("builtins.print"):
            self.assertEqual(config.fetch_pusher_credentials(),
                             (config.FALLBACK_APP_KEY, config.FALLBACK_CLUSTER))

    def test_chatroom_from_env(self):
        with mock.patch.dict("os.environ", {"KICK_CHATROOM_ID": "668"}, clear=True):
            self.assertEqual(config.resolve_chatroom_id(), 668)

    def test_websocket_url(self):
        self.assertEqual(config.websocket_url("abc", "us2"),
                         "wss://ws-us2.pusher.com/app/abc?protocol=7&client=js&version=8.4.0&flash=false")


class PingTest(unittest.TestCase):
    def test_ping_answered_with_pong(self):
        from src.client.baseclient import BaseClient
        bc = BaseClient(chatroom_id=668, app_key="abc", cluster="us2")
        ws = mock.Mock()
        bc.on_message(ws, json.dumps({"event": "pusher:ping", "data": {}}))
        ws.send.assert_called_once_with(json.dumps({"event": "pusher:pong", "data": {}}))
        self.assertEqual(bc.channel, "chatrooms.668.v2")


if __name__ == "__main__":
    unittest.main()
