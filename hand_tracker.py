"""MediaPipe-based two-hand tracking with temporal landmark smoothing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import cv2
import mediapipe as mp
import numpy as np

from config import TRACKING, TrackingConfig


@dataclass
class TrackedHand:
    """A single detected hand prepared for rendering and later interactions."""

    label: str
    confidence: float
    landmarks: np.ndarray  # Shape: (21, 3), normalized x/y/z.
    pixels: np.ndarray  # Shape: (21, 2), integer image coordinates.

    @property
    def wrist(self) -> Tuple[int, int]:
        return tuple(self.pixels[0])

    @property
    def thumb_tip(self) -> Tuple[int, int]:
        return tuple(self.pixels[4])

    @property
    def index_tip(self) -> Tuple[int, int]:
        return tuple(self.pixels[8])


class LandmarkSmoother:
    """Exponential smoother that keeps independent state for each hand."""

    def __init__(self, alpha: float, reset_after_frames: int) -> None:
        if not 0.0 < alpha <= 1.0:
            raise ValueError("alpha must be in the range (0, 1].")

        self.alpha = alpha
        self.reset_after_frames = reset_after_frames
        self._positions: Dict[str, np.ndarray] = {}
        self._missed_frames: Dict[str, int] = {}

    def update(self, key: str, points: np.ndarray) -> np.ndarray:
        previous = self._positions.get(key)
        if previous is None or previous.shape != points.shape:
            smoothed = points.copy()
        else:
            smoothed = previous + self.alpha * (points - previous)

        self._positions[key] = smoothed
        self._missed_frames[key] = 0
        return smoothed

    def end_frame(self, visible_keys: set[str]) -> None:
        for key in list(self._positions):
            if key in visible_keys:
                continue

            missed = self._missed_frames.get(key, 0) + 1
            self._missed_frames[key] = missed

            if missed >= self.reset_after_frames:
                self._positions.pop(key, None)
                self._missed_frames.pop(key, None)

    def clear(self) -> None:
        self._positions.clear()
        self._missed_frames.clear()


class HandTracker:
    """Tracks up to two hands and returns stable landmark coordinates."""

    def __init__(self, config: TrackingConfig = TRACKING) -> None:
        self.config = config
        self._mp_hands = mp.solutions.hands
        self._hands = self._mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=config.max_hands,
            model_complexity=config.model_complexity,
            min_detection_confidence=config.min_detection_confidence,
            min_tracking_confidence=config.min_tracking_confidence,
        )
        self._smoother = LandmarkSmoother(
            alpha=config.smoothing_alpha,
            reset_after_frames=config.lost_hand_reset_frames,
        )

    def process(self, frame_bgr: np.ndarray) -> List[TrackedHand]:
        if frame_bgr is None or frame_bgr.size == 0:
            return []

        height, width = frame_bgr.shape[:2]
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        frame_rgb.flags.writeable = False
        result = self._hands.process(frame_rgb)

        hands: List[TrackedHand] = []
        visible_keys: set[str] = set()

        if not result.multi_hand_landmarks:
            self._smoother.end_frame(visible_keys)
            return hands

        label_counts: Dict[str, int] = {}

        for index, hand_landmarks in enumerate(result.multi_hand_landmarks):
            label = "Hand"
            confidence = 0.0

            if result.multi_handedness and index < len(result.multi_handedness):
                classification = result.multi_handedness[index].classification[0]
                label = classification.label
                confidence = float(classification.score)

            label_counts[label] = label_counts.get(label, 0) + 1
            duplicate_number = label_counts[label]
            tracking_key = label if duplicate_number == 1 else f"{label}_{duplicate_number}"
            visible_keys.add(tracking_key)

            normalized = np.array(
                [[point.x, point.y, point.z] for point in hand_landmarks.landmark],
                dtype=np.float32,
            )
            normalized = self._smoother.update(tracking_key, normalized)

            pixels = np.empty((21, 2), dtype=np.int32)
            pixels[:, 0] = np.clip(normalized[:, 0] * width, 0, width - 1).astype(np.int32)
            pixels[:, 1] = np.clip(normalized[:, 1] * height, 0, height - 1).astype(np.int32)

            hands.append(
                TrackedHand(
                    label=label,
                    confidence=confidence,
                    landmarks=normalized,
                    pixels=pixels,
                )
            )

        self._smoother.end_frame(visible_keys)

        # Stable display order also helps later when creating the four canvas corners.
        hands.sort(key=lambda hand: int(hand.pixels[0, 0]))
        return hands

    def close(self) -> None:
        self._hands.close()
        self._smoother.clear()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
