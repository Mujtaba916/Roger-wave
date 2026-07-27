"""Premium OpenCV renderer for HoloWeave Phase 1."""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple
import time 
import cv2
import numpy as np

from config import THEME, Theme
from hand_tracker import TrackedHand

Point = Tuple[int, int]

# MediaPipe hand skeleton connections.
HAND_CONNECTIONS: Sequence[Tuple[int, int]] = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
)

ANCHOR_INDICES = (4, 8)  # Thumb tip and index fingertip.


class PremiumRenderer:
    def __init__(self, theme: Theme = THEME) -> None:
        self.theme = theme
        self._vignette: np.ndarray | None = None
        self._vignette_shape: Tuple[int, int] | None = None
        self.metal_phase = 0
        self.display_text = "Welcome to Roger World "
        self.text_speed = 3
    def render(
        self,
        frame: np.ndarray,
        hands: List[TrackedHand],
        fps: float,
        show_landmarks: bool = True,
        show_hud: bool = True,
        hologram_active: bool = False,
    ) -> np.ndarray:
        canvas = self._grade_frame(frame)
        self._draw_grid(canvas)

        
        detail = np.zeros_like(canvas)

        for hand_index, hand in enumerate(hands):

            color = self.theme.cyan
            self._draw_hand( detail, hand, color, show_landmarks)

        if hologram_active and len(hands) == 2:
            self._draw_dual_hand_link(
                    detail,
                    canvas,
                    hands
            )


        canvas = cv2.addWeighted(canvas, 1.0, detail, 1.0, 0)

        if show_hud:
            self._draw_hud(canvas, hands, fps)

        return canvas

    def _grade_frame(self, frame: np.ndarray) -> np.ndarray:
        graded = cv2.convertScaleAbs(frame, alpha=0.92, beta=-8)
        height, width = graded.shape[:2]

        if self._vignette_shape != (height, width):
            y, x = np.ogrid[:height, :width]
            center_x, center_y = width / 2.0, height / 2.0
            distance = np.sqrt(
                ((x - center_x) / max(center_x, 1)) ** 2
                + ((y - center_y) / max(center_y, 1)) ** 2
            )
            self._vignette = np.clip(1.06 - 0.34 * distance, 0.63, 1.0).astype(np.float32)
            self._vignette_shape = (height, width)

        vignette = self._vignette[..., None]
        return np.clip(graded.astype(np.float32) * vignette, 0, 255).astype(np.uint8)

    def _draw_grid(self, frame: np.ndarray) -> None:
        height, width = frame.shape[:2]
        overlay = np.zeros_like(frame)

        spacing = max(72, width // 16)
        for x in range(0, width, spacing):
            cv2.line(overlay, (x, 0), (x, height), (38, 42, 55), 1, cv2.LINE_AA)
        for y in range(0, height, spacing):
            cv2.line(overlay, (0, y), (width, y), (38, 42, 55), 1, cv2.LINE_AA)

        cv2.addWeighted(frame, 1.0, overlay, 0.22, 0, dst=frame)

    def _draw_hand(
        self,
        detail: np.ndarray,
        hand: TrackedHand,
        color: Tuple[int, int, int],
        show_landmarks: bool,
    ) -> None:
        points = hand.pixels

        for start_index, end_index in HAND_CONNECTIONS:
            start = tuple(points[start_index])
            end = tuple(points[end_index])


            # thin wireframe
            cv2.line(
                detail,
                start,
                end,
                self.theme.white,
                1,
                cv2.LINE_AA
            )

        if show_landmarks:
            for index, point_array in enumerate(points):
                point = tuple(point_array)
                if index in ANCHOR_INDICES:
                    continue
                
                cv2.circle(
                    detail,
                    point,
                    2,
                    self.theme.white,
                    -1,
                    cv2.LINE_AA
                )

                cv2.circle(
                    detail,
                    point,
                    3,
                    color,
                    1,
                    cv2.LINE_AA
                )

        for anchor_index in ANCHOR_INDICES:
            self._draw_anchor( detail, tuple(points[anchor_index]), color,)

        self._draw_tracking_brackets(detail, points, color)
        self._draw_hand_label(detail, hand, color)

    def _draw_anchor(
        self,
        detail: np.ndarray,
        center: Point,
        color: Tuple[int, int, int],
    ) -> None:
        x, y = center
    

        cv2.circle(detail, center, 13, color, 2, cv2.LINE_AA)
        cv2.circle(detail, center, 5, self.theme.white, -1, cv2.LINE_AA)
        cv2.line(detail, (x - 20, y), (x - 14, y), color, 1, cv2.LINE_AA)
        cv2.line(detail, (x + 14, y), (x + 20, y), color, 1, cv2.LINE_AA)
        cv2.line(detail, (x, y - 20), (x, y - 14), color, 1, cv2.LINE_AA)
        cv2.line(detail, (x, y + 14), (x, y + 20), color, 1, cv2.LINE_AA)

    def _draw_tracking_brackets(
        self,
        frame: np.ndarray,
        points: np.ndarray,
        color: Tuple[int, int, int],
    ) -> None:
        height, width = frame.shape[:2]
        min_x = max(int(points[:, 0].min()) - 24, 8)
        max_x = min(int(points[:, 0].max()) + 24, width - 8)
        min_y = max(int(points[:, 1].min()) - 24, 8)
        max_y = min(int(points[:, 1].max()) + 24, height - 8)
        length = max(16, min(34, (max_x - min_x) // 4))

        segments = (
            ((min_x, min_y + length), (min_x, min_y), (min_x + length, min_y)),
            ((max_x - length, min_y), (max_x, min_y), (max_x, min_y + length)),
            ((min_x, max_y - length), (min_x, max_y), (min_x + length, max_y)),
            ((max_x - length, max_y), (max_x, max_y), (max_x, max_y - length)),
        )
        for a, b, c in segments:
            cv2.line(frame, a, b, color, 2, cv2.LINE_AA)
            cv2.line(frame, b, c, color, 2, cv2.LINE_AA)

    def _draw_hand_label(
        self,
        frame: np.ndarray,
        hand: TrackedHand,
        color: Tuple[int, int, int],
    ) -> None:
        x = int(hand.pixels[:, 0].min())
        y = max(28, int(hand.pixels[:, 1].min()) - 32)
        text = f"{hand.label.upper()}  {hand.confidence * 100:04.1f}%"

        (text_width, text_height), _ = cv2.getTextSize(
            text, cv2.FONT_HERSHEY_DUPLEX, 0.48, 1
        )
        panel_start = (max(8, x), max(4, y - text_height - 8))
        panel_end = (panel_start[0] + text_width + 16, y + 7)

        overlay = frame.copy()
        cv2.rectangle(overlay, panel_start, panel_end, self.theme.panel, -1)
        cv2.addWeighted(overlay, 0.74, frame, 0.26, 0, dst=frame)
        cv2.line(frame, panel_start, (panel_start[0], panel_end[1]), color, 2)
        cv2.putText(
            frame,
            text,
            (panel_start[0] + 9, y),
            cv2.FONT_HERSHEY_DUPLEX,
            0.48,
            self.theme.white,
            1,
            cv2.LINE_AA,
        )

    def _draw_dual_hand_link(
        self,
        detail: np.ndarray,
        canvas: np.ndarray,
        hands: List[TrackedHand],
        ) -> None:
   

        # hand_tracker.py already sorts hands from left to right on the screen.
        screen_left_hand = hands[0]
        screen_right_hand = hands[1]

        # Four corners of the holographic canvas.
        left_index = screen_left_hand.index_tip
        right_index = screen_right_hand.index_tip
        right_thumb = screen_right_hand.thumb_tip
        left_thumb = screen_left_hand.thumb_tip

        corners = [
            left_index,
            right_index,
            right_thumb,
            left_thumb,
        ]

        polygon = np.array(corners, dtype=np.int32)

       
        # Create inner metal panel
        center = np.mean(polygon, axis=0)

        inner_polygon = (
            center +
            (polygon - center) * 0.90
            ).astype(np.int32)


        # ---------------------------------------------------------
        # Opaque Dark Iron Box Material
        # ---------------------------------------------------------

        iron_surface = np.zeros_like(detail)

       

        # ---------------------------------------------------------
        # 3D floating shadow depth
        # ---------------------------------------------------------

        shadow = np.zeros_like(detail)

        shadow_polygon = polygon + np.array([8, 10])

        cv2.fillPoly(
            shadow,
            [shadow_polygon],
            (5, 7, 10),
            lineType=cv2.LINE_AA
        )

        shadow = cv2.GaussianBlur(
            shadow,
            (25,25),
            0
        )

        detail[:] = cv2.addWeighted(
            detail,
            1.0,
            shadow,
            0.55,
            0
        )

        # Main gunmetal body
        cv2.fillPoly(
            iron_surface,
            [polygon],
            (34, 36, 42),
            lineType=cv2.LINE_AA,
        )


        # Inner metal panel
        inner_polygon = (
            center +
            (polygon - center) * 0.94
            ).astype(np.int32)


        cv2.fillPoly(
            iron_surface,
            [inner_polygon],
            (34,36,42),
            lineType=cv2.LINE_AA,
        )


        # ---------------------------------------------------------
        # TRUE OPAQUE IRON OBJECT
        # ---------------------------------------------------------

        mask = np.zeros(detail.shape[:2], dtype=np.uint8)

        cv2.fillPoly(
            mask,
            [polygon],
            255
        )


        # remove everything behind the object

        canvas[mask == 255] = iron_surface[mask == 255]


        




       # ---------------------------------------------------------
        # Premium 3D Metal Bevel
        # ---------------------------------------------------------


        # Outer black depth edge

        cv2.polylines(
            detail,
            [polygon],
            True,
            (5,7,10),
            7,
            cv2.LINE_AA
        )


        # Bright machined iron edge

        cv2.polylines(
            detail,
            [polygon],
            True,
            (120,130,145),
            2,
            cv2.LINE_AA
        )


        # Inner bevel line

        inner_bevel = (
            center +
            (polygon-center)*0.92
            ).astype(np.int32)


        cv2.polylines(
            detail,
            [inner_bevel],
            True,
            (70,80,95),
            2,
            cv2.LINE_AA
        )

        self._draw_hologram_text(
            canvas,
            polygon
        )
       
       
        
       # ---------------------------------------------------------
        # Premium metal corner bolts
        # ---------------------------------------------------------

        for corner in corners:


            # dark socket

            cv2.circle(
                detail,
                corner,
                8,
                (15,18,22),
                -1,
                cv2.LINE_AA
            )


            # metal ring

            cv2.circle(
                 detail,
                corner,
                5,
                (180,185,195),
                -1,
                cv2.LINE_AA
            )


            # center shadow

            cv2.circle(
                detail,
                corner,
                2,
                (60,70,80),
                -1,
                cv2.LINE_AA
            )
           
       
    @staticmethod
    def _draw_dashed_line(
        frame: np.ndarray,
        start: Point,
        end: Point,
        color: Tuple[int, int, int],
        thickness: int,
        dash: int,
        gap: int,
    ) -> None:
        start_array = np.asarray(start, dtype=np.float32)
        end_array = np.asarray(end, dtype=np.float32)
        vector = end_array - start_array
        length = float(np.linalg.norm(vector))
        if length < 1.0:
            return

        direction = vector / length
        position = 0.0
        while position < length:
            segment_end = min(position + dash, length)
            a = tuple(np.round(start_array + direction * position).astype(int))
            b = tuple(np.round(start_array + direction * segment_end).astype(int))
            cv2.line(frame, a, b, color, thickness, cv2.LINE_AA)
            position += dash + gap

    def _draw_hud(self, frame: np.ndarray, hands: List[TrackedHand], fps: float) -> None:
        height, width = frame.shape[:2]
        dual_lock = len(hands) == 2
        status = "DUAL LOCK" if dual_lock else "SCANNING"
        status_color = self.theme.success if dual_lock else self.theme.warning

        self._draw_panel(frame, (24, 22), (380, 116), alpha=0.74)
        cv2.line(frame, (24, 22), (24, 116), self.theme.cyan, 3, cv2.LINE_AA)
        cv2.putText(
            frame,
            "ROGERWAVE ",
            (46, 57),
            cv2.FONT_HERSHEY_DUPLEX,
            0.78,
            self.theme.white,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            "PHASE 01 / SPATIAL HAND ACQUISITION",
            (46, 82),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.40,
            self.theme.muted,
            1,
            cv2.LINE_AA,
        )
        cv2.circle(frame, (49, 101), 4, status_color, -1, cv2.LINE_AA)
        cv2.putText(
            frame,
            status,
            (61, 106),
            cv2.FONT_HERSHEY_DUPLEX,
            0.47,
            status_color,
            1,
            cv2.LINE_AA,
        )

        right_panel_x = max(24, width - 272)
        self._draw_panel(frame, (right_panel_x, 22), (width - 24, 103), alpha=0.74)
        cv2.putText(
            frame,
            f"TRACKED HANDS  {len(hands)}/2",
            (right_panel_x + 18, 54),
            cv2.FONT_HERSHEY_COMPLEX,
            0.48,
            self.theme.white,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            f"RENDER  {fps:05.1f} FPS",
            (right_panel_x + 18, 80),
            cv2.FONT_HERSHEY_COMPLEX,
            0.43,
            self.theme.muted,
            1,
            cv2.LINE_AA,
        )

        footer = "Q / ESC  EXIT     H  HUD     L  LANDMARKS     F  FULLSCREEN"
        cv2.putText(
            frame,
            footer,
            (26, height - 24),
            cv2.FONT_HERSHEY_COMPLEX,
            0.42,
            self.theme.muted,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            f"{width} x {height}",
            (width - 116, height - 24),
            cv2.FONT_HERSHEY_DUPLEX,
            0.42,
            self.theme.muted,
            1,
            cv2.LINE_AA,
        )

    def _draw_panel(
        self,
        frame: np.ndarray,
        top_left: Point,
        bottom_right: Point,
        alpha: float,
    ) -> None:
        overlay = frame.copy()
        cv2.rectangle(overlay, top_left, bottom_right, self.theme.panel, -1)
        cv2.rectangle(overlay, top_left, bottom_right, (60, 68, 88), 1)
        cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0, dst=frame)


    def _draw_hologram_text(
        self,
        frame: np.ndarray,
        polygon: np.ndarray,
    ) -> None:

        if not hasattr(self, "text_x"):
            self.text_x = None 
            self.text_state = "moving"
            self.text_timer = 0

        text = self.display_text

        font = cv2.FONT_HERSHEY_COMPLEX
       

        # Rectangle corners
        top_left = polygon[0].astype(np.float32)
        top_right = polygon[1].astype(np.float32)
        bottom_right = polygon[2].astype(np.float32)
        bottom_left = polygon[3].astype(np.float32)

        width = int(np.linalg.norm(top_right - top_left))
        height = int(np.linalg.norm(bottom_left - top_left))

        scale = max(0.4, min(width / 400, height / 80))
        thickness = 1

        if width != getattr(self, "last_width", 0):
            self.text_x = width 
            self.last_width = width

        if width <= 0 or height <= 0:
            return

        if self.text_x is None:
            self.text_x = width 

        # Text size
        (text_width, text_height), _ = cv2.getTextSize(
            text,
            font,
            scale,
            thickness
        )


        text_layer = np.zeros(
            (
                height,
                width,
                4
            ),
            dtype=np.uint8
        )


        # Glow layer
        glow = np.zeros_like(text_layer)

        cv2.putText(
            glow,
            text,
            ((width - text_width)//2, int(height/2 + text_height/2)),
            font,
            scale,
            (255,255,255,180),
            thickness + 5,
            cv2.LINE_AA
        )


        glow_rgb = glow[:,:,:3]

        glow_rgb = cv2.GaussianBlur(
            glow_rgb,
            (15,15),
            0
        )

        text_layer[:,:,:3] = cv2.addWeighted(
            text_layer[:,:,:3],
            1.0,
            glow_rgb,
            0.35,
            0
        )

        # Main white text
        cv2.putText(
            text_layer,
            text,
            ((width - text_width)//2, int(height/2 + text_height/2)),
            font,
            scale,
            (255,255,255,180),
            thickness,
            cv2.LINE_AA
        )


        


        self.text_x = 0



        # Create source rectangle for perspective
        src = np.float32(
            [
                [0,0],
                [text_layer.shape[1],0],
                [text_layer.shape[1],text_layer.shape[0]],
                [0,text_layer.shape[0]]
            ]
        )


        

        dst = np.array(
        [
            top_left,
            top_right,
            bottom_right,
            bottom_left
        ],
        dtype=np.float32
        )

        
        matrix = cv2.getPerspectiveTransform(
            src,
            dst
        )


        warped_text = cv2.warpPerspective(
            text_layer[:,:,:3],
            matrix,
            (
                frame.shape[1],
                frame.shape[0]
            )
        )


        # White hologram text overlay
        mask = np.any(
            warped_text > 0,
            axis=2
        )

        # hologram glow
        glow_mask = np.any(
            warped_text > 0,
            axis=2
        )

        frame[glow_mask] = (
            frame[glow_mask].astype(np.float32) * 0.75 +
            warped_text[glow_mask].astype(np.float32) * 0.25
        ).astype(np.uint8)


        frame[mask] = (
            frame[mask] * 0.45 +
            warped_text[mask] * 0.55
        ).astype(np.uint8)
   
