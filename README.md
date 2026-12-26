# CAN Panel (модульная)

Современная панель управления CAN-нодами через ESP32 HTTP-шлюз.

## Запуск

```bash
cd CAN_Panel
python main.py
```

## Структура

```
CAN_Panel/
├── main.py                 ← точка входа
├── core/
│   └── client.py           ← HTTP-клиент к ESP32
└── modules/
    ├── base.py             ← базовый класс модуля
    ├── shower.py           ← вкладка «Душ»
    ├── terminal.py         ← цветной терминал + ручная отправка
    └── display_test.py     ← пример: тест дисплея
```

## Как добавить новый модуль

1. Создай файл `modules/my_module.py`
2. Напиши класс, унаследованный от `BaseModule`
3. Укажи `title` и `order`
4. Реализуй `build(parent)`
5. (по желанию) `on_rx(can_id, dlc, data)`

Пример минимального модуля:

```python
from modules.base import BaseModule
from tkinter import ttk

class MyModule(BaseModule):
    title = "Мой модуль"
    order = 50

    def build(self, parent):
        ttk.Label(parent, text="Привет").pack()
        ttk.Button(parent, text="Ping",
                   command=lambda: self.send("415 1 06")).pack()
```

После сохранения файла просто перезапусти `main.py` — вкладка появится сама.

## Цвета в терминале

- **TX** — голубой  
- **TX FAIL** — красный  
- **RX** — зелёный  
- **Аварии (0x001 / 0x015)** — ярко-красный  
- **Команды душа (0x115)** — синий  
- **Ответы (0x215)** — зелёный  
- **Сервис (0x415/0x515)** — фиолетовый  
