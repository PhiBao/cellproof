"""Secure ZIP access without extraction (DECISIONS D17)."""
import zipfile
from ..errors import InputError, LimitError

MAX_COMPRESSED = 50 * 1024 * 1024
MAX_UNCOMPRESSED = 200 * 1024 * 1024
MAX_ENTRIES = 2000
MAX_PER_ENTRY = 100 * 1024 * 1024
MAX_RATIO = 100

def _unsafe(name):
    if not name:
        return True
    n = name.replace("\\", "/")
    if n.startswith("/") or n.startswith("\\"):
        return True
    if len(n) >= 2 and n[1] == ":":
        return True
    parts = n.split("/")
    if ".." in parts:
        return True
    return False

class Archive:
    def __init__(self, path=None, data=None, max_uncompressed=MAX_UNCOMPRESSED, max_entries=MAX_ENTRIES):
        self.max_uncompressed = max_uncompressed
        self.max_entries = max_entries
        try:
            if data is not None:
                import io
                self.zf = zipfile.ZipFile(io.BytesIO(data))
            else:
                self.zf = zipfile.ZipFile(path)
        except zipfile.BadZipFile as e:
            raise InputError(f"Not a valid .xlsx file (bad zip archive): {e}") from e
        except FileNotFoundError as e:
            raise InputError(f"Workbook not found: {path}") from e
        except OSError as e:
            raise InputError(f"Cannot open workbook: {e}") from e
        self._infos = {}
        total = 0
        compressed_total = 0
        names = self.zf.namelist()
        if len(names) > max_entries:
            raise LimitError(f"Archive has {len(names)} entries; limit is {max_entries}")
        for name in names:
            if name in self._infos:
                raise InputError(f"Duplicate archive entry: {name}")
            if _unsafe(name):
                # Skip unsafe members silently (never open them); inventory via names.
                continue
            try:
                info = self.zf.getinfo(name)
            except KeyError:
                continue
            # Encrypted flag bit 0x1
            if info.flag_bits & 0x1:
                raise InputError(f"Encrypted workbook entry not supported: {name}")
            if info.file_size > MAX_PER_ENTRY:
                raise LimitError(f"Archive entry {name} is too large ({info.file_size} bytes)")
            total += info.file_size
            compressed_total += max(info.compress_size, 1)
            if total > max_uncompressed:
                raise LimitError(f"Uncompressed size exceeds limit ({max_uncompressed} bytes)")
            if info.file_size > 0 and info.compress_size > 0:
                ratio = info.file_size / info.compress_size
                if ratio > MAX_RATIO:
                    raise LimitError(f"Archive entry {name} compression ratio {ratio:.0f}:1 exceeds {MAX_RATIO}:1 (possible zip bomb)")
            self._infos[name] = info
        if compressed_total > MAX_COMPRESSED:
            raise LimitError(f"Compressed size exceeds limit ({MAX_COMPRESSED} bytes)")
        self.names = list(self._infos.keys())
        self.total_uncompressed = total

    def has(self, name):
        return name in self._infos

    def read(self, name):
        if name not in self._infos:
            raise InputError(f"Missing required file inside workbook: {name}")
        try:
            return self.zf.read(name)
        except zipfile.BadZipFile as e:
            raise InputError(f"Corrupt archive entry {name}: {e}") from e
        except RuntimeError as e:
            raise InputError(f"Cannot read archive entry {name}: {e}") from e

    def read_optional(self, name):
        if name not in self._infos:
            return None
        return self.read(name)

    def close(self):
        try:
            self.zf.close()
        except Exception:
            pass
