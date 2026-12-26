#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Вкладка «Терминал» — цветной лог + ручная отправка тестовых сообщений."""

import time
import tkinter as tk
from tkinter import ttk, scrolledtext

from modules.base import BaseModule


# Цвета для разных направлений и ID
TAG_COLORS = {
    "TX":       "#4fc3f7",   # голубой
    "TX FAIL":  "#ef5350",   # красный
    "RX":       "#81c784",   # зелёный
    "SYS":      "#ffb74d",   # оранжевый
    "ERR":      "#e57373",
}

# Цвета по ID (можно расширять)
ID_COLORS = {
    0x001: "#ff5252",   # аварии — ярко-красный
    0x015: "#ff5252",
    0x115: "#64b5f6",   # команды душа
    0x215: "#81c784",   # ответы душа
    0x315: "#aed581",   # телеметрия
    0x415: "#ba68c8",   # сервис
    0x515: "#ce93d8",   # ответы сервиса
    0x100: "#64b5f6",   # старый ID (на всякий)
    0x130: "#ffd54f",
    0x330: "#ffd54f",
}


class TerminalModule(BaseModule):
    title = "Терминал"
    order = 90

    def build(self, parent: ttk.Frame):
        self.frame = parent

        # --- Верхняя панель: ручная отправка ---
        send_box = ttk.LabelFrame(parent, text="Отправить тестовое сообщение", padding=8)
        send_box.pack(fill="x", pady=(0, 8))

        row = ttk.Frame(send_box)
        row.pack(fill="x")

        ttk.Label(row, text="Команда:").pack(side="left")
        self.ent_cmd = ttk.Entry(row, font=("Consolas", 11))
        self.ent_cmd.pack(side="left", fill="x", expand=True, padx=6)
        self.ent_cmd.insert(0, "115 1 05")          # пример: запрос температуры
        self.ent_cmd.bind("<Return>", lambda e: self._send_manual())

        ttk.Button(row, text="Отправить", command=self._send_manual).pack(side="left", padx=(0, 4))
        ttk.Button(row, text="Очистить лог", command=self._clear).pack(side="left")

        hint = ttk.Label(send_box,
                         text="Формат:  ID  DLC  D0 D1 D2 ...   (hex, без 0x).  Пример:  415 6 04 30 3F 06 5B 4F",
                         foreground="#888")
        hint.pack(anchor="w", pady=(4, 0))

        # --- Лог ---
        self.log_widget = scrolledtext.ScrolledText(
            parent,
            height=28,
            font=("Consolas", 10),
            bg="#1a1a1a",
            fg="#e0e0e0",
            insertbackground="#e0e0e0",
            state="normal",
        )
        self.log_widget.pack(fill="both", expand=True)

        # Теги цветов
        for tag, color in TAG_COLORS.items():
            self.log_widget.tag_configure(tag, foreground=color)

        for can_id, color in ID_COLORS.items():
            self.log_widget.tag_configure(f"ID_{can_id:03X}", foreground=color)

        self.log_widget.tag_configure("TIME", foreground="#666")

    def append(self, direction: str, text: str):
        """Добавить строку в лог (вызывается из app.log)."""
        ts = time.strftime("%H:%M:%S")
        self.log_widget.insert("end", f"[{ts}] ", "TIME")

        dir_tag = direction if direction in TAG_COLORS else "SYS"
        self.log_widget.insert("end", f"{direction:7s} ", dir_tag)

        # Пытаемся подсветить ID
        id_tag = None
        if "ID:0x" in text or "ID:0X" in text:
            try:
                part = text.upper().split("ID:0X")[1].split()[0]
                can_id = int(part, 16)
                id_tag = f"ID_{can_id:03X}"
                if id_tag not in self.log_widget.tag_names():
                    # неизвестный ID — серый
                    self.log_widget.tag_configure(id_tag, foreground="#bdbdbd")
            except Exception:
                pass

        if id_tag:
            self.log_widget.insert("end", text + "\n", id_tag)
        else:
            self.log_widget.insert("end", text + "\n")

        self.log_widget.see("end")

    def _send_manual(self):
        cmd = self.ent_cmd.get().strip()
        if not cmd:
            return
        self.app.send_cmd(cmd)

    def _clear(self):
        self.log_widget.delete("1.0", "end")
