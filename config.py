"""Central configuration for HoloWeave Phase 1."""

from dataclasses import dataclass
from typing import Tuple

Color = Tuple[int, int, int]  # OpenCV uses BGR order.


@dataclass(frozen=True)
class CameraConfig:
    device_index: int = 0
    width: int = 1280
    height: int = 720
    fps: int = 60
    mirror: bool = True


@dataclass(frozen=True)
class TrackingConfig:
    max_hands: int = 2
    model_complexity: int = 1
    min_detection_confidence: float = 0.65
    min_tracking_confidence: float = 0.70
    smoothing_alpha: float = 0.34
    lost_hand_reset_frames: int = 12


@dataclass(frozen=True)
class Theme:
    # Premium holographic palette (BGR).
    cyan: Color = (255, 224, 70)
    cyan_soft: Color = (220, 160, 45)
    violet: Color = (255, 90, 220)
    violet_soft: Color = (180, 55, 145)
    white: Color = (245, 248, 255)
    muted: Color = (155, 166, 183)
    dark: Color = (15, 18, 26)
    panel: Color = (22, 26, 38)
    success: Color = (120, 245, 160)
    warning: Color = (85, 190, 255)
        # Dark iron hologram material
    iron_dark: Color = (35, 38, 45)
    iron_light: Color = (70, 75, 85)
    iron_edge: Color = (110, 130, 150)


CAMERA = CameraConfig()
TRACKING = TrackingConfig()
THEME = Theme()

WINDOW_NAME = "holowaves | Phase 1 - Dual Hand Tracking"
