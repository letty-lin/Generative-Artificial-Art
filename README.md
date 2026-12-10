# Procedural Stargazer lily

The [final animation](lily_growth.mp4) is a 9-second portrait video at 690 × 766 and 24 fps. See the [final creative brief](PROMPT.md).

## Render

Install Python, ffmpeg with libx264, and an OpenGL 3.3 EGL runtime. Then run:

```sh
python -m pip install numpy==2.3.5 Pillow==13.0.0 moderngl==5.13.0 glcontext==3.2.0
python lily_animation.py --previews-only
python lily_animation.py
```

The script generates four checkpoint PNGs and streams all 216 frames directly to ffmpeg.
