# src_ds/dactyl_extractor.py

import cv2
import mediapipe as mp
import json
import os
import numpy as np
from datetime import datetime
from typing import Optional, List, Dict
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time


class DactylVideoExtractor:
    """
    Извлекает анимации рук из видео для дактильной азбуки.

    Использование:
        1. Запустите программу
        2. Выберите букву
        3. Нажмите "Старт" и покажите жест
        4. Программа автоматически определит руку и сохранит анимацию
    """

    def __init__(self):
        # Инициализация MediaPipe
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,  # для дактиля достаточно одной руки
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils

        # Папки для сохранения
        self.raw_videos_dir = "data/dactyl/raw_videos"
        self.animations_dir = "data/dactyl/animations"
        os.makedirs(self.raw_videos_dir, exist_ok=True)
        os.makedirs(self.animations_dir, exist_ok=True)

        # Параметры записи
        self.recording = False
        self.current_letter = None
        self.recorded_frames = []
        self.frames_to_record = 45  # 1.5 секунды при 30 fps

        # GUI
        self.root = None
        self.video_label = None
        self.status_label = None
        self.letter_var = None
        self.cap = None

    def run_gui(self):
        """Запускает графический интерфейс для сбора данных"""
        self.root = tk.Tk()
        self.root.title("Сбор данных для дактильной азбуки")
        self.root.geometry("900x700")

        # Верхняя панель с информацией
        info_frame = ttk.Frame(self.root, padding="10")
        info_frame.pack(fill=tk.X)

        ttk.Label(info_frame, text="Дактильная азбука - сбор данных",
                  font=('Arial', 16, 'bold')).pack()

        # Панель управления
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)

        # Выбор буквы
        letter_frame = ttk.Frame(control_frame)
        letter_frame.pack(fill=tk.X, pady=5)

        ttk.Label(letter_frame, text="Буква:", font=('Arial', 12)).pack(side=tk.LEFT, padx=5)

        self.letter_var = tk.StringVar()
        letters = ['а', 'б', 'в', 'г', 'д', 'е', 'ё', 'ж', 'з', 'и', 'й',
                   'к', 'л', 'м', 'н', 'о', 'п', 'р', 'с', 'т', 'у', 'ф',
                   'х', 'ц', 'ч', 'ш', 'щ', 'ъ', 'ы', 'ь', 'э', 'ю', 'я']

        letter_combo = ttk.Combobox(letter_frame, textvariable=self.letter_var,
                                    values=letters, state='readonly', width=5)
        letter_combo.pack(side=tk.LEFT, padx=5)

        # Кнопки управления
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X, pady=10)

        self.start_btn = ttk.Button(button_frame, text="▶ Начать запись",
                                    command=self.start_recording, state='normal')
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(button_frame, text="■ Остановить",
                                   command=self.stop_recording, state='disabled')
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        self.save_btn = ttk.Button(button_frame, text="💾 Сохранить",
                                   command=self.save_recording, state='disabled')
        self.save_btn.pack(side=tk.LEFT, padx=5)

        # Информация о статусе
        self.status_label = ttk.Label(control_frame, text="Готов к работе",
                                      font=('Arial', 10))
        self.status_label.pack(pady=5)

        # Видео отображение
        video_frame = ttk.Frame(self.root)
        video_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)

        self.video_label = ttk.Label(video_frame)
        self.video_label.pack(expand=True, fill=tk.BOTH)

        # Прогресс бар
        self.progress = ttk.Progressbar(control_frame, length=400, mode='determinate')
        self.progress.pack(pady=10)

        # Статистика
        stats_frame = ttk.LabelFrame(self.root, text="Статистика", padding="10")
        stats_frame.pack(fill=tk.X, padx=10, pady=10)

        self.stats_text = tk.Text(stats_frame, height=8, width=50)
        self.stats_text.pack(fill=tk.X)
        self.update_stats()

        # Запуск видео
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        self.update_video()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def update_video(self):
        """Обновляет видео с веб-камеры"""
        if self.cap is not None:
            ret, frame = self.cap.read()
            if ret:
                # Зеркальное отображение
                frame = cv2.flip(frame, 1)

                # Обработка MediaPipe
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.hands.process(frame_rgb)

                # Рисуем landmarks
                display_frame = frame.copy()
                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        self.mp_drawing.draw_landmarks(
                            display_frame,
                            hand_landmarks,
                            self.mp_hands.HAND_CONNECTIONS,
                            landmark_drawing_spec=self.mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2),
                            connection_drawing_spec=self.mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=1)
                        )

                        # Если записываем, сохраняем кадр
                        if self.recording and len(self.recorded_frames) < self.frames_to_record:
                            # Сохраняем landmarks
                            frame_landmarks = []
                            for lm in hand_landmarks.landmark:
                                frame_landmarks.append({
                                    'x': lm.x,
                                    'y': lm.y,
                                    'z': lm.z
                                })

                            self.recorded_frames.append({
                                'frame': len(self.recorded_frames),
                                'landmarks': frame_landmarks
                            })

                            # Обновляем прогресс
                            progress_val = (len(self.recorded_frames) / self.frames_to_record) * 100
                            self.progress['value'] = progress_val

                            if len(self.recorded_frames) >= self.frames_to_record:
                                self.stop_recording()
                                self.save_btn['state'] = 'normal'
                                self.status_label.config(text="✅ Запись завершена! Нажмите Сохранить")

                # Добавляем информацию на кадр
                if self.recording:
                    cv2.putText(display_frame, f"ЗАПИСЬ: {len(self.recorded_frames)}/{self.frames_to_record}",
                                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

                if self.current_letter:
                    cv2.putText(display_frame, f"Буква: {self.current_letter.upper()}",
                                (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

                # Конвертируем для Tkinter
                rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                img = tk.PhotoImage(data=cv2.imencode('.png', rgb_frame)[1].tobytes())
                self.video_label.config(image=img)
                self.video_label.image = img

            self.root.after(30, self.update_video)

    def start_recording(self):
        """Начинает запись"""
        letter = self.letter_var.get()
        if not letter:
            messagebox.showwarning("Предупреждение", "Выберите букву!")
            return

        self.current_letter = letter
        self.recording = True
        self.recorded_frames = []
        self.progress['value'] = 0

        self.start_btn['state'] = 'disabled'
        self.stop_btn['state'] = 'normal'
        self.save_btn['state'] = 'disabled'

        self.status_label.config(text=f"📹 Запись буквы '{letter.upper()}'... Покажите жест")

    def stop_recording(self):
        """Останавливает запись"""
        self.recording = False
        self.start_btn['state'] = 'normal'
        self.stop_btn['state'] = 'disabled'

        if len(self.recorded_frames) > 0:
            self.save_btn['state'] = 'normal'
            self.status_label.config(text=f"⏸ Запись остановлена. Кадров: {len(self.recorded_frames)}")
        else:
            self.status_label.config(text="Запись остановлена (нет кадров)")

    def save_recording(self):
        """Сохраняет записанные кадры"""
        if len(self.recorded_frames) < 10:
            messagebox.showwarning("Предупреждение", "Слишком мало кадров!")
            return

        # Создаем имя файла с временной меткой
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.current_letter}_{timestamp}.json"
        filepath = os.path.join(self.animations_dir, filename)

        # Подготавливаем данные
        data = {
            'letter': self.current_letter,
            'timestamp': timestamp,
            'fps': 30,
            'num_frames': len(self.recorded_frames),
            'frames': self.recorded_frames
        }

        # Сохраняем
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        self.save_btn['state'] = 'disabled'
        self.recorded_frames = []

        # Обновляем статистику
        self.update_stats()

        messagebox.showinfo("Успех", f"Анимация сохранена!\n{filename}")
        self.status_label.config(text="💾 Сохранено. Можно записывать следующую букву")

    def update_stats(self):
        """Обновляет статистику собранных данных"""
        self.stats_text.delete(1.0, tk.END)

        # Считаем файлы по буквам
        letters_count = {}
        total_files = 0

        if os.path.exists(self.animations_dir):
            for filename in os.listdir(self.animations_dir):
                if filename.endswith('.json'):
                    total_files += 1
                    letter = filename.split('_')[0]
                    letters_count[letter] = letters_count.get(letter, 0) + 1

        self.stats_text.insert(tk.END, f"Всего записей: {total_files}\n\n")
        self.stats_text.insert(tk.END, "По буквам:\n")

        # Показываем все буквы алфавита
        all_letters = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
        for letter in all_letters:
            count = letters_count.get(letter, 0)
            status = "✅" if count > 0 else "⬜"
            self.stats_text.insert(tk.END, f"{status} {letter.upper()}: {count} записей\n")

    def on_closing(self):
        """Закрытие приложения"""
        if self.cap is not None:
            self.cap.release()
        self.root.destroy()


# Пакетный режим для обработки уже записанных видео
class BatchVideoProcessor:
    """
    Обрабатывает уже существующие видео в папке raw_videos
    и создает из них анимации
    """

    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=True,  # для видео лучше True
            max_num_hands=1,
            model_complexity=1,
            min_detection_confidence=0.7
        )

        self.raw_videos_dir = "data/dactyl/raw_videos"
        self.animations_dir = "data/dactyl/animations"
        os.makedirs(self.animations_dir, exist_ok=True)

    def process_video(self, video_path: str, letter: str) -> bool:
        """
        Обрабатывает одно видео и создает JSON с анимацией

        Args:
            video_path: путь к видео файлу
            letter: буква, которой соответствует видео

        Returns:
            bool: успех обработки
        """
        print(f"Обработка видео {video_path} для буквы '{letter}'...")

        cap = cv2.VideoCapture(video_path)
        frames_data = []

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Берем каждый 2-й кадр для уменьшения размера
            if frame_idx % 2 == 0:
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = self.hands.process(frame_rgb)

                if results.multi_hand_landmarks:
                    # Берем первую руку
                    hand_landmarks = results.multi_hand_landmarks[0]

                    landmarks = []
                    for lm in hand_landmarks.landmark:
                        landmarks.append({
                            'x': lm.x,
                            'y': lm.y,
                            'z': lm.z
                        })

                    frames_data.append({
                        'frame': len(frames_data),
                        'landmarks': landmarks
                    })

            frame_idx += 1

        cap.release()

        if len(frames_data) < 10:
            print(f"  ✗ Недостаточно кадров с руками: {len(frames_data)}")
            return False

        # Сохраняем результат
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{letter}_{timestamp}.json"
        filepath = os.path.join(self.animations_dir, filename)

        data = {
            'letter': letter,
            'timestamp': timestamp,
            'fps': fps,
            'num_frames': len(frames_data),
            'frames': frames_data
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"  ✓ Сохранено {len(frames_data)} кадров в {filename}")
        return True

    def process_all_videos(self):
        """Обрабатывает все видео в папке raw_videos"""
        # Ищем все видео файлы
        video_extensions = ('.mp4', '.avi', '.mov', '.mkv')

        for filename in os.listdir(self.raw_videos_dir):
            if filename.lower().endswith(video_extensions):
                # Из имени файла пытаемся определить букву
                # Ожидаем формат: "а_20240315.mp4" или "б_запись1.mp4"
                letter = filename.split('.')[0].lower()
                print(letter)

                if len(letter) == 1 and ('а' <= letter <= 'я' or letter == 'ё'):
                    video_path = os.path.join(self.raw_videos_dir, filename)
                    self.process_video(video_path, letter)
                else:
                    print(f"Пропущен {filename}: не удалось определить букву")


if __name__ == "__main__":
    import sys

    print("Дактильная азбука - Инструмент сбора данных")
    print("=" * 50)
    print("1. Интерактивный режим (с веб-камерой)")
    print("2. Пакетный режим (обработка готовых видео)")

    choice = input("Выберите режим (1/2): ").strip()

    if choice == "1":
        extractor = DactylVideoExtractor()
        extractor.run_gui()
    elif choice == "2":
        processor = BatchVideoProcessor()
        processor.process_all_videos()
    else:
        print("Неверный выбор")