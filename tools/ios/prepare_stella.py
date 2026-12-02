# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare the Stella 64-bit Android port APK for the ARM recomp build.

The public Recomp project accepts the original 1.1.5 APK. The supplied
64-bit port instead wraps its original 32-bit ARM game library as
libA32_Purple.so. This creates a minimal APK in the layout expected by the
extractor and updates the *temporary build checkout's* Stella library hash.
It never writes game data into the repository tree.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_apk", type=Path)
    parser.add_argument("prepared_apk", type=Path)
    parser.add_argument("game_spec", type=Path)
    args = parser.parse_args()

    with zipfile.ZipFile(args.source_apk) as source:
        library_name = "lib/arm64-v8a/libA32_Purple.so"
        library = source.read(library_name)
        if library[:4] != b"\x7fELF" or library[4] != 1 or library[18:20] != b"\x28\x00":
            raise SystemExit("The port APK does not contain a 32-bit ARM ELF game library")
        assets = [entry for entry in source.infolist() if entry.filename.startswith("assets/")]
        if not any(entry.filename == "assets/data/scripts_common/gamelogic.lua" for entry in assets):
            raise SystemExit("The port APK is missing Stella's game assets")
        digest = hashlib.sha256(library).hexdigest()

        args.prepared_apk.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.prepared_apk, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as target:
            target.writestr("lib/armeabi-v7a/libPurple.so", library)
            for entry in assets:
                target.writestr(entry, source.read(entry))

    spec = json.loads(args.game_spec.read_text(encoding="utf-8"))
    spec["sha256"] = digest
    args.game_spec.write_text(json.dumps(spec, indent=4) + "\n", encoding="utf-8")
    print(f"Prepared Stella ARM library: sha256={digest}")


if __name__ == "__main__":
    main()
