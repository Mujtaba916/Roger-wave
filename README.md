# HoloWeave — Phase 1

Premium real-time dual-hand tracking for the HoloWeave spatial canvas project.

## Run inside your existing conda environment

```bash
conda activate YOUR_ENV_NAME
python -m pip install -r requirements.txt
python main.py
```

Python 3.10 or 3.11 is recommended for this pinned MediaPipe build.

## Controls

- `Q` or `Esc`: close
- `H`: show/hide HUD
- `L`: show/hide small landmarks
- `F`: fullscreen

## Files

- `main.py`: camera loop and controls
- `config.py`: camera, tracker, and theme settings
- `hand_tracker.py`: MediaPipe tracking and smoothing
- `renderer.py`: premium holographic visualization
