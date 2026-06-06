import math
import random
import struct
import sys
import tempfile
from collections import deque
from pathlib import Path

from PySide6.QtCore import QTimer, Qt, QUrl
from PySide6.QtGui import QColor, QFont, QPainter, QPalette, QPen, QPixmap
from PySide6.QtMultimedia import QMediaPlayer, QSoundEffect, QAudioOutput
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


FLOOR_1 = ["F1_R1", "F1_R2", "F1_R3", "F1_R4", "F1_R5"]
FLOOR_2 = ["F2_R1", "F2_R2", "F2_R3", "F2_R4", "F2_R5"]
FLOOR_3 = ["F3_R1", "F3_R2", "F3_R3", "F3_R4", "F3_R5"]
FLOOR_4 = ["F4_R1", "F4_R2", "F4_R3", "F4_R4", "F4_R5"]
FLOORS = {
    "F1": FLOOR_1,
    "F2": FLOOR_2,
    "F3": FLOOR_3,
    "F4": FLOOR_4,
}
FLOOR_ROWS = [
    ("1 этаж", FLOOR_1),
    ("2 этаж", FLOOR_2),
    ("3 этаж", FLOOR_3),
    ("4 этаж", FLOOR_4),
]
EXIT_ROOM = "F3_R5"
STAIRS_ROOMS = {"F1_R3", "F2_R3", "F3_R3", "F4_R3"}

MONSTER_TICK_MS = 2300
MONSTER_CHASE_CHANCE = 0.6
SCREECH_MOVE_CHANCE = 0.04
SCREECH_FLOOR_CHANGE_CHANCE = 0.08
SCREECH_INSPECT_CHANCE = 0.03
SCREECH_MONSTER_MOVE_CHANCE = 0.05
SCREECH_MONSTER_CLUE_CHANCE = 0.08
SCREECH_DOOR_LOCKED_CHANCE = 0.2


def room_number(room_id: str) -> str:
    floor = room_id[1]
    index = room_id.split("_R")[1]
    return f"{floor}0{index}"


