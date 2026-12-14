from pathlib import Path
import json
from regionalizacao.validacao import validar_e_exportar
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "municipios_grupo_sadreg.csv"

def main():
    result = validar_e_exportar(RAW / "SP_Municipios_2022.json", RAW / "regionalizacao_atual.json", RAW / "Municipios_SP.xlsx", OUT)
    report = ROOT / "outputs" / "validacao_atribuicao_sadreg.json"
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
