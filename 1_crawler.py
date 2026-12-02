# ============================================================
# 1) CRAWLER — percorre as páginas de busca do AliExpress
# ============================================================
# Ideia (igual à aula): uma FILA de páginas para visitar e um conjunto
# de páginas já VISITADAS. Em cada página:
#   a) agenda a próxima página da mesma busca (paginação);
#   b) descobre novas buscas pelos links de "buscas relacionadas".
# Cada página baixada é salva em dados/paginas/ para o scraping.

import gzip
import os
import random
import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup

SITE = "https://pt.aliexpress.com"
BUSCAS_INICIAIS = ["fone-bluetooth", "fone-de-ouvido-sem-fio", "headphone-bluetooth",
                   "fone-tws", "fone-conducao-ossea"]
PAGINAS_POR_BUSCA = 6      # 60 produtos por página
MAX_BUSCAS = 14            # buscas iniciais + buscas descobertas
MAX_PAGINAS = 80           # limite para não navegar sem fim
PASTA = "dados/paginas"
CABECALHO = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0",
             "Accept-Language": "pt-BR"}

os.makedirs(PASTA, exist_ok=True)


def endereco(busca, pagina):
    url = f"{SITE}/w/wholesale-{busca}.html"
    return url if pagina == 1 else f"{url}?page={pagina}"


# Consulta o robots.txt antes de começar (cuidado pedido na aula)
robots = RobotFileParser()
robots.parse(requests.get(SITE + "/robots.txt", headers=CABECALHO, timeout=15).text.splitlines())
buscas = list(BUSCAS_INICIAIS)
fila = [(busca, 1) for busca in buscas]   # (busca, número da página)
visitadas = set()
registro = []                             # vira dados/log_crawler.csv

while fila and len(visitadas) < MAX_PAGINAS:
    busca, pagina = fila.pop(0)
    url = endereco(busca, pagina)
    if url in visitadas:
        continue
    visitadas.add(url)
    if not robots.can_fetch("*", url):
        print("robots.txt não permite:", url)
        continue

    arquivo = f"{PASTA}/{busca}_p{pagina}.html.gz"
    if os.path.exists(arquivo):                       # já baixada antes: não baixa de novo
        with gzip.open(arquivo, "rt", encoding="utf-8") as f:
            html = f.read()
        origem = "já estava salva"
    else:
        time.sleep(random.uniform(8, 15))             # pausa: poucas requisições por minuto
        try:
            resposta = requests.get(url, headers=CABECALHO, timeout=30)
            resposta.raise_for_status()               # erro HTTP (404, 500...) vira exceção
        except requests.RequestException as erro:     # erro HTTP, timeout, sem internet...
            print(f"Erro ao baixar {url}: {erro}. Pulando esta página.")
            continue
        html = resposta.text
        if '"itemList"' not in html:                  # página de captcha anti-robô
            print("O site pediu captcha. Parando a coleta (não tentamos burlar).")
            break
        with gzip.open(arquivo, "wt", encoding="utf-8") as f:   # salva compactado
            f.write(html)
        origem = "baixada agora"

    print(f"[{len(visitadas):2d}] {busca} p{pagina} ({origem})")
    registro.append({"busca": busca, "pagina": pagina, "url": url, "arquivo": arquivo})

    # a) próxima página da mesma busca
    if pagina < PAGINAS_POR_BUSCA:
        fila.append((busca, pagina + 1))

    # b) novas buscas pelos links de "buscas relacionadas"
    if pagina == 1:
        soup = BeautifulSoup(html, "html.parser")
        links = sorted({urljoin(url, a["href"]).split("?")[0]
                        for a in soup.select('a[href*="/w/wholesale-"]')})
        for link in links:
            nova = link.split("/w/wholesale-")[1].replace(".html", "")
            eh_fone = "fone" in nova or "headphone" in nova
            if eh_fone and nova not in buscas and len(buscas) < MAX_BUSCAS:
                buscas.append(nova)
                fila.append((nova, 1))

pd.DataFrame(registro).to_csv("dados/log_crawler.csv", index=False)
print(f"\n{len(registro)} páginas de {len(buscas)} buscas diferentes.")
