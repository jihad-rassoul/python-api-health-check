# python-api-health-check

Script que bate numa lista de URLs e diz quais responderam, com qual status e em quanto tempo. Fiz como projeto de estudo/portfólio, pensando no tipo de checagem rápida que a gente faz quando uma integração para de responder e precisa saber se o problema é do outro lado ou da rede.

Não é ferramenta de monitoramento de verdade (não tem alerta, histórico nem dashboard). É uma checagem pontual, feita pra rodar na mão ou num cron simples.

## Como rodar

Precisa só de Python 3.10+. Sem dependências externas.

```bash
python3 health_check.py https://example.com https://example.org
python3 health_check.py --arquivo exemplos/endpoints.json --formato json
python3 health_check.py --arquivo exemplos/endpoints.json --saida relatorio.md
```

O relatório sai em Markdown (padrão) ou JSON. Se algum endpoint falhar, o processo termina com código de saída 1, então dá pra usar em script:

```bash
python3 health_check.py https://example.com || echo "algo caiu"
```

O arquivo de URLs é um JSON simples: `{"urls": [...]}` ou uma lista pura de strings. Tem um exemplo em `exemplos/endpoints.json` (URLs fictícias/de exemplo, troque pelas suas).

## Decisões que tomei

- Status entre 200 e 399 conta como OK. Redirect (301/302) significa que o servidor está vivo, que é o que essa checagem quer saber.
- Erro HTTP (404, 500) não é tratado como exceção: o código volta no relatório. Exceção mesmo só quando a requisição não completa (timeout, DNS, conexão recusada), e aí o relatório mostra o tipo do erro.
- As verificações rodam em sequência, não em paralelo. Pra lista curta não faz diferença e o código fica mais fácil de ler. Se a lista crescer, o próximo passo seria usar threads.

## Testes

```bash
python3 -m unittest -v
```

Os testes não acessam a internet: a função que faz a requisição é injetável (`fetcher`), então nos testes passo uma função falsa que devolve o status que eu quero ou levanta exceção. Isso também deixou a lógica de relatório fácil de testar isolada.

## Limitações conhecidas

- Só faz GET, sem header de autenticação. API que exige token vai responder 401 e aparecer como falha mesmo estando no ar.
- Latência é medida uma vez só, sem média. Um pico de rede pode fazer um endpoint saudável parecer lento.

TODO que eu faria numa próxima versão: aceitar header opcional por endpoint no JSON e repetir a checagem 2-3 vezes antes de marcar como falha.
