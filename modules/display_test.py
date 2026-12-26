#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Пример модуля «Тест дисплея».
Отправляет произвольные сегменты на TM1637 душа (SVC_DISPLAY_CONTROL).
"""

import tkinter as tk
from tkinter import ttk

from modules.base import BaseModule


def cmd_line(can_id: int, *data: int) -> str:
    dlc = len(data)
    parts = [f"{can_id:03X}", str(dlc)] + [f"{b:02X}" for b in data]
    return " ".join(parts)


# Готовые пресеты сегментов (4 знакоместа)
PRESETS = {
    "H2O ":  [0x76, 0x5B, 0x3F, 0x00],   # H 2 O
    "FULL":  [0x71, 0x3E, 0x38, 0x38],   # F U L L
    "Err ":  [0x79, 0x50, 0x50, 0x00],   # E r r
    "----":  [0x40, 0x40, 0x40, 0x40],
    "8888":  [0x7F, 0x7F, 0x7F, 0x7F],
    "    ":  [0x00, 0x00, 0x00, 0x00],
}


class DisplayTestModule(BaseModule):
    title = "Тест дисплея"
    order = 20

    def build(self, parent: ttk.Frame):
        self.frame = parent

        box = ttk.LabelFrame(parent, text="Произвольные сегменты (4 знакоместа)", padding=10)
        box.pack(fill="x", pady=(0, 10))

        row = ttk.Frame(box)
        row.pack(fill="x", pady=4)

        self.ents = []
        for i in range(4):
            ttk.Label(row, text=f"D{i+1}").pack(side="left")
            e = ttk.Entry(row, width=5, font=("Consolas", 11))
            e.insert(0, "00")
            e.pack(side="left", padx=(2, 10))
            self.ents.append(e)

        ttk.Button(row, text="Отправить на дисплей",
                   command=self._send_custom).pack(side="left", padx=8)

        # Пресеты
        box_p = ttk.LabelFrame(parent, text="Пресеты", padding=10)
        box_p.pack(fill="x")

        prow = ttk.Frame(box_p)
        prow.pack(fill="x")
        for name, segs in PRESETS.items():
            ttk.Button(prow, text=name,
                       command=lambda s=segs: self._send_segs(s)
                       ).pack(side="left", padx=4, pady=2)

        ttk.Label(parent,
                  text="Команда:  ID 0x415  →  SVC_DISPLAY_CONTROL (0x04) + OBJ_DISPLAY (0x30) + 4 байта сегментов",
                  foreground="#888").pack(anchor="w", pady=10)

    def _send_segs(self, segs):
        # 0x415, SVC=0x04, OBJ=0x30, seg0..seg3
        self.send(cmd_line(0x415, 0x04, 0x30, *segs))
        # обновим поля ввода
        for e, v in zip(self.ents, segs):
            e.delete(0, "end")
            e.insert(0, f"{v:02X}")

    def _send_custom(self):
        try:
            segs = [int(e.get().strip(), 16) & 0xFF for e in self.ents]
        except ValueError:
            return
        self._send_segs(segs)
