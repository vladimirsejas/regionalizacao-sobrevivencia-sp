from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BASE = "https://raw.githubusercontent.com/caiotavaresc/SAD_REG/main/data/State_SP"
FILES = {
    "Municipios_SP.xlsx": f"{BASE}/Municipios_SP.xlsx",
    "regionalizacao_atual.json": f"{BASE}/regionalizacao_atual.json",
    "SP_Municipios_2022.json": f"{BASE}/SP_Municipios_2022/SP_Municipios_2022.json",
    "SP_Municipios_2022.shp": f"{BASE}/SP_Municipios_2022/SP_Municipios_2022.shp",
    "SP_Municipios_2022.shx": f"{BASE}/SP_Municipios_2022/SP_Municipios_2022.shx",
    "SP_Municipios_2022.dbf": f"{BASE}/SP_Municipios_2022/SP_Municipios_2022.dbf",
    "SP_Municipios_2022.prj": f"{BASE}/SP_Municipios_2022/SP_Municipios_2022.prj",
    "SP_Municipios_2022.cpg": f"{BASE}/SP_Municipios_2022/SP_Municipios_2022.cpg",
}

def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for filename, url in FILES.items():
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        (RAW / filename).write_bytes(response.content)
        print(f"OK {filename}: {len(response.content):,} bytes")

if __name__ == "__main__":
    main()
