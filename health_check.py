"""Monitor simples de saúde de APIs.

Projeto de demonstração: verifica uma lista de URLs, mede a latência
de cada chamada e gera um relatório em Markdown ou JSON.
Só usa a biblioteca padrão do Python.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime


@dataclass
class Resultado:
    url: str
    status: int | None      # None quando a requisição nem completou
    latencia_ms: float
    ok: bool
    erro: str | None = None


def _requisicao_real(url, timeout):
    """Faz um GET e devolve só o código HTTP.

    Erro HTTP (404, 500...) não é exceção aqui: o servidor respondeu,
    então o código volta normalmente e quem decide se está ok é
    a função verificar().
    """
    req = urllib.request.Request(url, headers={"User-Agent": "health-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code


def verificar(url, timeout=5.0, fetcher=None):
    """Verifica uma URL. O fetcher é injetável para os testes
    não precisarem de internet."""
    if fetcher is None:
        fetcher = _requisicao_real

    inicio = time.perf_counter()
    try:
        status = fetcher(url, timeout)
        erro = None
    except Exception as e:  # timeout, DNS, conexão recusada...
        status = None
        erro = f"{type(e).__name__}: {e}"
    latencia = round((time.perf_counter() - inicio) * 1000, 1)

    ok = status is not None and 200 <= status < 400
    return Resultado(url=url, status=status, latencia_ms=latencia, ok=ok, erro=erro)


def verificar_todos(urls, timeout=5.0, fetcher=None):
    return [verificar(u, timeout=timeout, fetcher=fetcher) for u in urls]


def relatorio_markdown(resultados):
    linhas = [
        "# Health check",
        "",
        f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
        "",
        "| URL | Status | Latência (ms) | Resultado |",
        "| --- | --- | --- | --- |",
    ]
    for r in resultados:
        status = r.status if r.status is not None else "-"
        linhas.append(
            f"| {r.url} | {status} | {r.latencia_ms} | {'OK' if r.ok else 'FALHA'} |"
        )
        if r.erro:
            linhas.append(f"| | erro: {r.erro} | | |")

    total = len(resultados)
    oks = sum(1 for r in resultados if r.ok)
    linhas += ["", f"{oks} de {total} endpoints responderam OK."]
    return "\n".join(linhas) + "\n"


def relatorio_json(resultados):
    dados = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "total": len(resultados),
        "ok": sum(1 for r in resultados if r.ok),
        "resultados": [asdict(r) for r in resultados],
    }
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


def carregar_urls(caminho):
    """Lê um JSON no formato {"urls": [...]} ou uma lista pura."""
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    urls = dados["urls"] if isinstance(dados, dict) else dados
    if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
        raise ValueError("arquivo deve conter uma lista de URLs (strings)")
    return urls


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verifica se APIs estão respondendo.")
    parser.add_argument("urls", nargs="*", help="URLs para verificar")
    parser.add_argument("--arquivo", help="JSON com a lista de URLs")
    parser.add_argument("--timeout", type=float, default=5.0, help="timeout em segundos (padrão: 5)")
    parser.add_argument("--formato", choices=["md", "json"], default="md")
    parser.add_argument("--saida", help="arquivo de saída (padrão: imprime no terminal)")
    args = parser.parse_args(argv)

    urls = list(args.urls)
    if args.arquivo:
        urls += carregar_urls(args.arquivo)
    if not urls:
        parser.error("informe pelo menos uma URL ou use --arquivo")

    resultados = verificar_todos(urls, timeout=args.timeout)
    texto = relatorio_json(resultados) if args.formato == "json" else relatorio_markdown(resultados)

    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as f:
            f.write(texto)
        print(f"Relatório salvo em {args.saida}")
    else:
        print(texto, end="")

    # código de saída != 0 se algo falhou, para dar pra usar em script/cron
    return 0 if all(r.ok for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
