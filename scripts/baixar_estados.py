#!/usr/bin/env python3
"""Baixa a despesa liquidada por função (Saúde, Educação, Segurança) de todos os
estados + DF (RREO Anexo 02, 6º bimestre, SICONFI) e a malha de UFs do IBGE.
Grava data/estados.json e data/br-uf.json.

Uso: python3 scripts/baixar_estados.py [--inicio 2015] [--fim 2025]
"""
import argparse, datetime, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from baixar_dados import FUNCOES, baixar_itens, extrair, get_json

UFS = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO",
       21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL",
       28: "SE", 29: "BA", 31: "MG", 32: "ES", 33: "RJ", 35: "SP", 41: "PR",
       42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}
MALHA = ("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
         "?formato=application/vnd.geo%2Bjson&qualidade=minima&intrarregiao=UF")
DATA = Path(__file__).resolve().parent.parent / "data"


def um(ano, cod):
    try:
        items = baixar_itens(ano, cod)
    except Exception as e:
        return ano, cod, None, f"erro {e}"
    d = extrair(items)
    pops = [it.get("populacao") for it in items if it.get("populacao")]
    if len(d) < len(FUNCOES) or not pops:
        return ano, cod, None, f"incompleto {sorted(d)} pop={bool(pops)}"
    r = {"pop": int(pops[0])}
    for f, v in d.items():
        r[f] = v.get("liquidado")
    return ano, cod, r, "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inicio", type=int, default=2015)
    ap.add_argument("--fim", type=int, default=datetime.date.today().year - 1)
    a = ap.parse_args()

    jobs = [(ano, cod) for ano in range(a.inicio, a.fim + 1) for cod in UFS]
    anos = {}
    with ThreadPoolExecutor(6) as ex:
        for ano, cod, r, msg in ex.map(lambda j: um(*j), jobs):
            if r:
                anos.setdefault(str(ano), {})[UFS[cod]] = r
            else:
                print(f"{ano} {UFS[cod]}: {msg}", file=sys.stderr)
    anos = {k: anos[k] for k in sorted(anos) if len(anos[k]) >= 20}  # ano com cobertura mínima
    if not anos:
        sys.exit("nada baixado; arquivos não alterados")
    for k, v in anos.items():
        print(f"{k}: {len(v)}/27 UFs", file=sys.stderr)

    DATA.mkdir(exist_ok=True)
    (DATA / "estados.json").write_text(json.dumps({
        "fonte": "SICONFI/Tesouro Nacional — RREO Anexo 02, 6º bimestre (despesa liquidada); população informada no RREO",
        "atualizado_em": datetime.date.today().isoformat(),
        "funcoes": FUNCOES, "anos": anos}, ensure_ascii=False, separators=(",", ":")))

    if not (DATA / "br-uf.json").exists():
        geo = get_json(MALHA)
        for ft in geo["features"]:  # reduz precisão: 3 casas decimais (~100 m)
            g = ft["geometry"]
            rnd = lambda c: [round(c[0], 3), round(c[1], 3)]
            if g["type"] == "Polygon":
                g["coordinates"] = [[rnd(c) for c in ring] for ring in g["coordinates"]]
            else:
                g["coordinates"] = [[[rnd(c) for c in ring] for ring in poly] for poly in g["coordinates"]]
            cod = int(ft["properties"].get("codarea"))
            ft["properties"] = {"uf": UFS.get(cod, str(cod))}
        (DATA / "br-uf.json").write_text(json.dumps(geo, separators=(",", ":")))
        print("malha IBGE gravada", file=sys.stderr)


if __name__ == "__main__":
    main()
