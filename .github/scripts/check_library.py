# Loads the installed SeaBreeze library, checks the sbapi_* exports and runs a probe without devices
import ctypes
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
headers = list(root.glob("**/api/seabreezeapi/SeaBreezeAPI.h"))
if not headers:
    sys.exit("SeaBreezeAPI.h not found under " + str(root))
text = re.sub(r"/\*.*?\*/", "", headers[0].read_text(encoding="latin-1"), flags=re.S)
names = sorted(set(re.findall(r"DLL_DECL[\w\s\*]*?\b(sbapi_\w+)\s*\(", text)))

libs = [p for pattern in ("**/SeaBreeze.dll", "**/libseabreeze.so", "**/libseabreeze.dylib") for p in root.glob(pattern)]
if not libs:
    sys.exit("SeaBreeze library not found under " + str(root))
lib = ctypes.CDLL(str(libs[0]))

missing = [n for n in names if not hasattr(lib, n)]
print(f"{libs[0].name}: {len(names) - len(missing)} of {len(names)} sbapi functions exported")
for n in missing:
    print("  missing:", n)

lib.sbapi_initialize()
print("probe found", lib.sbapi_probe_devices(), "device(s)")
lib.sbapi_shutdown()
sys.exit(1 if missing or "sbapi_eeprom_write_slot" not in names else 0)
