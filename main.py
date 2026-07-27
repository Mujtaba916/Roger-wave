"""HoloWeave Phase 1: premium real-time dual-hand tracking."""

from __future__ import annotations

import os
import time

import cv2
from gesture_detector import GestureDetector
from config import CAMERA, WINDOW_NAME
from hand_tracker import HandTracker
from renderer import PremiumRenderer


def open_camera() -> cv2.VideoCapture:
    """Open the configured webcam and request the target resolution/FPS."""
    backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
    capture = cv2.VideoCapture(CAMERA.device_index, backend)

    if not capture.isOpened():
        capture.release()
        # Some Windows camera drivers do not cooperate with DirectShow.
        capture = cv2.VideoCapture(CAMERA.device_index)

    if not capture.isOpened():
        raise RuntimeError(
            "Could not open the webcam. Close other camera applications or "
            "change CAMERA.device_index in config.py."
        )

    capture.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA.width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA.height)
    capture.set(cv2.CAP_PROP_FPS, CAMERA.fps)
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return capture


def main() -> None:
    capture = open_camera()
    renderer = PremiumRenderer()
    gesture_detector = GestureDetector()

    show_hud = True
    show_landmarks = True
    fullscreen = False

    previous_time = time.perf_counter()
    smoothed_fps = 0.0

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_NAME, CAMERA.width, CAMERA.height)

    try:
        with HandTracker() as tracker:
            while True:
                success, frame = capture.read()
                if not success:
                    raise RuntimeError("The webcam stopped returning frames.")

                if CAMERA.mirror:
                    frame = cv2.flip(frame, 1)

                hands = tracker.process(frame)

                hologram_active = gesture_detector.detect(
                    hands
                )

                current_time = time.perf_counter()
                delta = max(current_time - previous_time, 1e-6)
                instant_fps = 1.0 / delta
                previous_time = current_time
                smoothed_fps = (
                    instant_fps if smoothed_fps == 0.0
                    else smoothed_fps * 0.90 + instant_fps * 0.10
                )

                output = renderer.render(
                    frame,
                    hands,
                    fps=smoothed_fps,
                    show_landmarks=show_landmarks,
                    show_hud=show_hud,
                    hologram_active=hologram_active,
                )
                cv2.imshow(WINDOW_NAME, output)

                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord("h"):
                    show_hud = not show_hud
                elif key == ord("l"):
                    show_landmarks = not show_landmarks
                elif key == ord("f"):
                    fullscreen = not fullscreen
                    mode = cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL
                    cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, mode)

    finally:
        capture.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as error:
        print(f"\n[HoloWeave error] {error}\n")
        raise
