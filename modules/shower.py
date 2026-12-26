#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль «Душ» (нода 0x15).
ID:
  0x115 — команды
  0x215 — ответы
  0x415 — сервис
  0x515 — ответы сервиса
  0x015 / 0x001 — аварии
"""

import struct
import tkinter as tk
from tkinter import ttk

from modules.base import BaseModule


# -------------------- Команды --------------------
def cmd_line(can_id: int, *data: int) -> str:
    """Собрать строку: ID DLC D0 D1 ..."""
    dlc = len(data)
    parts = [f"{can_id:03X}", str(dlc)] + [f"{b:02X}" for b in data]
    return " ".join(parts)


class ShowerModule(BaseModule):
    title = "Душ (0x15)"
    order = 10

    def build(self, parent: ttk.Frame):
        self.frame = parent

        # Статусы
        self.var_light = tk.StringVar(value="—")
        self.var_valve = tk.StringVar(value="—")
        self.var_temp  = tk.StringVar(value="—")
        self.var_level = tk.StringVar(value="—")
        self.var_fw    = tk.StringVar(value="—")

        # ----- Команды -----
        box_cmd = ttk.LabelFrame(parent, text="Команды", padding=10)
        box_cmd.pack(fill="x", pady=(0, 10))

        row1 = ttk.Frame(box_cmd)
        row1.pack(fill="x", pady=3)
        ttk.Button(row1, text="Свет ВКЛ",
                   command=lambda: self._light(True)).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row1, text="Свет ВЫКЛ",
                   command=lambda: self._light(False)).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row1, text="Свет Toggle",
                   command=lambda: self._light_toggle()).pack(side="left", padx=4, expand=True, fill="x")

        row2 = ttk.Frame(box_cmd)
        row2.pack(fill="x", pady=3)
        ttk.Button(row2, text="Клапан ОТКР",
                   command=lambda: self._valve(True)).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row2, text="Клапан ЗАКР",
                   command=lambda: self._valve(False)).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row2, text="Клапан Toggle",
                   command=lambda: self._valve_toggle()).pack(side="left", padx=4, expand=True, fill="x")

        row3 = ttk.Frame(box_cmd)
        row3.pack(fill="x", pady=3)
        ttk.Button(row3, text="Запрос температуры",
                   command=lambda: self.send(cmd_line(0x115, 0x05))).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row3, text="Запрос уровня",
                   command=lambda: self.send(cmd_line(0x115, 0x06))).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row3, text="Полный статус",
                   command=lambda: self.send(cmd_line(0x115, 0x07))).pack(side="left", padx=4, expand=True, fill="x")

        # ----- Сервис -----
        box_svc = ttk.LabelFrame(parent, text="Сервис", padding=10)
        box_svc.pack(fill="x", pady=(0, 10))

        row_s = ttk.Frame(box_svc)
        row_s.pack(fill="x", pady=3)
        ttk.Button(row_s, text="Версия прошивки",
                   command=lambda: self.send(cmd_line(0x415, 0x01))).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row_s, text="Ping",
                   command=lambda: self.send(cmd_line(0x415, 0x06))).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(row_s, text="Диагностика всех датчиков",
                   command=lambda: self.send(cmd_line(0x415, 0x03, 0x00))).pack(side="left", padx=4, expand=True, fill="x")

        row_f = ttk.Frame(box_svc)
        row_f.pack(fill="x", pady=3)
        ttk.Label(row_f, text="Фильтр:").pack(side="left")
        ttk.Button(row_f, text="STRICT",
                   command=lambda: self.send(cmd_line(0x415, 0x02, 0x00))).pack(side="left", padx=4)
        ttk.Button(row_f, text="WIDE",
                   command=lambda: self.send(cmd_line(0x415, 0x02, 0x01))).pack(side="left", padx=4)
        ttk.Button(row_f, text="OFF",
                   command=lambda: self.send(cmd_line(0x415, 0x02, 0x02))).pack(side="left", padx=4)

        # ----- Статус -----
        box_st = ttk.LabelFrame(parent, text="Статус", padding=10)
        box_st.pack(fill="both", expand=True)

        grid = ttk.Frame(box_st)
        grid.pack(fill="x")

        def row_status(r, label, var):
            ttk.Label(grid, text=label, font=("Segoe UI", 10, "bold")).grid(row=r, column=0, sticky="w", pady=3)
            ttk.Label(grid, textvariable=var, font=("Consolas", 12)).grid(row=r, column=1, sticky="w", padx=12)

        row_status(0, "Свет:", self.var_light)
        row_status(1, "Клапан:", self.var_valve)
        row_status(2, "Температура:", self.var_temp)
        row_status(3, "Уровень воды:", self.var_level)
        row_status(4, "Прошивка:", self.var_fw)

        ttk.Separator(box_st).pack(fill="x", pady=8)
        ttk.Label(box_st,
                  text="Статусы заполняются только по реальным ответам с шины (0x215 / 0x515).",
                  foreground="#888").pack(anchor="w")

    # ---------- Команды света / клапана ----------
    def _light(self, on: bool):
        # CMD_LIGHT=0x01, OBJ=0x01, ACT=ON/OFF
        act = 0x01 if on else 0x00
        self.send(cmd_line(0x115, 0x01, 0x01, act), optimistic=("light", on))

    def _light_toggle(self):
        self.send(cmd_line(0x115, 0x01, 0x01, 0x02))

    def _valve(self, on: bool):
        act = 0x01 if on else 0x00
        self.send(cmd_line(0x115, 0x02, 0x02, act), optimistic=("valve", on))

    def _valve_toggle(self):
        self.send(cmd_line(0x115, 0x02, 0x02, 0x02))

    # ---------- Приём ----------
    def on_rx(self, can_id: int, dlc: int, data: list):
        if not data:
            return

        # Ответы душа
        if can_id == 0x215:
            t = data[0]
            if t == 0x20 and dlc >= 5:          # RSP_TEMP
                raw = bytes(data[1:5])
                try:
                    val = struct.unpack("<f", raw)[0]
                    if abs(val) < 1000:
                        self.var_temp.set(f"{val:.2f} °C")
                except Exception:
                    pass
            elif t == 0x21 and dlc >= 2:        # RSP_LEVEL
                lvl = data[1]
                self.var_level.set("ERR" if lvl == 0xFF else f"{lvl} %")
            elif t == 0x22 and dlc >= 6:        # RSP_STATUS
                self.var_light.set("ВКЛ" if data[1] else "ВЫКЛ")
                self.var_valve.set("ОТКР" if data[2] else "ЗАКР")
                self.var_level.set(f"{data[3]}")
            elif t == 0x10:                     # ACK
                pass
            elif t == 0x11:                     # NACK
                pass

        # Ответы сервиса
        elif can_id == 0x515:
            t = data[0]
            if t == 0x23 and dlc >= 2:          # FW version
                ver = bytes(data[1:]).split(b"\x00")[0].decode("ascii", errors="replace")
                self.var_fw.set(ver)
            elif t == 0x31:                     # PONG
                self.var_fw.set(self.var_fw.get() + "  [pong]")
