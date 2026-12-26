#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CAN Panel — модульная панель управления.
Запуск:  python main.py
"""

from __future__ import annotations
import importlib
import json
import os
import pkgutil
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Type

# чтобы находить modules/ и core/
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.client import EspClient
from modules.base import BaseModule

CONFIG_FILE = "can_panel_config.json"
POLL_INTERVAL_MS = 700


def parse_rx_line(line: str):
    """Из строки ESP32-сканера вытащить id, dlc, data[]."""
    if "ID:" not in line or "Data:" not in line:
        return None
    try:
        id_part = line.split("ID:")[1].split()[0]
        can_id = int(id_part, 16)
        dlc = int(line.split("DLC:")[1].split()[0])
        data_part = line.split("Data:")[1].strip()
        data = [int(b, 16) for b in data_part.split()][:dlc]
        return can_id, dlc, data
    except Exception:
        return None


def discover_modules() -> List[Type[BaseModule]]:
    """Автоматически находит все модули в packages modules/."""
    import modules as modules_pkg
    found = []
    for info in pkgutil.iter_modules(modules_pkg.__path__):
        if info.name.startswith("_") or info.name == "base":
            continue
        try:
            mod = importlib.import_module(f"modules.{info.name}")
            for attr in dir(mod):
                obj = getattr(mod, attr)
                if (isinstance(obj, type)
                        and issubclass(obj, BaseModule)
                        and obj is not BaseModule
                        and getattr(obj, "enabled", True)):
                    found.append(obj)
        except Exception as e:
            print(f"[module load error] {info.name}: {e}")
    found.sort(key=lambda c: getattr(c, "order", 100))
    return found


class CanPanelApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CAN Panel")
        self.geometry("960x720")
        self.minsize(860, 600)

        # Стиль
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.client = EspClient()
        self.polling = False
        self.poll_thread = None
        self.modules: List[BaseModule] = []

        self.var_wifi = tk.StringVar(value="Wi-Fi: ?")
        self.var_can  = tk.StringVar(value="CAN: ?")
        self.var_conn = tk.StringVar(value="не подключено")

        self._build_header()
        self._build_notebook()
        self._load_config()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- UI ----------
    def _build_header(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")

        ttk.Label(top, text="ESP32 IP:").pack(side="left")
        self.ent_ip = ttk.Entry(top, width=18)
        self.ent_ip.insert(0, "192.168.1.50")
        self.ent_ip.pack(side="left", padx=(4, 8))

        self.btn_conn = ttk.Button(top, text="Подключиться", command=self._toggle_conn)
        self.btn_conn.pack(side="left")

        ttk.Label(top, textvariable=self.var_conn).pack(side="left", padx=12)
        ttk.Label(top, textvariable=self.var_can).pack(side="right", padx=6)
        ttk.Label(top, textvariable=self.var_wifi).pack(side="right", padx=6)

    def _build_notebook(self):
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        classes = discover_modules()
        if not classes:
            # fallback — хотя бы терминал
            from modules.terminal import TerminalModule
            from modules.shower import ShowerModule
            classes = [ShowerModule, TerminalModule]

        self.terminal_mod = None
        for cls in classes:
            inst = cls(self)
            frame = ttk.Frame(self.nb, padding=10)
            self.nb.add(frame, text=inst.title)
            inst.build(frame)
            self.modules.append(inst)
            if inst.title == "Терминал":
                self.terminal_mod = inst

        # Подсказка внизу
        bottom = ttk.Frame(self, padding=(8, 0, 8, 8))
        bottom.pack(fill="x")
        ttk.Label(bottom,
                  text="Модули подхватываются автоматически из папки modules/. "
                       "Добавь новый .py — появится новая вкладка.",
                  foreground="#888").pack(side="left")

    # ---------- Отправка / лог ----------
    def send_cmd(self, cmd_line: str, optimistic=None):
        if not self.client.base:
            messagebox.showwarning("Нет связи", "Сначала подключитесь к ESP32.")
            return
        ok, resp = self.client.send_cmd(cmd_line)
        tag = "TX" if ok else "TX FAIL"
        self.log(tag, f"{cmd_line}  →  {resp.strip()[:80]}")

        # Оптимистичное обновление (если модуль поддерживает)
        if ok and optimistic:
            for m in self.modules:
                if hasattr(m, "var_light") and optimistic[0] == "light":
                    m.var_light.set("ВКЛ" if optimistic[1] else "ВЫКЛ")
                if hasattr(m, "var_valve") and optimistic[0] == "valve":
                    m.var_valve.set("ОТКР" if optimistic[1] else "ЗАКР")

    def log(self, direction: str, text: str):
        if self.terminal_mod and hasattr(self.terminal_mod, "append"):
            self.terminal_mod.append(direction, text)

    # ---------- Связь ----------
    def _toggle_conn(self):
        if self.polling:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        ip = self.ent_ip.get().strip()
        if not ip:
            messagebox.showerror("Ошибка", "Введите IP ESP32")
            return
        base = ip if ip.startswith("http") else f"http://{ip}"
        self.client.set_base(base)

        # Лёгкая проверка
        ok, resp = self.client.send_cmd("000 0")
        if resp and "URLError" not in resp and "network" not in resp.lower():
            self.polling = True
            self.btn_conn.config(text="Отключиться")
            self.var_conn.set(f"подключено · {base}")
            self._save_config()
            for m in self.modules:
                m.on_connect()
            self.poll_thread = threading.Thread(target=self._poll_loop, daemon=True)
            self.poll_thread.start()
            self.log("SYS", f"Connected to {base}")
        else:
            self.var_conn.set("ошибка связи")
            messagebox.showerror("Связь", f"Не удалось связаться с {base}\n{resp}")

    def _disconnect(self):
        self.polling = False
        self.btn_conn.config(text="Подключиться")
        self.var_conn.set("не подключено")
        self.var_wifi.set("Wi-Fi: ?")
        self.var_can.set("CAN: ?")
        for m in self.modules:
            m.on_disconnect()
        self.log("SYS", "Disconnected")

    def _poll_loop(self):
        while self.polling:
            msgs, wifi, can = self.client.poll()
            if msgs:
                self.after(0, lambda m=msgs: self._handle_msgs(m))
            self.after(0, lambda w=wifi, c=can: (
                self.var_wifi.set(f"Wi-Fi: {w}"),
                self.var_can.set(f"CAN: {c}")
            ))
            time.sleep(POLL_INTERVAL_MS / 1000.0)

    def _handle_msgs(self, msgs):
        for direction, line in msgs:
            self.log(direction, line)
            parsed = parse_rx_line(line)
            if not parsed:
                continue
            can_id, dlc, data = parsed
            for m in self.modules:
                try:
                    m.on_rx(can_id, dlc, data)
                except Exception as e:
                    self.log("ERR", f"{m.title}: {e}")

    # ---------- Конфиг ----------
    def _load_config(self):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if "ip" in cfg:
                self.ent_ip.delete(0, "end")
                self.ent_ip.insert(0, cfg["ip"])
        except Exception:
            pass

    def _save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({"ip": self.ent_ip.get().strip()}, f)
        except Exception:
            pass

    def _on_close(self):
        self.polling = False
        self.destroy()


if __name__ == "__main__":
    app = CanPanelApp()
    app.mainloop()
