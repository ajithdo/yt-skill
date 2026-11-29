# Vendored: claude-video (`/watch`)

- **Source:** https://github.com/bradautomates/claude-video
- **Commit:** `03ceb42f7fa2c4439aca01752118044baabffb8f` (2026-09-25), version 0.3.2
- **Licence:** MIT. See `LICENSE` in this folder. Copyright Bradley Bonanno.

Only the Python scripts are included. They were read and reviewed before being vendored:
- The base runtime uses only the Python standard library.
- Network calls go to YouTube (via yt-dlp) and, when the Gemini engine is used, Google's Gemini API.

## Local changes

1. **`scripts/download.py`:** the format rule was changed from `bv*[height<=720]` to `bv*[height<=1280][width<=1280]`. The original rule treats a vertical Short's long side as its height, so Shorts downloaded at 360x640. With the change they download at 720x1280.
2. **`scripts/setup.py`:** the optional WhisperX setup no longer downloads and runs the uv installer script (`irm … | iex` / `curl … | sh`). It stops and asks the user to install uv themselves.
