# ============================================================
# 4) ALGORITMO — Regressão Linear para explicar o PREÇO dos fones
# ============================================================
# Alvo: log(preço). Usamos o log porque o preço é muito desigual (muitos
# fones baratos e poucos caros) e porque assim cada coeficiente vira um
# efeito em %:   efeito = (e^coeficiente - 1) * 100
#   ex.: coeficiente 0,30 -> "+35% no preço, mantendo o resto igual".

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split

os.makedirs("resultados", exist_ok=True)
df = pd.read_csv("dados/produtos_tratados.csv")

VARIAVEIS = [
    "tipo_headphone", "tipo_conducao_ossea", "tipo_ouvido_aberto",          # tipo (ref.: TWS)
    "anc", "hires_ldac", "dongle_2_4g", "natacao_mp3",                       # recursos
    "cita_tws", "cita_celular", "marca_conhecida",                           # jeito de anunciar
    "choice", "frete_gratis", "envio_nacional", "oferta_novo_usuario",       # selos do anúncio
    "desconto", "nota", "log_vendidos",                                      # números
]
X = df[VARIAVEIS]
y = np.log(df["preco"])

# ---- treino (80%) e teste (20%): o teste só é usado no final, para medir o erro
X_treino, X_teste, y_treino, y_teste = train_test_split(X, y, test_size=0.2, random_state=42)

modelo = LinearRegression()
modelo.fit(X_treino, y_treino)
previsto = modelo.predict(X_teste)

# ---- métricas (no log para o R², em reais para os erros)
real_reais, prev_reais = np.exp(y_teste), np.exp(previsto)
chute = np.full(len(y_teste), y_treino.mean())          # "modelo" que chuta sempre a média
partes = KFold(n_splits=5, shuffle=True, random_state=42)   # 5 partes embaralhadas
validacao = cross_val_score(LinearRegression(), X, y, cv=partes, scoring="r2")

metricas = pd.DataFrame({
    "modelo": ["Chute pela média", "Regressão Linear"],
    "R2": [r2_score(y_teste, chute), r2_score(y_teste, previsto)],
    "erro_medio_R$": [mean_absolute_error(real_reais, np.exp(chute)),
                      mean_absolute_error(real_reais, prev_reais)],
    "erro_mediano_R$": [median_absolute_error(real_reais, np.exp(chute)),
                        median_absolute_error(real_reais, prev_reais)],
}).round(3)
metricas.to_csv("resultados/metricas.csv", index=False)
print(metricas.to_string(index=False))
print(f"R² na validação cruzada (5 partes): {validacao.mean():.3f} ± {validacao.std():.3f}")

# ---- efeito de cada variável no preço
efeitos = pd.DataFrame({"variavel": VARIAVEIS, "coeficiente": modelo.coef_})
efeitos["efeito_%"] = (np.exp(efeitos["coeficiente"]) - 1) * 100
efeitos = efeitos.sort_values("efeito_%").round(3)
efeitos.to_csv("resultados/efeitos_no_preco.csv", index=False)
print(efeitos.to_string(index=False))

# ---- gráficos
AZUL, VERMELHO = "#257de0", "#ec4647"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.3})

# 1. distribuição do preço
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].hist(df["preco"], bins=50, color=AZUL)
ax[0].set(title="Preço (R$): muitos baratos, poucos caros", xlabel="preço (R$)", ylabel="nº de fones")
ax[1].hist(np.log(df["preco"]), bins=50, color=AZUL)
ax[1].set(title="log(preço): escala usada no modelo", xlabel="log(preço)", ylabel="nº de fones")
fig.tight_layout()
fig.savefig("resultados/1_distribuicao_preco.png", dpi=150)

# 2. preço mediano por tipo de fone
mediana = df.groupby("tipo")["preco"].median().sort_values()
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(mediana.index, mediana.values, color=AZUL)
ax.set(title="Preço mediano por tipo de fone", xlabel="preço mediano (R$)")
fig.tight_layout()
fig.savefig("resultados/2_preco_por_tipo.png", dpi=150)

# 3. preço real x previsto (conjunto de teste)
fig, ax = plt.subplots(figsize=(6, 6))
ax.scatter(real_reais, prev_reais, s=12, alpha=0.5, color=AZUL)
limites = [real_reais.min(), real_reais.max()]
ax.plot(limites, limites, color="gray")                 # linha da previsão perfeita
ax.set(xscale="log", yscale="log", xlabel="preço real (R$)", ylabel="preço previsto (R$)",
       title=f"Real x previsto no teste (R² = {r2_score(y_teste, previsto):.2f})")
fig.tight_layout()
fig.savefig("resultados/3_real_vs_previsto.png", dpi=150)

# 4. efeito de cada variável (sem as numéricas, que têm outra escala)
binarias = efeitos[~efeitos["variavel"].isin(["desconto", "nota", "log_vendidos"])]
fig, ax = plt.subplots(figsize=(8, 6))
cores = [AZUL if e > 0 else VERMELHO for e in binarias["efeito_%"]]
ax.barh(binarias["variavel"], binarias["efeito_%"], color=cores)
ax.axvline(0, color="gray")
ax.set(title="Efeito no preço, mantendo o resto igual", xlabel="efeito (%)")
fig.tight_layout()
fig.savefig("resultados/4_efeitos_no_preco.png", dpi=150)

# 5. vendidos x preço
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(df["preco"], df["vendidos"] + 1, s=8, alpha=0.3, color=AZUL)
ax.set(xscale="log", yscale="log", xlabel="preço (R$)", ylabel="vendidos + 1",
       title="Vendidos x preço (os mais baratos tendem a vender mais)")
fig.tight_layout()
fig.savefig("resultados/5_vendidos_vs_preco.png", dpi=150)
print("\ngráficos salvos em resultados/")
print("\ngráficos salvos em resultados/")
plt.show()
