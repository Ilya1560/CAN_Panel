#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Базовый класс модуля.

Чтобы добавить новый модуль:
1. Создай файл modules/my_module.py
2. Наследуй BaseModule
3. Укажи title и (опционально) order
4. Реализуй build(parent) — построй UI
5. (опционально) on_rx(can_id, dlc, data) — обработка входящих
6. Модуль автоматически появится как вкладка.
"""

from __future__ import annotations
from typing import Callable, Optional, List, Tuple
import tkinter as tk
from tkinter import ttk


class BaseModule:
    """Базовый класс вкладки-модуля."""

    # Эти поля переопределяй в наследнике
    title: str = "Module"
    order: int = 100          # чем меньше — тем левее вкладка
    enabled: bool = True

    def __init__(self, app):
        """
        app — ссылка на главное приложение (CanPanelApp).
        Через app можно:
          - app.send_cmd(line)          — отправить команду
          - app.log(direction, text)    — написать в терминал
          - app.client                  — HTTP-клиент
        """
        self.app = app
        self.frame: Optional[ttk.Frame] = None

    def build(self, parent: ttk.Frame):
        """Построй UI внутри parent. Обязательно переопредели."""
        raise NotImplementedError

    def on_rx(self, can_id: int, dlc: int, data: List[int]):
        """Вызывается при каждом входящем CAN-кадре. Можно не переопределять."""
        pass

    def on_connect(self):
        """Вызывается при успешном подключении к ESP32."""
        pass

    def on_disconnect(self):
        """Вызывается при отключении."""
        pass

    # Удобные шорткаты
    def send(self, cmd_line: str, optimistic=None):
        self.app.send_cmd(cmd_line, optimistic=optimistic)

    def log(self, direction: str, text: str):
        self.app.log(direction, text)
