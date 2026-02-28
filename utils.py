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
    When frozen, saves data next to the .exe file.
    When running as a script, saves data in the current working directory.
    """
    if getattr(sys, 'frozen', False):
        # Save data next to the executable
        return os.path.dirname(sys.executable)
    else:
        return os.getcwd()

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

