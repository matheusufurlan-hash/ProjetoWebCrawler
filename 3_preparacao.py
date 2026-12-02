# ============================================================
# 3) PREPARAÇÃO DOS DADOS com Pandas
# ============================================================
# produtos_brutos.csv  ->  produtos_tratados.csv
#   1. inspeção inicial
#   2. texto -> número  ("R$ 1.234,56" -> 1234.56 ; "3K+ vendido(s)" -> 3000)
#   3. valores ausentes
#   4. remover duplicados (o mesmo produto aparece em várias buscas)
#   5. manter só fones sem fio (tirar acessórios e fones com fio)
#   6. remover preços muito fora do padrão (outliers)
#   7. criar as variáveis que o modelo vai usar

import re
import unicodedata

import numpy as np
import pandas as pd

df = pd.read_csv("dados/produtos_brutos.csv", dtype={"product_id": str})

# ---- 1. inspeção inicial
print(df.shape)
df.info()
print(df.isna().sum())


# ---- 2. texto -> número
def preco_para_numero(texto):
    # "R$ 1.234,56" -> "1234.56" -> 1234.56
    numero = re.sub(r"[^\d,]", "", str(texto)).replace(",", ".")
    return float(numero) if numero else np.nan


def vendidos_para_numero(texto):
    # "10.000+ vendido(s)" -> 10000 ; "3K+ vendido(s)" -> 3000 ; vazio -> 0
    if pd.isna(texto):
        return 0
    texto = str(texto).lower().replace(".", "")
    numero = float(re.search(r"\d+", texto).group())
    return numero * 1000 if "k" in texto else numero


df["preco"] = df["preco_texto"].apply(preco_para_numero)
df["vendidos"] = df["vendidos_texto"].apply(vendidos_para_numero)

# ---- 3. valores ausentes
df = df.dropna(subset=["titulo", "preco"])
df["desconto"] = df["desconto"].fillna(0)
df["nota"] = df["nota"].fillna(df["nota"].median())   # sem avaliação -> nota mediana

# ---- 4. duplicados
antes = len(df)
df = df.drop_duplicates(subset="product_id")
print(f"duplicados removidos: {antes - len(df)}")


# ---- 5. só fones sem fio
def normalizar(texto):
    # minúsculas e sem acento: "Condução Óssea" -> "conducao ossea"
    texto = unicodedata.normalize("NFKD", str(texto).lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


df["titulo_norm"] = df["titulo"].apply(normalizar)
SEM_FIO = r"bluetooth|sem fio|wireless|\btws\b|2[.,]4 ?g"
ACESSORIO = (r"^(?:capa|case|estojo|almofada|espuma|ponteira|cabo|adaptador|suporte|carregador)\b"
             r"|(?:capa|case|almofadas?|ponteiras?) para|caixa de som|alto.?falante|smartwatch"
             r"|relogio|protetor(?:es)? auricular|modulo bluetooth|cabo de atualizacao")
antes = len(df)
df = df[df["titulo_norm"].str.contains(SEM_FIO) & ~df["titulo_norm"].str.contains(ACESSORIO)]
print(f"fora do tema removidos (fones com fio, acessórios): {antes - len(df)}")

# ---- 6. outliers: regra do IQR aplicada ao log do preço
log_preco = np.log(df["preco"])
q1, q3 = log_preco.quantile([0.25, 0.75])
dentro = log_preco.between(q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1))
print(f"preços fora do padrão removidos: {(~dentro).sum()} -> {df.loc[~dentro, 'preco'].tolist()}")
df = df[dentro]


# ---- 7. variáveis para o modelo (1 = sim, 0 = não)
def tipo_do_fone(titulo):
    if re.search(r"conducao ossea|osseo", titulo):
        return "conducao_ossea"
    if re.search(r"open ?ear|ouvido aberto|design aberto|\bclip", titulo):
        return "ouvido_aberto"
    if re.search(r"headphone|headset|over.?ear|fone de cabeca|dobravel|\barco\b", titulo):
        return "headphone"
    return "tws"          # fone intra-auricular comum (referência)


df["tipo"] = df["titulo_norm"].apply(tipo_do_fone)
for tipo in ["headphone", "conducao_ossea", "ouvido_aberto"]:
    df[f"tipo_{tipo}"] = (df["tipo"] == tipo).astype(int)

PALAVRAS_DO_TITULO = {
    "anc": r"\banc\b|cancelamento ativo|active noise|cancelamento de ruido ativo",
    "hires_ldac": r"hi-?res|\bldac\b|aptx|lossless",            # codecs de alta qualidade
    "dongle_2_4g": r"2[.,]4 ?g|dongle|(?:tres|3|quatro|4) modos",  # headset gamer com receptor
    "natacao_mp3": r"natacao|nadar|\bmp3\b|\d+ ?gb\b",          # toca música sem celular
    "cita_tws": r"\btws\b",
    "cita_celular": r"iphone|samsung|android|xiaomi|huawei|celular|smartphone",
    "marca_conhecida": (r"\b(?:lenovo|thinkplus|qcy|baseus|edifier|jbl|sony|shokz|mchose|acer"
                        r"|ugreen|soundpeats|haylou|anker|soundcore|tozo|onikuma|nubwo|1more)\b"),
}
for nome, padrao in PALAVRAS_DO_TITULO.items():
    df[nome] = df["titulo_norm"].str.contains(padrao).astype(int)

SELOS = {
    "choice": r"choice",                          # programa Choice do AliExpress
    "frete_gratis": r"free_?shipping",
    "envio_nacional": r"local_flag",              # sai de armazém no Brasil
    "oferta_novo_usuario": r"welcomedeal|new_user",
}
selos = df["selos"].fillna("").str.lower()
for nome, padrao in SELOS.items():
    df[nome] = selos.str.contains(padrao).astype(int)

df["log_vendidos"] = np.log1p(df["vendidos"])     # log porque vai de 0 a 100 mil

df = df.drop(columns=["titulo_norm"])
df.to_csv("dados/produtos_tratados.csv", index=False)
print(f"\n{len(df)} fones prontos para o modelo -> dados/produtos_tratados.csv")
print(df["tipo"].value_counts())
