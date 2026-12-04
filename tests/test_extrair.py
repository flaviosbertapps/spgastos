import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from baixar_dados import extrair

class T(unittest.TestCase):
    def test_extrai_funcoes_e_colunas(self):
        items = [
            {"conta": "Saúde", "coluna": "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)", "valor": 10},
            {"conta": "SAUDE", "coluna": "DOTAÇÃO ATUALIZADA (a)", "valor": 12},
            {"conta": "Educação", "coluna": "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)", "valor": 5},
            {"conta": "Segurança Pública", "coluna": "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)", "valor": 3},
            {"conta": "Atenção Básica", "coluna": "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)", "valor": 99},
            {"conta": "Saúde", "coluna": "DESPESAS LIQUIDADAS NO BIMESTRE (c)", "valor": 1},
        ]
        r = extrair(items)
        self.assertEqual(r["saude"], {"liquidado": 10, "dotacao": 12})
        self.assertEqual(r["educacao"], {"empenhado": 5})
        self.assertEqual(r["seguranca"], {"liquidado": 3})

if __name__ == "__main__":
    unittest.main()
