import posixpath
import zipfile

MAX_REQUIREMENTS_BYTES = 1_000_000  # 1 MB is far more than any requirements.txt

# Folders that can contain unrelated requirements.txt files
_IGNORED_FOLDERS = {"__MACOSX", "venv", ".venv", "env", "node_modules", "site-packages", ".git"}


def find_requirements_in_zip(file_obj):
    """Read requirements.txt straight out of an uploaded ZIP.

    Nothing is extracted to disk, so there is no temp folder, no leftover files from
    earlier uploads, and no path-traversal risk from the ZIP's contents.

    Returns (path_inside_zip, text), or None if the ZIP has no requirements.txt.
    Raises zipfile.BadZipFile if the upload is not a valid ZIP.
    """
    with zipfile.ZipFile(file_obj) as archive:
        candidates = []
        for info in archive.infolist():
            if info.is_dir():
                continue
            parts = info.filename.split("/")
            if parts[-1] != "requirements.txt":
                continue
            if any(p in _IGNORED_FOLDERS for p in parts[:-1]):
                continue
            candidates.append(info)

        if not candidates:
            return None

        # Use the one closest to the project root
        best = min(candidates, key=lambda i: (i.filename.count("/"), i.filename))
        if best.file_size > MAX_REQUIREMENTS_BYTES:
            raise ValueError("requirements.txt is too large")

        text = archive.read(best).decode("utf-8-sig", errors="replace")
        return posixpath.normpath(best.filename), text
