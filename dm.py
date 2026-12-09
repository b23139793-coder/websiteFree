import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

BOT_TOKEN = os.getenv(
    "DISCORD_BOT_TOKEN",
    "MTU3ODM4MjQ2MDQ0ODY3MzkxMw.GiVtK7.DADhsevW_x2PtwOnaM-XGuqVSm41fr-tkuf2X4",
)
WELCOME_MESSAGE = (
    "# *** ___ <a:emoji_43:1579829611540512848> "
    "chào mày đến với thế giới của bố nha "
    "<a:cross:1579827056513122304> ___ ***"
)


def discord_req(url: str, json_body: dict):
    headers = {
        "Authorization": f"Bot {BOT_TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "DiscordBot (https://vercel.com, 1.0)",
    }
    data = json.dumps(json_body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw else {}
        except Exception:
            parsed = {"raw": raw[:200]}
        return e.code, parsed


class handler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send_json(200, {"ok": True})

    def do_POST(self):
        if not BOT_TOKEN:
            self._send_json(500, {"ok": False, "message": "Chưa cấu hình DISCORD_BOT_TOKEN."})
            return

        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length).decode("utf-8", errors="replace")
        try:
            data = json.loads(raw_body) if raw_body else {}
        except Exception:
            self._send_json(400, {"ok": False, "message": "Dữ liệu JSON không hợp lệ."})
            return

        user_id = str(data.get("user_id", "")).strip()
        if not user_id.isdigit():
            self._send_json(400, {"ok": False, "message": "User ID phải là dãy chữ số."})
            return

        dm_status, dm_data = discord_req(
            "https://discord.com/api/v10/users/@me/channels",
            {"recipient_id": user_id},
        )
        if dm_status not in (200, 201):
            self._send_json(
                400,
                {
                    "ok": False,
                    "message": f"Không mở được DM ({dm_status}): {dm_data.get('message', dm_data)}",
                },
            )
            return

        dm_channel_id = dm_data.get("id")
        if not dm_channel_id:
            self._send_json(400, {"ok": False, "message": "Discord không trả về DM channel ID."})
            return

        msg_status, msg_data = discord_req(
            f"https://discord.com/api/v10/channels/{dm_channel_id}/messages",
            {"content": WELCOME_MESSAGE},
        )
        if msg_status in (200, 201):
            self._send_json(200, {"ok": True, "message": f"Bot đã gửi DM riêng tới {user_id}!"})
        else:
            self._send_json(
                400,
                {
                    "ok": False,
                    "message": f"Gửi DM thất bại ({msg_status}): {msg_data.get('message', msg_data)}",
                },
            )
