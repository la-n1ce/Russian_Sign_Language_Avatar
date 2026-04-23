import sys
import cv2
import mediapipe as mp
import json
import os
from datetime import datetime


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
        self.animations_dir = "../data/dactyl/animations"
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
                letter = filename.split('_')[0].lower()

                if len(letter) == 1 and ('а' <= letter <= 'я' or letter == 'ё'):
                    video_path = os.path.join(self.raw_videos_dir, filename)
                    self.process_video(video_path, letter)
                else:
                    print(f"Пропущен {filename}: не удалось определить букву")


if __name__ == "__main__":
    processor = BatchVideoProcessor()
    processor.process_all_videos()