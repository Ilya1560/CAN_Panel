#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP-клиент к ESP32-CAN шлюзу."""

import json
import threading
import urllib.request
import urllib.parse


class EspClient:
    def __init__(self):
        self.base = ""
        self.total_seen = 0
        self.lock = threading.Lock()

    def set_base(self, base: str):
        self.base = base.rstrip("/")

    def _get(self, path: str, timeout: float = 2.0) -> str:
        url = self.base + path
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read().decode("utf-8", errors="replace")

    def send_cmd(self, cmd_line: str):
        """Отправить строку команды. Возвращает (ok, ответ)."""
        if not self.base:
            return False, "no connection"
        q = urllib.parse.quote(cmd_line)
        try:
            txt = self._get(f"/send?cmd={q}")
            return ("OK" in txt or txt.strip() == "OK"), txt
        except Exception as e:
            return False, str(e)

    def poll(self):
        """Вернуть список новых сообщений + wifi/can статус."""
        if not self.base:
            return [], "?", "?"
        try:
            txt = self._get(f"/poll?since={self.total_seen}")
            data = json.loads(txt)
        except Exception:
            return [], "?", "?"
        msgs = [(m["dir"], m["line"]) for m in data.get("msgs", [])]
        with self.lock:
            self.total_seen = data.get("total", self.total_seen)
        return msgs, data.get("wifi", "?"), data.get("can", "?")
