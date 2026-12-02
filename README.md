# Quanto vale um fone sem fio no AliExpress?

## OBS!!!
## As 80 páginas HTML coletadas (10 MB) não foram incluídas por tamanho; estão no
## repositório do GitHub: https://github.com/matheusufurlan-hash/ProjetoWebCrawler"


**Trabalho final — Ciência de Dados (Coleta de Dados na Web)**
Grupo: Matheus Ubinha Furlan,  Joao Davi de Oliveira Cunha

## Problema

Quais características de um anúncio fazem um fone de ouvido sem fio custar mais (ou menos)
no AliExpress Brasil? E dá para prever o preço só com o que aparece no anúncio?

## Fonte e cuidados

* Páginas públicas de busca: `https://pt.aliexpress.com/w/wholesale-<busca>.html`
  (60 produtos por página). Coleta em 01/12/2026.
* O `robots.txt` permite essas páginas, e o crawler o consulta antes de cada uma.
* Sem login, sem dados pessoais e com pausa de 8 a 15 s entre páginas.
* Se o site mostrar o captcha anti-robô, o crawler para (não tentamos burlar).
* Uso acadêmico. Não usamos API oficial porque a do AliExpress é para afiliados e exige
  cadastro.

## Como executar

```bash
pip install -r requirements.txt
python 1_crawler.py       # percorre as páginas (as já salvas em dados/paginas não são baixadas de novo)
python 2_scraping.py      # páginas -> dados/produtos_brutos.csv
python 3_preparacao.py    # limpeza com Pandas -> dados/produtos_tratados.csv
python 4_regressao.py     # regressão, métricas e gráficos -> resultados/
```

## O que cada script faz

**1_crawler.py — Crawler.** Igual ao da aula: uma **fila** de páginas, um conjunto de
**visitadas** e um **limite** (80 páginas). Começa com 5 buscas (`fone bluetooth`,
`fone de ouvido sem fio`, `headphone bluetooth`, `fone tws`, `fone conducao ossea`). Em cada
página ele:
- agenda a próxima página da mesma busca (até a 6ª);
- descobre **novas buscas** pelos links de "buscas relacionadas" (`soup.select` +
  `urljoin`), até 14 buscas no total.

Cada página é salva compactada em `dados/paginas/`.

**2_scraping.py — Scraping.** No AliExpress o HTML traz só 6 a 14 dos 60 produtos como
elementos. Os outros o JavaScript desenha a partir de um JSON que vem dentro da página, num
`<script>`, e as classes CSS têm nomes aleatórios. Por isso:
- o BeautifulSoup acha o `<script>` com os dados;
- o `json` lê a lista de produtos.

Para cada produto o scraper pega título, preço, desconto, nota, vendidos e selos (Choice,
frete grátis...).

**3_preparacao.py — Pandas.**
1. Inspeção inicial (`shape`, `info`, `isna`).
2. Texto → número (`"R$ 1.234,56"` → 1234.56; `"3K+ vendido(s)"` → 3000).
3. Valores ausentes (nota vazia → mediana; desconto vazio → 0).
4. Duplicados (o mesmo produto aparece em várias buscas).
5. Mantém só fones sem fio: tira acessórios e fones com fio.
6. Remove outliers pela regra do IQR no log do preço.
7. Cria as variáveis 0/1 a partir do título e dos selos.

**4_regressao.py — Algoritmo.** **Regressão Linear** sobre `log(preço)`:
- O log é usado porque o preço é muito desigual (gráfico 1) e porque assim cada coeficiente
  vira um efeito em %: `(e^coef − 1) × 100`.
- Treino 80% / teste 20%, mais validação cruzada em 5 partes.
- Comparação com um "chute" que prevê sempre a média.

## Resultados

**Dados:** 80 páginas de 14 buscas → 4.755 produtos raspados → 2.845 duplicados removidos →
456 fora do tema removidos → 1 outlier removido (um sistema de guia de áudio de
R$ 6.250) → **1.453 fones**. Preço mediano: **R$ 71,59**.

**Métricas no teste** (`resultados/metricas.csv`):

