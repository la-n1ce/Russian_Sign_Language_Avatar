# src_ds/dactyl_synthesizer.py - только то, что нужно для генерации

import json
import os
import numpy as np
from typing import List, Dict
import glob


class DactylSynthesizer:
    """
    Синтезатор дактильной азбуки.
    Превращает текст в последовательность анимаций букв.
    """

    def __init__(self, animations_dir="data/dactyl/animations"):
        self.animations_dir = animations_dir
        self.letter_animations = {}
        self.load_animations()

    def load_animations(self):
        """Загружает все анимации букв из JSON файлов"""
        print("Загрузка анимаций букв...")

        # Ищем все JSON файлы в папке
        json_files = glob.glob(os.path.join(self.animations_dir, "*.json"))

        for filepath in json_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # Ожидаем структуру: {"letter": "а", "frames": [...]}
                if 'letter' in data and 'frames' in data:
                    letter = data['letter']
                    self.letter_animations[letter] = data
                    print(f"  ✓ Загружена буква '{letter}' ({len(data['frames'])} кадров)")
            except Exception as e:
                print(f"  ✗ Ошибка загрузки {filepath}: {e}")

        print(f"Загружено {len(self.letter_animations)} букв")

    def text_to_letters(self, text: str) -> List[str]:
        """Разбивает текст на буквы (только русские)"""
        # Приводим к нижнему регистру
        text = text.lower()

        # Оставляем только русские буквы
        letters = []
        for char in text:
            if 'а' <= char <= 'я' or char == 'ё':
                letters.append(char)

        return letters

    def create_transition(self, from_frames: List, to_frames: List, num_frames: int = 5) -> List:
        """
        Создает плавный переход между двумя анимациями
        """
        if not from_frames or not to_frames:
            return []

        # Берем последний кадр первой анимации и первый кадр второй
        last_frame = from_frames[-1]['landmarks']
        first_frame = to_frames[0]['landmarks']

        transition = []
        for i in range(num_frames):
            alpha = i / num_frames

            # Интерполяция между кадрами
            interpolated = []
            for j in range(len(last_frame)):
                interpolated.append({
                    'x': (1 - alpha) * last_frame[j]['x'] + alpha * first_frame[j]['x'],
                    'y': (1 - alpha) * last_frame[j]['y'] + alpha * first_frame[j]['y'],
                    'z': (1 - alpha) * last_frame[j]['z'] + alpha * first_frame[j]['z']
                })

            transition.append({
                'frame': i,
                'landmarks': interpolated,
                'is_transition': True
            })

        return transition

    def synthesize(self, text: str, loop: bool = False) -> Dict:
        """
        Синтезирует анимацию для текста

        Args:
            text: входной текст
            loop: зациклить анимацию

        Returns:
            словарь с анимацией
        """
        letters = self.text_to_letters(text)

        if not letters:
            return {
                'success': False,
                'error': 'Нет русских букв в тексте'
            }

        # Проверяем, все ли буквы есть в базе
        missing = [l for l in letters if l not in self.letter_animations]
        if missing:
            return {
                'success': False,
                'error': f'Нет анимаций для букв: {", ".join(missing)}'
            }

        # Собираем все кадры
        all_frames = []

        for i, letter in enumerate(letters):
            # Получаем анимацию буквы
            letter_anim = self.letter_animations[letter]
            frames = letter_anim['frames']

            # Добавляем кадры буквы
            for frame in frames:
                frame_copy = frame.copy()
                frame_copy['letter'] = letter
                all_frames.append(frame_copy)

            # Добавляем переход к следующей букве (кроме последней)
            if i < len(letters) - 1:
                next_letter = letters[i + 1]
                next_frames = self.letter_animations[next_letter]['frames']

                transition = self.create_transition(frames, next_frames)
                all_frames.extend(transition)

        # Если нужно зациклить, добавляем переход от последней буквы к первой
        if loop and len(letters) > 1:
            last_frames = self.letter_animations[letters[-1]]['frames']
            first_frames = self.letter_animations[letters[0]]['frames']
            transition = self.create_transition(last_frames, first_frames)
            all_frames.extend(transition)

        # Создаем метаданные
        fps = 30  # стандартный FPS
        duration = len(all_frames) / fps

        return {
            'success': True,
            'metadata': {
                'text': text,
                'letters': letters,
                'total_frames': len(all_frames),
                'fps': fps,
                'duration': duration,
                'loop': loop
            },
            'frames': all_frames
        }

    def export_to_json(self, animation: Dict, filename: str = None):
        """Сохраняет анимацию в JSON файл"""
        if not filename:
            # Генерируем имя из текста
            text = animation['metadata']['text'][:20]
            filename = f"dactyl_{text}.json"

        output_path = os.path.join('output', filename)
        os.makedirs('output', exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(animation, f, indent=2, ensure_ascii=False)

        print(f"✅ Анимация сохранена: {output_path}")
        return output_path


# Пример использования
if __name__ == "__main__":
    # Создаем синтезатор
    synth = DactylSynthesizer("data/dactyl/animations")

    # Тестируем
    text = input("Введите текст: ")

    animation = synth.synthesize(text, loop=True)

    if animation['success']:
        print(f"\n✓ Успешно!")
        print(f"  Буквы: {' → '.join(animation['metadata']['letters'])}")
        print(f"  Кадров: {animation['metadata']['total_frames']}")
        print(f"  Длительность: {animation['metadata']['duration']:.2f} сек")

        # Сохраняем
        synth.export_to_json(animation)
    else:
        print(f"\n✗ Ошибка: {animation['error']}")