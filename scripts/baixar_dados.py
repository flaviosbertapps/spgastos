#!/usr/bin/env python3
"""Baixa a despesa por função do Estado de São Paulo (RREO, Anexo 02, 6º bimestre)
na API pública do SICONFI/Tesouro Nacional e grava data/gastos.json.

Uso: python3 scripts/baixar_dados.py [--inicio 2015] [--fim 2025]
Somente biblioteca padrão.
"""
import argparse, datetime, json, sys, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

SICONFI = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo"
IPCA_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json"
ID_ENTE_SP = 35
FUNCOES = {"saude": "Saúde", "educacao": "Educação", "seguranca": "Segurança Pública"}
COLUNAS = {  # trecho normalizado do nome da coluna -> chave
    "dotacao atualizada": "dotacao",
    "despesas empenhadas ate o bimestre": "empenhado",
    "despesas liquidadas ate o bimestre": "liquidado",
}
SAIDA = Path(__file__).resolve().parent.parent / "data" / "gastos.json"


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return " ".join(s.lower().replace("-", " ").split())


def get_json(url, tentativas=4):
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # rede instável: tenta de novo
            if i == tentativas - 1:
                raise
            time.sleep(2 ** i)


def extrair(items):
    """De itens do RREO Anexo 02, retorna {funcao: {dotacao, empenhado, liquidado}}."""
    alvo = {norm(v): k for k, v in FUNCOES.items()}
    out = {}
    for it in items:
        f = alvo.get(norm(it.get("conta")))
        if not f:
            continue
        col = norm(it.get("coluna"))
        for trecho, chave in COLUNAS.items():
            if trecho in col and it.get("valor") is not None:
                # alguns anos repetem a linha (ex.: intra-orçamentária); fica o maior valor
                atual = out.setdefault(f, {}).get(chave)
                out[f][chave] = max(atual or 0, float(it["valor"]))
    return out


def baixar_itens(ano, ente=ID_ENTE_SP):
    q = urllib.parse.urlencode({
        "an_exercicio": ano, "nr_periodo": 6, "co_tipo_demonstrativo": "RREO",
        "no_anexo": "RREO-Anexo 02", "co_esfera": "E", "id_ente": ente,
    })
    return get_json(f"{SICONFI}?{q}").get("items", [])


def baixar_ano(ano, ente=ID_ENTE_SP):
    return extrair(baixar_itens(ano, ente))


def ipca_anual():
    """Índice IPCA acumulado por ano (dez/dez), base = último ano disponível."""
    try:
        serie = get_json(IPCA_SGS)
    except Exception as e:
        print(f"aviso: IPCA indisponível ({e}); só valores nominais", file=sys.stderr)
        return None
    indice, fator = {}, 1.0
    for p in serie:
        d, m, a = p["data"].split("/")
        fator *= 1 + float(p["valor"]) / 100
        if m == "12":
            indice[int(a)] = fator
    return indice


def main():
    ap = argparse.ArgumentParser()
    hoje = datetime.date.today()
    ap.add_argument("--inicio", type=int, default=2015)
    ap.add_argument("--fim", type=int, default=hoje.year - 1)
    a = ap.parse_args()

    anos = {}
    for ano in range(a.inicio, a.fim + 1):
        try:
            dados = baixar_ano(ano)
        except Exception as e:
            print(f"{ano}: erro ({e})", file=sys.stderr)
            continue
        if len(dados) < len(FUNCOES):
            print(f"{ano}: incompleto ({sorted(dados)}), ignorado", file=sys.stderr)
            continue
        anos[ano] = dados
        print(f"{ano}: ok", file=sys.stderr)

    if not anos:
        sys.exit("nenhum ano baixado; arquivo não alterado")

    ipca = ipca_anual()
    if ipca:
        base = max(k for k in ipca if k <= max(anos)) if any(k <= max(anos) for k in ipca) else None
        for ano, d in anos.items():
            if base and ano in ipca:
                f = ipca[base] / ipca[ano]
                for v in d.values():
                    v["liquidado_real"] = round(v["liquidado"] * f, 2) if "liquidado" in v else None
    else:
        base = None

    SAIDA.parent.mkdir(exist_ok=True)
    SAIDA.write_text(json.dumps({
        "fonte": "SICONFI/Tesouro Nacional — RREO Anexo 02, 6º bimestre, Estado de SP",
        "atualizado_em": hoje.isoformat(),
        "ipca_base": base,
        "funcoes": FUNCOES,
        "anos": {str(k): anos[k] for k in sorted(anos)},
    }, ensure_ascii=False, indent=1))
    print(f"gravado {SAIDA} ({len(anos)} anos)", file=sys.stderr)


if __name__ == "__main__":
    main()
