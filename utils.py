import os
import sys

def get_base_path():
    """
    Get the application's base path.
    If the application is frozen (packaged by PyInstaller), it returns the temporary `_MEIPASS` directory.
    If it's running as a script, it returns the directory of this file (the project root).
    """
    if getattr(sys, 'frozen', False):
        # Running as compiled PyInstaller executable
        return sys._MEIPASS
    else:
        # Running as a normal Python script
        return os.path.dirname(os.path.abspath(__file__))

def get_data_dir():
    """
    Get the directory where user data (like sessions) should be saved.
    On frozen macOS builds, save to Application Support because the app bundle
    may be translocated to a read-only location.
    On other frozen builds, save data next to the executable.
    When running as a script, saves data in the current working directory.
    """
    if getattr(sys, 'frozen', False):
        if sys.platform == "darwin":
            app_name = os.path.splitext(os.path.basename(sys.executable))[0] or "main"
            data_dir = os.path.join(
                os.path.expanduser("~"),
                "Library",
                "Application Support",
                app_name,
            )
        else:
            data_dir = os.path.dirname(sys.executable)
    else:
        data_dir = os.getcwd()

    os.makedirs(data_dir, exist_ok=True)
    return data_dir

def setup_dummy_stdout_stderr():
    """
    Prevent 'NoneType object has no attribute write' errors when running
    in PyInstaller --windowed mode (where sys.stdout and sys.stderr are None).
    """
    class DummyFile:
        def write(self, x): pass
        def flush(self): pass
        def isatty(self): return False
    
    if sys.stdout is None:
        sys.stdout = DummyFile()
    if sys.stderr is None:
        sys.stderr = DummyFile()

