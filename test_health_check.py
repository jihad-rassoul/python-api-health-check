import json
import os
import tempfile
import unittest

from health_check import (
    carregar_urls,
    relatorio_json,
    relatorio_markdown,
    verificar,
    verificar_todos,
)


def fetcher_ok(url, timeout):
    return 200


def fetcher_500(url, timeout):
    return 500


def fetcher_quebra(url, timeout):
    raise TimeoutError("demorou demais")


class TestVerificar(unittest.TestCase):
    def test_status_200_e_ok(self):
        r = verificar("https://exemplo.com", fetcher=fetcher_ok)
        self.assertTrue(r.ok)
        self.assertEqual(r.status, 200)
        self.assertIsNone(r.erro)
        self.assertGreaterEqual(r.latencia_ms, 0)

    def test_status_500_nao_e_ok(self):
        r = verificar("https://exemplo.com", fetcher=fetcher_500)
        self.assertFalse(r.ok)
        self.assertEqual(r.status, 500)

    def test_redirect_conta_como_ok(self):
        r = verificar("https://exemplo.com", fetcher=lambda u, t: 301)
        self.assertTrue(r.ok)

    def test_excecao_vira_falha_com_erro(self):
        r = verificar("https://exemplo.com", fetcher=fetcher_quebra)
        self.assertFalse(r.ok)
        self.assertIsNone(r.status)
        self.assertIn("TimeoutError", r.erro)

    def test_verificar_todos_mantem_a_ordem(self):
        respostas = {"https://a.com": 200, "https://b.com": 404}
        resultados = verificar_todos(
            list(respostas), fetcher=lambda u, t: respostas[u]
        )
        self.assertEqual([r.ok for r in resultados], [True, False])


class TestRelatorios(unittest.TestCase):
    def setUp(self):
        self.resultados = [
            verificar("https://a.com", fetcher=fetcher_ok),
            verificar("https://b.com", fetcher=fetcher_quebra),
        ]

    def test_markdown_tem_resumo_e_erro(self):
        md = relatorio_markdown(self.resultados)
        self.assertIn("https://a.com", md)
        self.assertIn("1 de 2 endpoints", md)
        self.assertIn("TimeoutError", md)

    def test_json_e_valido(self):
        dados = json.loads(relatorio_json(self.resultados))
        self.assertEqual(dados["total"], 2)
        self.assertEqual(dados["ok"], 1)
        self.assertEqual(dados["resultados"][0]["status"], 200)


class TestCarregarUrls(unittest.TestCase):
    def _arquivo_temp(self, conteudo):
        fd, caminho = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(conteudo)
        self.addCleanup(os.unlink, caminho)
        return caminho

    def test_formato_com_chave_urls(self):
        caminho = self._arquivo_temp('{"urls": ["https://a.com"]}')
        self.assertEqual(carregar_urls(caminho), ["https://a.com"])

    def test_lista_pura(self):
        caminho = self._arquivo_temp('["https://a.com", "https://b.com"]')
        self.assertEqual(len(carregar_urls(caminho)), 2)

    def test_formato_invalido(self):
        caminho = self._arquivo_temp('{"urls": [123]}')
        with self.assertRaises(ValueError):
            carregar_urls(caminho)


if __name__ == "__main__":
    unittest.main()
