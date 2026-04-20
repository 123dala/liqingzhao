# Desktop Pet

Minimal runtime-only repository for the desktop pet app.

## What is included

- `main.py`: local launcher
- `src/desktop_pet/`: application code
- `assets/`: pet animations, display config, and local ASR model files
- `requirements.txt`: Python dependencies

## Quick start

1. Create a virtual environment.
2. Install dependencies.
3. Run the app.

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

## Optional API setup

The pet UI can start without API keys, but chat and text-to-speech need them.

1. Copy `api_keys.example.env` to `api_keys.env`.
2. Fill in the values you want to use.
3. Put `api_keys.env` in one of these places:
   - the project root
   - the `.local` folder
   - the same folder as the packaged executable
4. Restart the app.

## Runtime data

The app writes local state to `.local/`, including:

- `user_settings.json`
- `sessions/`
- local caches

These files are intentionally not tracked by Git.

## Notes

- The repo is source-first: clone it, install dependencies, then run `python main.py`.
- Voice recognition uses the bundled local model/cache path logic in the app.
- If microphone support fails on Windows, install the system components needed by `pyaudio`.
