import sys

from desktop_pet.core.paths import artifact_root, data_root, project_root, resource_root


def get_base_path():
    return str(resource_root())


def get_data_dir():
    return str(data_root())


def get_project_root():
    return str(project_root())


def get_artifact_dir():
    return str(artifact_root())


def setup_dummy_stdout_stderr():
    """
    Prevent 'NoneType object has no attribute write' errors when running
    in PyInstaller --windowed mode (where sys.stdout and sys.stderr are None).
    """

    class DummyFile:
        def write(self, x):
            pass

        def flush(self):
            pass

        def isatty(self):
            return False

    if sys.stdout is None:
        sys.stdout = DummyFile()
    if sys.stderr is None:
        sys.stderr = DummyFile()