def make_screech_pixmap(variant: int, width: int = 900, height: int = 700) -> QPixmap:
    pixmap = QPixmap(width, height)
    pixmap.fill(QColor(8, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, False)

    for _ in range(18 + variant * 6):
        pen = QPen(
            QColor(
                random.randint(120, 180),
                random.randint(20, 50),
                random.randint(20, 50),
                random.randint(60, 140),
            )
        )
        pen.setWidth(random.randint(1, 4))
        painter.setPen(pen)
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        painter.drawLine(x1, y1, x2, y2)

    if variant >= 1:
        painter.setPen(QPen(QColor(200, 80, 80, 120), 3))
        painter.setFont(QFont("Segoe UI", 36, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "…")

    if variant >= 2:
        eye_y = height // 2
        for eye_x in (width // 3, 2 * width // 3):
            painter.setBrush(QColor(220, 0, 0))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(eye_x - 45, eye_y - 25, 90, 50)
            painter.setBrush(QColor(0, 0, 0))
            painter.drawEllipse(eye_x - 18, eye_y - 12, 36, 36)

    painter.end()
    return pixmap


def make_ending_frame(ending_type: str, frame: int, total: int, width: int, height: int) -> QPixmap:
    pixmap = QPixmap(width, height)
    progress = frame / max(total - 1, 1)
    if ending_type == "win":
        base = QColor(
            int(15 + 40 * progress),
            int(5 + 20 * progress),
            int(5 + 10 * progress),
        )
        pixmap.fill(base)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        glow = QColor(255, int(120 + 80 * progress), int(60 + 40 * progress), int(80 + 120 * progress))
        painter.setBrush(glow)
        painter.setPen(Qt.NoPen)
        door_w = int(120 + 80 * progress)
        door_h = int(200 + 60 * progress)
        painter.drawRect(width // 2 - door_w // 2, height // 2 - door_h // 2, door_w, door_h)
        painter.setPen(QPen(QColor(255, 220, 150), 3))
        painter.setFont(QFont("Segoe UI", 28 + int(8 * progress), QFont.Bold))
        painter.drawText(
            0, height // 2 + door_h // 2 + 30, width, 80,
            Qt.AlignHCenter, "РАССВЕТ"
        )
        for i in range(12):
            painter.setBrush(QColor(255, 255, 200, int(100 + 100 * random.random())))
            painter.drawEllipse(
                random.randint(0, width),
                random.randint(0, height // 2),
                random.randint(2, 6),
                random.randint(2, 6),
            )
        painter.end()
    else:
        pixmap.fill(QColor(int(10 + 30 * progress), 0, 0))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        claw_alpha = int(100 + 155 * progress)
        painter.setPen(QPen(QColor(180, 0, 0, claw_alpha), 6))
        for i in range(5):
            offset = i * 35
            painter.drawLine(
                width // 2 - 120 + offset, height // 3,
                width // 2 - 40 + offset, height // 2 + 80,
            )
        painter.setBrush(QColor(255, 0, 0, int(160 * progress)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(width // 2 - 70, height // 2 - 50, 140, 90)
        painter.setBrush(QColor(0, 0, 0))
        painter.drawEllipse(width // 2 - 22, height // 2 - 20, 44, 44)
        painter.setPen(QPen(QColor(255, 50, 50), 3))
        painter.setFont(QFont("Segoe UI", 24, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignBottom | Qt.AlignHCenter, "ТЬМА")
        painter.end()
    return pixmap


class HorrorAudio:
    def __init__(self):
        self.enabled = True
        self.cache_dir = Path(tempfile.mkdtemp(prefix="dormitory_sounds_"))
        self.effects: dict[str, QSoundEffect] = {}
        self.bg_player = QMediaPlayer()
        self.bg_output = QAudioOutput()
        self.bg_player.setAudioOutput(self.bg_output)
        self.bg_output.setVolume(0.35)
        self._build_sounds()
        self.ambient_timer = QTimer()
        self.ambient_timer.timeout.connect(self.play_random_ambient)

    def _write_wav(self, filename: str, samples: list[float], rate: int = 22050):
        path = self.cache_dir / filename
        with path.open("wb") as wav_file:
            wav_file.write(b"RIFF")
            data = b"".join(
                struct.pack("<h", max(-32767, min(32767, int(sample * 32767))))
                for sample in samples
            )
            wav_file.write(struct.pack("<I", 36 + len(data)))
            wav_file.write(b"WAVEfmt ")
            wav_file.write(struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16))
            wav_file.write(b"data")
            wav_file.write(struct.pack("<I", len(data)))
            wav_file.write(data)
        return path

    @staticmethod
    def _tone(freq: float, duration: float, rate: int, volume: float = 0.4) -> list[float]:
        count = int(rate * duration)
        return [
            volume * math.sin(2 * math.pi * freq * i / rate) for i in range(count)
        ]

    @staticmethod
    def _noise(duration: float, rate: int, volume: float = 0.25) -> list[float]:
        count = int(rate * duration)
        return [volume * (random.random() * 2 - 1) for _ in range(count)]

    def _mix(self, *parts: list[float]) -> list[float]:
        length = max(len(part) for part in parts)
        mixed = [0.0] * length
        for part in parts:
            for idx, value in enumerate(part):
                mixed[idx] += value
        return mixed

    def _build_background_music(self, rate: int) -> list[float]:
        duration = 18.0
        count = int(rate * duration)
        samples = []
        for i in range(count):
            t = i / rate
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 0.08 * t)
            low = 0.18 * math.sin(2 * math.pi * 48 * t)
            mid = 0.08 * math.sin(2 * math.pi * 72 * t + math.sin(t * 0.7))
            hiss = 0.04 * (random.random() * 2 - 1)
            screech = 0.0
            if int(t * 2) % 7 == 0 and (i % rate) < rate * 0.15:
                screech = 0.12 * math.sin(2 * math.pi * (420 + 80 * t) * t)
            value = (low + mid + hiss + screech) * pulse
            samples.append(value)
        return samples

    def _build_victory_music(self, rate: int) -> list[float]:
        duration = 14.0
        count = int(rate * duration)
        samples = []
        for i in range(count):
            t = i / rate
            chord = (
                0.12 * math.sin(2 * math.pi * 262 * t)
                + 0.1 * math.sin(2 * math.pi * 330 * t)
                + 0.08 * math.sin(2 * math.pi * 392 * t)
            )
            swell = 0.5 + 0.5 * math.sin(2 * math.pi * 0.12 * t)
            samples.append(chord * swell)
        return samples

    def _build_defeat_music(self, rate: int) -> list[float]:
        duration = 14.0
        count = int(rate * duration)
        samples = []
        for i in range(count):
            t = i / rate
            low = 0.22 * math.sin(2 * math.pi * 45 * t)
            dis = 0.1 * math.sin(2 * math.pi * 63 * t + math.sin(t * 2))
            pulse = 0.6 + 0.4 * math.sin(2 * math.pi * 0.2 * t)
            samples.append((low + dis) * pulse)
        return samples

    def _build_sounds(self):
        rate = 22050
        drone = self._mix(
            self._tone(55, 1.2, rate, 0.22),
            self._tone(82, 1.2, rate, 0.12),
            self._noise(1.2, rate, 0.08),
        )
        footstep = self._mix(self._noise(0.08, rate, 0.35), self._tone(70, 0.08, rate, 0.2))
        monster_near = self._mix(
            self._tone(220, 0.35, rate, 0.45),
            self._tone(440, 0.25, rate, 0.3),
            self._noise(0.35, rate, 0.25),
        )
        key_found = self._mix(self._tone(660, 0.2, rate, 0.35), self._tone(990, 0.15, rate, 0.25))
        caught = self._mix(
            self._tone(180, 0.5, rate, 0.5),
            self._tone(360, 0.4, rate, 0.4),
            self._noise(0.5, rate, 0.35),
        )
        victory_music = self._build_victory_music(rate)
        defeat_music = self._build_defeat_music(rate)
        item_sounds = {
            "wood": self._mix(self._tone(120, 0.18, rate, 0.3), self._noise(0.1, rate, 0.15)),
            "metal": self._mix(self._tone(280, 0.14, rate, 0.35), self._tone(520, 0.08, rate, 0.2)),
            "cloth": self._mix(self._noise(0.2, rate, 0.2), self._tone(90, 0.15, rate, 0.12)),
            "water": self._mix(self._noise(0.25, rate, 0.18), self._tone(160, 0.2, rate, 0.1)),
            "glass": self._mix(self._tone(880, 0.12, rate, 0.25), self._tone(1320, 0.08, rate, 0.15)),
            "paper": self._mix(self._noise(0.15, rate, 0.22), self._tone(220, 0.06, rate, 0.08)),
            "machine": self._mix(self._tone(60, 0.3, rate, 0.3), self._noise(0.3, rate, 0.25)),
            "creak": self._mix(self._tone(180, 0.25, rate, 0.28), self._noise(0.2, rate, 0.15)),
            "radio": self._mix(self._noise(0.35, rate, 0.2), self._tone(310, 0.2, rate, 0.15)),
        }

        sound_data = {
            "drone": drone,
            "footstep": footstep,
            "monster_near": monster_near,
            "key_found": key_found,
            "caught": caught,
            **item_sounds,
        }
        for name, samples in sound_data.items():
            path = self._write_wav(f"{name}.wav", samples, rate)
            effect = QSoundEffect()
            effect.setSource(QUrl.fromLocalFile(str(path)))
            effect.setVolume(0.85)
            self.effects[name] = effect

        bg_path = self._write_wav("background.wav", self._build_background_music(rate), rate)
        self.bg_player.setSource(QUrl.fromLocalFile(str(bg_path)))
        self.bg_player.setLoops(-1)

        victory_path = self._write_wav("victory.wav", victory_music, rate)
        defeat_path = self._write_wav("defeat.wav", defeat_music, rate)
        self.ending_player = QMediaPlayer()
        self.ending_output = QAudioOutput()
        self.ending_player.setAudioOutput(self.ending_output)
        self.ending_output.setVolume(0.45)
        self.victory_url = QUrl.fromLocalFile(str(victory_path))
        self.defeat_url = QUrl.fromLocalFile(str(defeat_path))

    def play(self, name: str):
        if not self.enabled:
            return
        effect = self.effects.get(name)
        if effect:
            effect.stop()
            effect.play()

    def play_item(self, sound_key: str):
        self.play(sound_key if sound_key in self.effects else "wood")

    def start_background_music(self):
        if self.enabled:
            self.bg_player.play()

    def stop_background_music(self):
        self.bg_player.stop()

    def play_random_ambient(self):
        self.play("drone")
        self.ambient_timer.start(random.randint(6000, 12000))

    def start_ambient(self):
        self.start_background_music()
        self.ambient_timer.start(random.randint(5000, 9000))

    def stop_ambient(self):
        self.ambient_timer.stop()
        self.stop_background_music()

    def play_ending_music(self, ending_type: str):
        self.stop_background_music()
        self.ambient_timer.stop()
        url = self.victory_url if ending_type == "win" else self.defeat_url
        self.ending_player.setSource(url)
        self.ending_player.setLoops(-1)
        self.ending_player.play()

    def stop_ending_music(self):
        self.ending_player.stop()


class EndingScreen(QWidget):
    def __init__(self, ending_type: str, audio: HorrorAudio):
        super().__init__()
        self.ending_type = ending_type
        self.audio = audio
        self.frame_index = 0
        self.total_frames = 16

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.art_label = QLabel()
        self.art_label.setAlignment(Qt.AlignCenter)
        self.art_label.setMinimumHeight(420)
        self.art_label.setScaledContents(True)

        if ending_type == "win":
            title_text = "Вы выбрались"
            subtitle_text = "Дверь открыта. Холодный рассвет встречает вас за порогом."
            title_color = "#ffe08a"
        else:
            title_text = "Монстр поймал вас"
            subtitle_text = "Тьма смыкается. Общежитие снова поглощает всё."
            title_color = "#ff4444"

        self.title_label = QLabel(title_text)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setFont(QFont("Segoe UI", 36, QFont.Black))
        self.title_label.setStyleSheet(f"color: {title_color}; padding: 12px;")

        self.subtitle_label = QLabel(subtitle_text)
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setFont(QFont("Segoe UI", 16))
        self.subtitle_label.setStyleSheet("color: #ffcccc; padding: 0 24px 12px;")

        self.back_button = QPushButton("В меню")
        self.back_button.setFixedHeight(50)
        self.back_button.setFixedWidth(200)
        self.back_button.setStyleSheet(
            """
            QPushButton {
                background-color: #1a0000;
                color: #ffcccc;
                border: 1px solid #7a1f1f;
                font-size: 16px;
                border-radius: 8px;
            }
            QPushButton:hover { background-color: #300000; }
            """
        )

        layout.addWidget(self.art_label, stretch=1)
        layout.addWidget(self.title_label)
        layout.addWidget(self.subtitle_label)
        layout.addWidget(self.back_button, alignment=Qt.AlignCenter)
        layout.addSpacing(20)

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.advance_frame)

        self.setAutoFillBackground(True)
        bg = "#0a1208" if ending_type == "win" else "#120000"
        self.apply_background(bg)

    def apply_background(self, color: str):
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor(color))
        self.setPalette(pal)

    def advance_frame(self):
        size = max(self.art_label.width(), 800), max(self.art_label.height(), 450)
        pixmap = make_ending_frame(
            self.ending_type, self.frame_index, self.total_frames, size[0], size[1]
        )
        self.art_label.setPixmap(pixmap)
        self.frame_index = (self.frame_index + 1) % self.total_frames

    def showEvent(self, event):
        super().showEvent(event)
        self.frame_index = 0
        self.audio.play_ending_music(self.ending_type)
        self.advance_frame()
        self.anim_timer.start(180)

    def hideEvent(self, event):
        super().hideEvent(event)
        self.anim_timer.stop()
        self.audio.stop_ending_music()


class GameScreen(QWidget):
    def __init__(self, on_good_ending, on_bad_ending, on_show_rules, audio: HorrorAudio):
        super().__init__()
        self.on_good_ending = on_good_ending
        self.on_bad_ending = on_bad_ending
        self.on_show_rules = on_show_rules
        self.audio = audio
        self.paused = False

        self.rooms = {
            # Floor 1
            "F1_R1": {
                "name": "Комната 101",
                "items": [
                    ("Стойка дежурного", "В ящике лежат старые ключ-карты и пустой фонарик.", "wood"),
                    ("Настенные часы", "Стрелки застыли на 03:17 и не двигаются.", "metal"),
                    ("Коврик у входа", "Под ковриком только пыль и мелкое стекло.", "cloth"),
                ],
                "neighbors": {"right": "F1_R2"},
            },
            "F1_R2": {
                "name": "Комната 102",
                "items": [
                    ("Стиральная машина", "Барабан медленно крутится, хотя питания нет.", "machine"),
                    ("Корзина белья", "Внутри мокрые простыни и порванный ремень.", "cloth"),
                    ("Таз с водой", "В черной воде плавает пуговица и чужой локон.", "water"),
                ],
                "neighbors": {"left": "F1_R1", "right": "F1_R3"},
            },
            "F1_R3": {
                "name": "Комната 103",
                "items": [
                    ("Газовая плита", "Конфорки холодные, но пахнет гарью.", "metal"),
                    ("Раковина", "Из крана капает темная вода.", "water"),
                    ("Кухонный шкаф", "На полке банка соли и ржавая ложка.", "wood"),
                ],
                "neighbors": {"left": "F1_R2", "right": "F1_R4", "upstairs": "F2_R3"},
            },
            "F1_R4": {
                "name": "Комната 104",
                "items": [
                    ("Стеллаж с коробками", "На коробках даты, которых не существует.", "wood"),
                    ("Металлический шкаф", "Дверца закрыта, внутри пусто.", "metal"),
                    ("Свернутый брезент", "Под брезентом только влажный цемент.", "cloth"),
                ],
                "neighbors": {"left": "F1_R3", "right": "F1_R5"},
            },
            "F1_R5": {
                "name": "Комната 105",
                "items": [
                    ("Старый шкаф", "Внутри пустые вешалки и запах сырости.", "wood"),
                    ("Потухшая лампа", "Стекло лампы покрыто трещинами.", "glass"),
                    ("Коробка с вещами", "На дне только пыль и мертвый жук.", "cloth"),
                ],
                "neighbors": {"left": "F1_R4"},
            },
            # Floor 2
            "F2_R1": {
                "name": "Комната 201",
                "items": [
                    ("Лестничный пролет", "Узкий проход между этажами.", "wood"),
                    ("Старый портрет", "Глаза на портрете будто следят за вами.", "paper"),
                    ("Разбитая рамка", "Под стеклом застряла выцветшая фотография.", "glass"),
                ],
                "neighbors": {"right": "F2_R2"},
            },
            "F2_R2": {
                "name": "Комната 202",
                "items": [
                    ("Двухъярусная кровать", "На матрасе отпечаток, будто кто-то только встал.", "cloth"),
                    ("Тумбочка", "Внутри обрывок расписания и сухая роза.", "wood"),
                    ("Торшер", "Лампочка мигает красным и снова гаснет.", "metal"),
                ],
                "neighbors": {"left": "F2_R1", "right": "F2_R3"},
            },
            "F2_R3": {
                "name": "Комната 203",
                "items": [
                    ("Письменный стол", "В ящике карандаш и испачканный журнал.", "wood"),
                    ("Радио", "Шум усиливается, когда вы подходите ближе.", "radio"),
                    ("Книжный шкаф", "Большинство книг вырваны из переплета.", "paper"),
                ],
                "neighbors": {"left": "F2_R2", "right": "F2_R4", "downstairs": "F1_R3", "upstairs": "F3_R3"},
            },
            "F2_R4": {
                "name": "Комната 204",
                "items": [
                    ("Раковина", "Из сливного отверстия тянет холодом.", "water"),
                    ("Ведро", "На дне ведра ржавая монета и темная вода.", "metal"),
                    ("Занавешенное зеркало", "Ткань влажная, будто кто-то дышал изнутри.", "glass"),
                ],
                "neighbors": {"left": "F2_R3", "right": "F2_R5"},
            },
            "F2_R5": {
                "name": "Комната 205",
                "items": [
                    ("Лестница-стремянка", "Деревянная лестница с царапинами.", "wood"),
                    ("Запертый люк", "На люке следы когтей, ведущие вверх.", "wood"),
                    ("Старый брезент", "Под ним только трубы и паутина.", "cloth"),
                ],
                "neighbors": {"left": "F2_R4"},
            },
            # Floor 3
            "F3_R1": {
                "name": "Комната 301",
                "items": [
                    ("Кровать с цепями", "Ремни на кровати натянуты сами.", "cloth"),
                    ("Тумба с дневником", "Последняя запись обрывается на полуслове.", "paper"),
                    ("Окно", "За стеклом только чернота.", "glass"),
                ],
                "neighbors": {"right": "F3_R2"},
            },
            "F3_R2": {
                "name": "Комната 302",
                "items": [
                    ("Печь", "Внутри печи что-то шевелится.", "metal"),
                    ("Котелок", "В котелке застыло темное варево.", "metal"),
                    ("Мешок с мукой", "Из мешка сыплется серая пыль.", "cloth"),
                ],
                "neighbors": {"left": "F3_R1", "right": "F3_R3"},
            },
            "F3_R3": {
                "name": "Комната 303",
                "items": [
                    ("Лестничная площадка", "Площадка между этажами.", "wood"),
                    ("Пожарный щит", "Стекло щита разбито изнутри.", "glass"),
                    ("Ведро с песком", "Песок влажный и холодный.", "metal"),
                ],
                "neighbors": {"left": "F3_R2", "right": "F3_R4", "downstairs": "F2_R3", "upstairs": "F4_R3"},
            },
            "F3_R4": {
                "name": "Комната 304",
                "items": [
                    ("Швейная машинка", "Иголка машинки двигается сама.", "machine"),
                    ("Манекен", "На манекене висит старая форма.", "cloth"),
                    ("Короб с нитками", "Нити спутаны в один узел.", "cloth"),
                ],
                "neighbors": {"left": "F3_R3", "right": "F3_R5"},
            },
            "F3_R5": {
                "name": "Комната 305 (Выход)",
                "items": [
                    ("Входная дверь", "Массивная дверь с замком. Это единственный выход наружу.", "creak"),
                    ("Цепь на двери", "Ржавая цепь дребезжит от каждого порыва.", "metal"),
                    ("Кривое зеркало", "В отражении вы выглядите на секунду иначе.", "glass"),
                ],
                "neighbors": {"left": "F3_R4"},
            },
            # Floor 4
            "F4_R1": {
                "name": "Комната 401",
                "items": [
                    ("Чердачный люк", "Из люка тянет ледяным ветром.", "creak"),
                    ("Сундук", "Крышка сундука приоткрыта.", "wood"),
                    ("Старая кукла", "У куклы выбиты глаза.", "cloth"),
                ],
                "neighbors": {"right": "F4_R2"},
            },
            "F4_R2": {
                "name": "Комната 402",
                "items": [
                    ("Колыбель", "Колыбель раскачивается без ветра.", "wood"),
                    ("Музыкальная шкатулка", "Мелодия играет на полтона ниже.", "metal"),
                    ("Одеяло", "На одеяле темные пятна.", "cloth"),
                ],
                "neighbors": {"left": "F4_R1", "right": "F4_R3"},
            },
            "F4_R3": {
                "name": "Комната 403",
                "items": [
                    ("Лестница наверх", "Лестница уходит на следующий этаж.", "wood"),
                    ("Сломанная мебель", "Куски дерева разбросаны по полу.", "wood"),
                    ("Фонарь", "Фонарь мигает и гаснет.", "metal"),
                ],
                "neighbors": {"left": "F4_R2", "right": "F4_R4", "downstairs": "F3_R3"},
            },
            "F4_R4": {
                "name": "Комната 404",
                "items": [
                    ("Антенна", "Провода антенны оборваны.", "metal"),
                    ("Радиоприемник", "Шипение не прекращается.", "radio"),
                    ("Стопка журналов", "На обложках одно и то же лицо.", "paper"),
                ],
                "neighbors": {"left": "F4_R3", "right": "F4_R5"},
            },
            "F4_R5": {
                "name": "Комната 405",
                "items": [
                    ("Клетка", "Дверца клетки захлопнута.", "metal"),
                    ("Гнездо из тряпок", "Внутри что-то шуршит.", "cloth"),
                    ("Когтистые следы", "Следы ведут к стене.", "wood"),
                ],
                "neighbors": {"left": "F4_R4"},
            },
        }

        self.room_ids = list(self.rooms.keys())
        self.room_coords = {}
        for floor_prefix, floor_rooms in FLOORS.items():
            for idx, room_id in enumerate(floor_rooms):
                self.room_coords[room_id] = (idx, 0)
        self.key_room = ""
        self.key_item_index = 0
        self.key_found = False
        self.player_room = "F1_R1"
        self.monster_room = "F2_R5"
        self.player_facing = "up"
        self.game_over = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 36, 36, 36)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        top_row.addStretch()
        self.rules_button = QPushButton("Правила игры")
        self.rules_button.setFixedHeight(40)
        self.rules_button.setStyleSheet(
            """
            QPushButton {
                background-color: #1a1010;
                color: #ffbcbc;
                border: 1px solid #6a3a3a;
                border-radius: 8px;
                padding: 0 14px;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #2a1818; }
            """
        )
        self.rules_button.clicked.connect(self.on_show_rules)
        top_row.addWidget(self.rules_button)
        self.quit_button = QPushButton("Выйти из игры")
        self.quit_button.setFixedHeight(40)
        self.quit_button.setStyleSheet(
            """
            QPushButton {
                background-color: #220000;
                color: #ffbcbc;
                border: 1px solid #8a2a2a;
                border-radius: 8px;
                padding: 0 14px;
                font-size: 14px;
            }
            QPushButton:hover { background-color: #350000; }
            """
        )
        self.quit_button.clicked.connect(self.quit_game)
        top_row.addWidget(self.quit_button)
        layout.addLayout(top_row)

        self.scene_label = QLabel()
        self.scene_label.setWordWrap(True)
        self.scene_label.setAlignment(Qt.AlignCenter)
        self.scene_label.setFont(QFont("Segoe UI", 20, QFont.Bold))
        self.scene_label.setStyleSheet("color: #d9d9d9;")

        self.map_container = QWidget()
        map_outer = QVBoxLayout(self.map_container)
        map_outer.setSpacing(6)
        map_title = QLabel(" ")
        map_title.setAlignment(Qt.AlignCenter)
        map_title.setStyleSheet("color: #ffaaaa; font-size: 14px;")
        map_outer.addWidget(map_title)

        self.map_grid = QGridLayout()
        self.map_grid.setSpacing(8)
        self.room_map_buttons: dict[str, QPushButton] = {}

        floor_rows = FLOOR_ROWS
        for row_idx, (floor_label, floor_rooms) in enumerate(floor_rows):
            floor_name = QLabel(floor_label)
            floor_name.setStyleSheet("color: #cc8888; font-weight: bold;")
            self.map_grid.addWidget(floor_name, row_idx, 0)
            for col_idx, room_id in enumerate(floor_rooms, start=1):
                button = QPushButton(room_number(room_id))
                button.setFixedSize(86, 50)
                button.clicked.connect(lambda _, rid=room_id: self.try_go_to_map_room(rid))
                self.room_map_buttons[room_id] = button
                self.map_grid.addWidget(button, row_idx, col_idx)

        map_outer.addLayout(self.map_grid)
        legend = QLabel(
            " "
        )
        legend.setAlignment(Qt.AlignCenter)
        legend.setStyleSheet("color: #996666; font-size: 15px;")
        map_outer.addWidget(legend)

        self.items_container = QWidget()
        items_layout = QVBoxLayout(self.items_container)
        items_layout.setSpacing(8)
        items_layout.setContentsMargins(120, 0, 120, 0)
        self.item_buttons = []
        for idx in range(3):
            button = QPushButton("")
            button.setFixedHeight(46)
            button.setStyleSheet(
                """
                QPushButton {
                    background-color: #180000;
                    color: #ffcece;
                    border: 1px solid #6d2424;
                    border-radius: 8px;
                    font-size: 15px;
                    text-align: left;
                    padding-left: 12px;
                }
                QPushButton:hover { background-color: #2a0000; }
                """
            )
            button.clicked.connect(lambda _, i=idx: self.inspect_item(i))
            self.item_buttons.append(button)
            items_layout.addWidget(button)

        self.escape_door_button = QPushButton("Открыть дверь выхода")
        self.escape_door_button.setFixedHeight(50)
        self.escape_door_button.setStyleSheet(
            """
            QPushButton {
                background-color: #300000;
                color: #ffd2d2;
                border: 1px solid #a63838;
                border-radius: 8px;
                font-size: 16px;
            }
            QPushButton:hover { background-color: #450000; }
            """
        )
        self.escape_door_button.clicked.connect(self.interact)

        self.monster_label = QLabel("")
        self.monster_label.setWordWrap(True)
        self.monster_label.setAlignment(Qt.AlignCenter)
        self.monster_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.monster_label.setStyleSheet("color: #cc9999; min-height: 46px;")

        self.warning_label = QLabel("")
        self.warning_label.setWordWrap(True)
        self.warning_label.setAlignment(Qt.AlignCenter)
        self.warning_label.setFont(QFont("Segoe UI", 18, QFont.Bold))
        self.warning_label.setStyleSheet("color: #ff5555; min-height: 130px;")

        layout.addWidget(self.scene_label)
        layout.addWidget(self.map_container)
        layout.addWidget(self.items_container)
        layout.addWidget(self.escape_door_button)
        layout.addWidget(self.monster_label)
        layout.addWidget(self.warning_label, alignment=Qt.AlignCenter)
        layout.addStretch()

        self.screech_overlay = QLabel(self)
        self.screech_overlay.setAlignment(Qt.AlignCenter)
        self.screech_overlay.setScaledContents(True)
        self.screech_overlay.hide()
        self.screech_pixmaps = [make_screech_pixmap(i) for i in range(3)]
        self.screech_hide_timer = QTimer(self)
        self.screech_hide_timer.setSingleShot(True)
        self.screech_hide_timer.timeout.connect(self.hide_screech_image)

        self.setFocusPolicy(Qt.StrongFocus)
        self.setAutoFillBackground(True)
        self.apply_dark_theme()

        self.warning_timer = QTimer(self)
        self.warning_timer.setSingleShot(True)
        self.warning_timer.timeout.connect(lambda: self.warning_label.setText(""))

        self.monster_timer = QTimer(self)
        self.monster_timer.timeout.connect(self.monster_turn)

        self.new_game(start_timer=False)

    def quit_game(self):
        self.audio.stop_ambient()
        QApplication.quit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "screech_overlay"):
            self.screech_overlay.setGeometry(self.rect())

    def show_screech_image(self):
        pixmap = random.choice(self.screech_pixmaps)
        self.screech_overlay.setPixmap(pixmap)
        self.screech_overlay.setGeometry(self.rect())
        self.screech_overlay.raise_()
        self.screech_overlay.show()
        self.screech_hide_timer.start(500)

    def hide_screech_image(self):
        self.screech_overlay.hide()

    def apply_dark_theme(self):
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor("#050000"))
        self.setPalette(pal)
        self.scene_label.setStyleSheet("color: #ffb3b3;")
        self.warning_label.setStyleSheet("color: #ff3333; min-height: 130px;")

    def pause_game(self):
        self.paused = True
        self.monster_timer.stop()
        self.hide_screech_image()

    def resume_game(self):
        if self.game_over:
            return
        self.paused = False
        if not self.monster_timer.isActive():
            self.monster_timer.start(MONSTER_TICK_MS)

    def new_game(self, start_timer=True):
        key_candidates = [
            rid for rid in self.room_ids if rid not in (EXIT_ROOM, self.player_room)
        ]
        self.key_room = random.choice(key_candidates)
        self.key_item_index = random.randint(0, 2)
        self.key_found = False
        self.player_room = "F1_R1"
        self.monster_room = random.choice(
            [room_id for room_id in self.room_ids if room_id != self.player_room]
        )
        self.player_facing = "up"
        self.game_over = False
        self.paused = False
        self.warning_label.setText("")
        self.monster_label.setText("")
        self.monster_timer.stop()
        if start_timer:
            self.monster_timer.start(MONSTER_TICK_MS)
        self.audio.start_ambient()
        self.update_view()
        if start_timer:
            self.monster_react_to_player()

    def get_player_floor(self, room_id: str) -> str:
        return room_id.split("_")[0]

    def get_floor_rooms(self, floor_prefix: str) -> list[str]:
        return FLOORS[floor_prefix]

    def get_clickable_rooms(self) -> set[str]:
        clickable: set[str] = set()
        current_floor = self.get_player_floor(self.player_room)
        for room_id in self.get_floor_rooms(current_floor):
            if room_id != self.player_room:
                clickable.add(room_id)

        room = self.rooms[self.player_room]
        if "upstairs" in room["neighbors"]:
            clickable.add(room["neighbors"]["upstairs"])
        if "downstairs" in room["neighbors"]:
            clickable.add(room["neighbors"]["downstairs"])
        return clickable

    def get_adjacent_rooms(self, room_id: str) -> list[str]:
        return list(self.rooms[room_id]["neighbors"].values())

    def get_available_moves(self) -> list[tuple[str, str]]:
        return [
            (room_number(room_id), room_id) for room_id in sorted(self.get_clickable_rooms())
        ]

    def bfs_next_step(self, start: str, goal: str):
        if start == goal:
            return None
        queue = deque([(start, [start])])
        visited = {start}
        while queue:
            current, path = queue.popleft()
            for neighbor in self.get_adjacent_rooms(current):
                if neighbor in visited:
                    continue
                new_path = path + [neighbor]
                if neighbor == goal:
                    return new_path[1]
                visited.add(neighbor)
                queue.append((neighbor, new_path))
        return None

    def update_map_buttons(self):
        allowed = self.get_clickable_rooms()
        for room_id, button in self.room_map_buttons.items():
            markers = []
            if room_id == EXIT_ROOM:
                markers.append("ДВЕРЬ")
            if room_id in STAIRS_ROOMS:
                markers.append("↕")
            if room_id == self.player_room:
                markers.append("ВЫ")
            if room_id == self.monster_room:
                markers.append("М")
            label = room_number(room_id)
            if markers:
                label = f"{label}\n{'/'.join(markers)}"
            button.setText(label)

            exit_style = "border:3px solid #ffcc00;color:#ffe8a0;background-color:#332200;"
            if room_id == self.player_room and room_id == self.monster_room:
                style = (
                    "background-color:#550000;color:#fff;border:3px solid #ff0000;"
                    "font-weight:bold;border-radius:8px;"
                )
                button.setEnabled(False)
            elif room_id == self.player_room:
                style = (
                    "background-color:#003322;color:#aaffcc;border:3px solid #00cc88;"
                    "font-weight:bold;border-radius:8px;"
                )
                button.setEnabled(False)
            elif room_id == EXIT_ROOM and room_id == self.monster_room:
                style = exit_style + "background-color:#553300;font-weight:bold;border-radius:8px;"
                button.setEnabled(room_id in allowed)
            elif room_id == EXIT_ROOM:
                style = exit_style + "font-weight:bold;border-radius:8px;"
                button.setEnabled(room_id in allowed)
            elif room_id == self.monster_room:
                style = (
                    "background-color:#440000;color:#ff8888;border:3px solid #ff3333;"
                    "font-weight:bold;border-radius:8px;"
                )
                button.setEnabled(room_id in allowed)
            elif room_id in allowed:
                style = (
                    "background-color:#1a0000;color:#ffd0d0;border:2px solid #33aa66;"
                    "border-radius:8px;"
                )
                button.setEnabled(True)
            else:
                style = (
                    "background-color:#100000;color:#664444;border:1px solid #331111;"
                    "border-radius:8px;"
                )
                button.setEnabled(False)
            button.setStyleSheet(style)

    def stairs_hint_text(self) -> str:
        room = self.rooms[self.player_room]
        parts = []
        if "downstairs" in room["neighbors"]:
            parts.append(f"вниз ({room_number(room['neighbors']['downstairs'])})")
        if "upstairs" in room["neighbors"]:
            parts.append(f"вверх ({room_number(room['neighbors']['upstairs'])})")
        if not parts:
            return "Лестницы здесь нет."
        return "Лестница: можно " + " и ".join(parts) + "."

    def update_view(self):
        room = self.rooms[self.player_room]
        stairs_hint = self.stairs_hint_text()

        self.scene_label.setText(f"{room['name']}\n{stairs_hint}")
        for idx, button in enumerate(self.item_buttons):
            item_name = room["items"][idx][0]
            button.setText(f"{idx + 1}. {item_name}")
        self.escape_door_button.setVisible(self.player_room == EXIT_ROOM)
        self.update_map_buttons()
        self.update_monster_sign()

    def try_go_to_map_room(self, target_room: str):
        if target_room == self.player_room:
            return
        self.go_to_room(target_room)

    def update_monster_sign(self):
        if self.player_room == self.monster_room:
            self.monster_label.setText(
                f"Монстр: комната {room_number(self.monster_room)} — здесь"
            )
            return
        player_floor = self.player_room.split("_")[0]
        monster_floor = self.monster_room.split("_")[0]
        if player_floor == monster_floor:
            px, _ = self.room_coords[self.player_room]
            mx, _ = self.room_coords[self.monster_room]
            if mx > px:
                direction = "справа"
            elif mx < px:
                direction = "слева"
            else:
                direction = "рядом"
            self.monster_label.setText(
                f"Монстр: комната {room_number(self.monster_room)} ({direction})"
            )
        else:
            floor_text = f"{monster_floor[1]} этаж"
            self.monster_label.setText(
                f"Монстр: комната {room_number(self.monster_room)} ({floor_text})"
            )

    def go_to_room(self, target_room: str):
        if self.game_over or self.paused:
            return
        if target_room == self.player_room:
            return
        allowed = self.get_clickable_rooms()
        if target_room not in allowed:
            self.show_warning(
                "Сюда нельзя пройти.\n"
                "Выберите комнату на своём этаже\n"
                "или лестницу (103/203/303/403)."
            )
            return

        old_floor = self.get_player_floor(self.player_room)
        new_floor = self.get_player_floor(target_room)
        self.player_room = target_room
        if random.random() < SCREECH_MOVE_CHANCE:
            self.show_screech_image()
        if old_floor != new_floor:
            if random.random() < SCREECH_FLOOR_CHANGE_CHANCE:
                self.show_screech_image()
            floor_num = new_floor[1]
            self.show_warning(f"Вы перешли на {floor_num}-й этаж.")
        if not self.paused:
            self.monster_react_to_player()
            self.check_monster_collision()
        self.update_view()

    def keyPressEvent(self, event):
        if self.game_over or self.paused:
            return

        key = event.key()
        move_map = {
            Qt.Key_W: "up",
            Qt.Key_Up: "up",
            Qt.Key_S: "down",
            Qt.Key_Down: "down",
            Qt.Key_A: "left",
            Qt.Key_Left: "left",
            Qt.Key_D: "right",
            Qt.Key_Right: "right",
        }

        if key in move_map:
            self.player_facing = move_map[key]
            direction = move_map[key]
            room = self.rooms[self.player_room]
            target = None
            if direction == "up" and "upstairs" in room["neighbors"]:
                target = room["neighbors"]["upstairs"]
            elif direction == "down" and "downstairs" in room["neighbors"]:
                target = room["neighbors"]["downstairs"]
            elif direction in ("left", "right"):
                target = room["neighbors"].get(direction)
            if target:
                self.go_to_room(target)
            elif direction in ("left", "right"):
                floor_rooms = self.get_floor_rooms(self.get_player_floor(self.player_room))
                idx = floor_rooms.index(self.player_room)
                if direction == "left" and idx > 0:
                    self.go_to_room(floor_rooms[idx - 1])
                elif direction == "right" and idx < len(floor_rooms) - 1:
                    self.go_to_room(floor_rooms[idx + 1])
                else:
                    self.show_warning("Прохода здесь нет.")
            else:
                self.show_warning("Прохода здесь нет.")
        elif key in (Qt.Key_Escape, Qt.Key_Q):
            self.audio.stop_ambient()
            QApplication.quit()
        elif key in (Qt.Key_1, Qt.Key_2, Qt.Key_3):
            self.inspect_item(key - Qt.Key_1)
        elif key == Qt.Key_E:
            self.interact()
        elif key in (Qt.Key_Space, Qt.Key_Shift):
            self.show_warning(" ")
        else:
            self.show_warning(" ")

    def inspect_item(self, index: int):
        if self.paused or self.game_over:
            return
        room = self.rooms[self.player_room]
        if index < 0 or index >= len(room["items"]):
            self.show_warning("Такого предмета здесь нет.")
            return

        item_name, item_desc, sound_key = room["items"][index]
        self.audio.play_item(sound_key)
        has_key_here = (
            not self.key_found
            and self.player_room == self.key_room
            and index == self.key_item_index
        )
        if has_key_here:
            self.key_found = True
            self.audio.play("key_found")
            self.show_inspection_result(item_name, item_desc, found_key=True)
            self.update_view()
            return

        if random.random() < SCREECH_INSPECT_CHANCE:
            self.show_screech_image()
        self.show_inspection_result(item_name, item_desc)

    def interact(self):
        if self.player_room == EXIT_ROOM:
            if self.key_found:
                self.game_over = True
                self.monster_timer.stop()
                self.audio.stop_ambient()
                self.on_good_ending()
            else:
                if random.random() < SCREECH_DOOR_LOCKED_CHANCE:
                    self.show_screech_image()
                self.show_warning("Дверь заперта.\nНайдите ключ в других комнатах.")
            return

        self.show_warning("Здесь нельзя выйти.\nИщите комнату 305 с дверью.")

    def monster_turn(self):
        if self.game_over or self.paused:
            return
        self.move_monster()
        self.monster_react_to_player()
        self.check_monster_collision()
        self.update_view()

    def move_monster(self):
        if random.random() < MONSTER_CHASE_CHANCE:
            next_room = self.bfs_next_step(self.monster_room, self.player_room)
        else:
            next_room = None

        if next_room:
            self.monster_room = next_room
        else:
            options = [
                room_id
                for room_id in self.get_adjacent_rooms(self.monster_room)
                if room_id != self.player_room or random.random() < 0.08
            ]
            if options:
                self.monster_room = random.choice(options)

        if random.random() < SCREECH_MONSTER_MOVE_CHANCE:
            self.show_screech_image()

    def monster_react_to_player(self):
        if self.paused:
            return
        self.update_monster_sign()
        if self.player_room == self.monster_room:
            self.show_warning("Монстр в этой комнате.\nЛучше уйти.")
            return

        player_floor = self.player_room.split("_")[0]
        monster_floor = self.monster_room.split("_")[0]

        if player_floor == monster_floor:
            px, _ = self.room_coords[self.player_room]
            mx, _ = self.room_coords[self.monster_room]
            if mx > px:
                relative = "справа"
            elif mx < px:
                relative = "слева"
            else:
                relative = "поблизости"
            clues = [
                f"Монстр где-то\n{relative}.",
                f"Опасность\n{relative}.",
                f"Чувствуется присутствие\n{relative}.",
            ]
        else:
            floor_text = f"на {monster_floor[1]} этаже"
            clues = [
                f"Монстр {floor_text}.",
                f"Опасность\n{floor_text}.",
                "Где-то в здании\nмонстр приближается.",
            ]

        if random.random() < SCREECH_MONSTER_CLUE_CHANCE:
            self.show_screech_image()
        if random.random() < 0.35:
            self.show_warning(random.choice(clues))

    def check_monster_collision(self):
        if self.paused:
            return
        if self.player_room == self.monster_room and not self.game_over:
            self.game_over = True
            self.monster_timer.stop()
            self.audio.stop_ambient()
            self.audio.play("caught")
            self.on_bad_ending()

    def show_inspection_result(
        self, item_name: str, item_desc: str, found_key: bool = False
    ):
        if found_key:
            self.warning_label.setTextFormat(Qt.RichText)
            self.warning_label.setText(
                f"Осмотр предмета:<br>{item_name}<br>"
                f"Результат: {item_desc}<br>"
                '<span style="color:#ffdd55;">Ключ найден! '
                "Бегите в комнату 305.</span>"
            )
            self.warning_timer.start(4500)
        else:
            self.warning_label.setTextFormat(Qt.PlainText)
            self.warning_label.setText(
                f"Осмотр предмета:\n{item_name}\nРезультат: {item_desc}"
            )
            self.warning_timer.start(2200)

    def show_warning(self, text: str):
        self.warning_label.setTextFormat(Qt.PlainText)
        self.warning_label.setText(text)
        self.warning_timer.start(2200)


class RulesScreen(QWidget):
    def __init__(self, on_back):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(16)

        title = QLabel("Правила игры")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Segoe UI", 32, QFont.Bold))
        title.setStyleSheet("color: #ff9a9a;")

        rules = QLabel(
            "Цель: найти ключ и открыть входную дверь в комнате 305.\n\n"
            "Управление:\n"
            "• Карта — нажмите на комнату на своём этаже, чтобы перейти.\n"
            "• Лестницы в комнатах 103, 203, 303, 403 — смена этажа.\n"
            "• Цифры 1, 2, 3 — осмотр предметов в комнате.\n"
            "• E — попытка открыть дверь (в комнате 305).\n"
            "• W, S, A, D — движение.\n"
            
            "Карта:\n"
            "• Золотая комната — выход (305).\n"
            "• Зелёная рамка — доступный переход.\n"
            "• ВЫ — вы, М — монстр, ↕ — лестница.\n\n"
            "Монстр медленно ходит по общежитию — не дайте ему догнать.\n"
        )
        rules.setWordWrap(True)
        rules.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        rules.setFont(QFont("Segoe UI", 14))
        rules.setStyleSheet("color: #ffcccc;")

        back_btn = QPushButton("Назад")
        back_btn.setFixedHeight(48)
        back_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #1a0000;
                color: #ffcccc;
                border: 1px solid #7a1f1f;
                border-radius: 10px;
                font-size: 16px;
            }
            QPushButton:hover { background-color: #300000; }
            """
        )
        back_btn.clicked.connect(on_back)

        layout.addWidget(title)
        layout.addWidget(rules, stretch=1)
        layout.addWidget(back_btn, alignment=Qt.AlignCenter)

        pal = self.palette()
        pal.setColor(QPalette.Window, QColor("#090000"))
        self.setPalette(pal)
        self.setAutoFillBackground(True)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dormitory nightmare")
        self.resize(1000, 820)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.menu_screen = QWidget()
        self.audio = HorrorAudio()
        self.rules_return_to = "menu"
        self.game_screen = GameScreen(
            on_good_ending=self.show_good_ending,
            on_bad_ending=self.show_bad_ending,
            on_show_rules=self.show_rules_from_game,
            audio=self.audio,
        )
        self.good_ending_screen = EndingScreen("win", self.audio)
        self.bad_ending_screen = EndingScreen("lose", self.audio)

        self.rules_screen = RulesScreen(on_back=self.leave_rules)
        self.build_menu()

        self.good_ending_screen.back_button.clicked.connect(self.back_to_menu)
        self.bad_ending_screen.back_button.clicked.connect(self.back_to_menu)

        self.stack.addWidget(self.menu_screen)
        self.stack.addWidget(self.rules_screen)
        self.stack.addWidget(self.game_screen)
        self.stack.addWidget(self.good_ending_screen)
        self.stack.addWidget(self.bad_ending_screen)
        self.stack.setCurrentWidget(self.menu_screen)

        self.apply_window_theme()

    def build_menu(self):
        layout = QVBoxLayout(self.menu_screen)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(18)

        title = QLabel("Dormitory nightmare")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Segoe UI", 40, QFont.Black))
        title.setStyleSheet("color: #ff9a9a;")

        subtitle = QLabel(
            "Четыре этажа. Двадцать комнат. Один ключ.\n"
            "Найдите ключ и откройте дверь в комнате 305 раньше, чем монстр найдёт вас."
        )
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setFont(QFont("Segoe UI", 14))
        subtitle.setStyleSheet("color: #ffcccc;")

        start_btn = QPushButton("Начать игру")
        start_btn.setFixedHeight(52)
        start_btn.setStyleSheet(self.menu_button_css())
        start_btn.clicked.connect(self.start_game)

        rules_btn = QPushButton("Правила игры")
        rules_btn.setFixedHeight(52)
        rules_btn.setStyleSheet(self.menu_button_css())
        rules_btn.clicked.connect(self.show_rules)

        exit_btn = QPushButton("Выход")
        exit_btn.setFixedHeight(52)
        exit_btn.setStyleSheet(self.menu_button_css())
        exit_btn.clicked.connect(QApplication.quit)

        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(20)
        layout.addWidget(start_btn)
        layout.addWidget(rules_btn)
        layout.addWidget(exit_btn)
        layout.addStretch()

    def menu_button_css(self):
        return """
        QPushButton {
            background-color: #1a0000;
            color: #ffcccc;
            border: 1px solid #7a1f1f;
            border-radius: 10px;
            font-size: 18px;
        }
        QPushButton:hover {
            background-color: #300000;
        }
        QPushButton:pressed {
            background-color: #0f0000;
        }
        """

    def apply_window_theme(self):
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor("#080000"))
        self.setPalette(pal)

    def show_menu(self):
        self.game_screen.pause_game()
        self.stack.setCurrentWidget(self.menu_screen)

    def show_rules(self):
        self.rules_return_to = "menu"
        self.game_screen.pause_game()
        self.stack.setCurrentWidget(self.rules_screen)

    def show_rules_from_game(self):
        self.rules_return_to = "game"
        self.game_screen.pause_game()
        self.stack.setCurrentWidget(self.rules_screen)

    def leave_rules(self):
        if self.rules_return_to == "game":
            self.stack.setCurrentWidget(self.game_screen)
            self.game_screen.resume_game()
            self.game_screen.setFocus()
        else:
            self.show_menu()

    def start_game(self):
        self.game_screen.new_game()
        self.stack.setCurrentWidget(self.game_screen)
        self.game_screen.setFocus()

    def show_good_ending(self):
        self.stack.setCurrentWidget(self.good_ending_screen)

    def show_bad_ending(self):
        self.stack.setCurrentWidget(self.bad_ending_screen)

    def back_to_menu(self):
        self.game_screen.pause_game()
        self.game_screen.audio.stop_ambient()
        self.game_screen.audio.stop_ending_music()
        self.stack.setCurrentWidget(self.menu_screen)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
