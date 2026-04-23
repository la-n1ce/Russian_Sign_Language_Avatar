# src_ds/simple_visualizer.py

import json
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np


class SimpleDactylViewer:
    """
    Простой визуализатор для проверки анимаций
    """

    def __init__(self):
        # Соединения пальцев (индексы точек)
        self.hand_connections = [
            [0, 1], [1, 2], [2, 3], [3, 4],  # большой
            [0, 5], [5, 6], [6, 7], [7, 8],  # указательный
            [0, 9], [9, 10], [10, 11], [11, 12],  # средний
            [0, 13], [13, 14], [14, 15], [15, 16],  # безымянный
            [0, 17], [17, 18], [18, 19], [19, 20]  # мизинец
        ]

    def load_animation(self, json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            self.animation = json.load(f)
        self.current_frame = 0

    def draw_frame(self, frame_data, ax):
        ax.clear()

        # Получаем landmarks
        landmarks = frame_data['landmarks']

        # Преобразуем в numpy массив
        points = np.array([[lm['x'], lm['y'], lm['z']] for lm in landmarks])

        # Нормализуем для отображения
        points[:, 0] = points[:, 0] * 2 - 1  # x в [-1, 1]
        points[:, 1] = 1 - points[:, 1] * 2  # y в [1, -1] (переворачиваем)

        # Рисуем соединения
        for conn in self.hand_connections:
            i, j = conn
            ax.plot([points[i, 0], points[j, 0]],
                    [points[i, 1], points[j, 1]],
                    'b-', linewidth=2, alpha=0.5)

        # Рисуем точки
        ax.scatter(points[:, 0], points[:, 1], c='red', s=50)

        # Добавляем номера точек для отладки
        for i, (x, y, z) in enumerate(points):
            ax.annotate(str(i), (x, y), fontsize=8, ha='center')

        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)

        # Информация
        letter = frame_data.get('letter', '?')
        is_transition = frame_data.get('is_transition', False)

        title = f"Буква: {letter}"
        if is_transition:
            title += " (переход)"

        ax.set_title(title)
        ax.set_xlabel(f"Кадр {frame_data['frame']}")

    def animate(self, frame):
        if frame < len(self.animation['frames']):
            self.draw_frame(self.animation['frames'][frame], self.ax)

    def show(self):
        if not hasattr(self, 'animation'):
            print("Сначала загрузите анимацию")
            return

        fig, self.ax = plt.subplots(figsize=(10, 8))

        anim = FuncAnimation(
            fig,
            self.animate,
            frames=len(self.animation['frames']),
            interval=1000 / 30,  # 30 fps
            repeat=True
        )

        plt.show()


if __name__ == "__main__":
    viewer = SimpleDactylViewer()
    viewer.load_animation("output/dactyl_привет я гоша.json")
    viewer.show()