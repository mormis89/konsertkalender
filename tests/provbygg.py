"""Bygg och validera en isolerad kalender utan nätanrop.

--roktestdata kopierar den provbyggda data.js till en disponibel CI-checkout.
Ingen publicering, inga ändringar i kalender.json eller ordinarie hämtning.
"""
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

ROT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROT / "verktyg"))
import bygg, validera_data  # noqa: E402


def main():
    with tempfile.TemporaryDirectory() as mapp:
        mapp = Path(mapp)
        kal = mapp / "kalender.json"
        data = mapp / "data.js"
        shutil.copyfile(ROT / "kalender.json", kal)
        fore = json.loads(kal.read_text(encoding="utf-8"))
        with patch.object(bygg, "KAL", str(kal)), patch.object(bygg, "DATAJS", str(data)), \
                patch.object(bygg, "geokoda_stader"), patch.object(bygg, "geokoda_arenor"), \
                patch.object(bygg, "rensa_bildfiler"), patch.object(bygg, "rensa_passerade"):
            bygg.cmd_bygg([])
        efter = json.loads(kal.read_text(encoding="utf-8"))
        fel = validera_data.validera(efter, fore)
        with patch.object(validera_data, "ROT", mapp):
            if not validera_data.kontrollera_sajt(efter):
                fel.append("data.js motsvarar inte provkalendern")
        if fel:
            raise SystemExit("\n".join(fel))
        if "--roktestdata" in sys.argv[1:]:
            shutil.copyfile(data, ROT / "data.js")
        print("Isolerat provbygge och publiceringsvalidering OK.")


if __name__ == "__main__":
    main()