| Modelo | R² | Erro médio | Erro mediano |
|---|---|---|---|
| Chute pela média | 0,00 | R$ 105,17 | R$ 50,70 |
| **Regressão Linear** | **0,57** | **R$ 83,37** | **R$ 29,49** |

Na validação cruzada o R² foi 0,59 ± 0,01. O modelo explica cerca de 57–59% da variação do
preço só com o que aparece no anúncio.

**Efeito de cada variável no preço, mantendo o resto igual** (`resultados/efeitos_no_preco.csv`):

| Aumenta o preço | | Diminui o preço | |
|---|---|---|---|
| Dongle 2.4G / multimodo (headset gamer) | +150% | Selo Choice | −61% |
| Natação / MP3 interno | +105% | Envio nacional | −37% |
| Marca conhecida (Lenovo, QCY, JBL...) | +69% | Título repete "TWS" | −30% |
| Hi-Res / LDAC / aptX | +48% | Oferta para novo usuário | −26% |
| Nota (+1 estrela) | +23% | Cita iPhone/Samsung/Xiaomi | −21% |
| Frete grátis | +18% | Desconto (+10 pontos %) | −11% |
| ANC | +18% | 10× mais vendidos | −14% |
| Headphone (vs. TWS) | +9% | | |

**Outros achados:**
- 896 dos 1.453 fones (62%) são **Choice**, com preço mediano de R$ 49,82 contra
  R$ 164,31 dos demais.
- Os mais baratos vendem mais: a correlação entre log(preço) e log(vendidos) é −0,27
  (gráfico 5).

**Gráficos** (`resultados/`):
1. distribuição do preço;
2. preço por tipo de fone;
3. real × previsto;
4. efeito de cada variável;
5. vendidos × preço.

## Conclusões

* Só com o que aparece no anúncio dá para explicar cerca de **57–59% da variação do preço**
  e prever o preço com erro mediano de R$ 29 (o chute pela média erra R$ 51).
* O que mais pesa é **como o produto é vendido**: o selo Choice (−61%) e o envio nacional
  (−37%) marcam o enorme mercado de fones genéricos baratos do AliExpress.
* Os recursos que realmente encarecem são o headset com dongle 2.4G (+150%), o fone de
  natação com MP3 (+105%), os codecs Hi-Res/LDAC (+48%) e a marca conhecida (+69%).
* Palavras típicas de anúncio genérico ("TWS", "para iPhone/Samsung") indicam fones mais
  baratos.
* Para melhorar o trabalho:
  - coletar em outros dias, fora de promoção;
  - visitar a página de cada produto para ter especificações (bateria, codec etc.);
  - comparar com outros algoritmos.

## Perguntas da apresentação

**1. O que os dados permitem descobrir?**
- Quanto cada característica anunciada vale no preço: dongle 2.4G +150%, marca conhecida
  +69%, selo Choice −61%.
- Que o mercado é dominado por fones genéricos baratos (Choice, títulos com "TWS" e "para
  iPhone/Samsung").
- Que dá para prever o preço com erro mediano de R$ 29, contra R$ 51 do chute.

**2. Por que o algoritmo é adequado?**
- O preço é um número contínuo, então o problema é de regressão.
- A Regressão Linear sobre o log do preço dá um efeito em % para cada característica,
  respondendo direto à pergunta do trabalho.
- É simples de interpretar.
- Foi validada com teste separado e validação cruzada, e bate com folga o chute pela média.

**3. Quais são as limitações?**
- O preço mostrado é o da opção mais barata do anúncio (às vezes "1 fone só" ou "só o
  estojo").
- A coleta foi num único dia, de evento de ofertas e sem login, então inclui promoções
  temporárias e desconto de primeira compra.
- As variáveis vêm do título, que é propaganda: o vendedor pode escrever "ANC" sem o fone
  ter, e "JBL" no título não garante produto original.
- A amostra é o que a busca mostrou (6 primeiras páginas de 14 buscas), não o catálogo
  inteiro.
- É associação, não causa: por exemplo, o frete grátis pode existir porque o produto é mais
  caro, e não o contrário.
- Faltam informações como qualidade real, bateria e reputação da loja, o que explica parte
  dos ~40% que o modelo não acerta.


