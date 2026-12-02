# ============================================================
# 2) SCRAPING — transforma as páginas salvas em uma tabela
# ============================================================
# No AliExpress o HTML traz só uns 10 dos 60 produtos como elementos;
# os outros o JavaScript desenha a partir de um JSON que vem DENTRO da
# página, num <script>. Por isso:
#   1. o BeautifulSoup acha o <script> que tem os dados;
#   2. o módulo json lê a lista de produtos ("itemList").
# Saída: dados/produtos_brutos.csv (valores como TEXTO, do jeito do site).

import glob
import gzip
import json
import os

import pandas as pd
from bs4 import BeautifulSoup


def ler_lista_de_produtos(html):
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script"):
        texto = script.string or ""
        if '"itemList"' in texto:
            # o objeto JSON começa na primeira "{" depois de "itemList":
            inicio = texto.find("{", texto.find('"itemList":'))
            dados, _ = json.JSONDecoder().raw_decode(texto, inicio)
            return dados["content"]
    return []


produtos = []
for arquivo in sorted(glob.glob("dados/paginas/*.html.gz")):
    busca, pagina = os.path.basename(arquivo).replace(".html.gz", "").rsplit("_p", 1)
    with gzip.open(arquivo, "rt", encoding="utf-8") as f:
        html = f.read()

    for item in ler_lista_de_produtos(html):
        if "productId" not in item:          # ignora banners
            continue
        preco = (item.get("prices") or {}).get("salePrice") or {}
        selos = [s.get("source") or "" for s in item.get("sellingPoints") or []]
        produtos.append({
            "product_id": item["productId"],
            "titulo": (item.get("title") or {}).get("displayTitle"),
            "preco_texto": preco.get("formattedPrice"),          # ex.: "R$ 59,39"
            "desconto": preco.get("discount"),                   # % de desconto
            "nota": (item.get("evaluation") or {}).get("starRating"),
            "vendidos_texto": (item.get("trade") or {}).get("tradeDesc"),  # ex.: "3K+ vendido(s)"
            "selos": "|".join(selos),                            # frete grátis, Choice...
            "patrocinado": item.get("productType") != "natural",
            "busca": busca,
            "pagina": int(pagina),
        })

df = pd.DataFrame(produtos)
df.to_csv("dados/produtos_brutos.csv", index=False)
print(f"{len(df)} produtos extraídos de {df.groupby(['busca', 'pagina']).ngroups} páginas")
print(df.head())
