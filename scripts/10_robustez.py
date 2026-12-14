"""Análises de robustez, definidas depois dos resultados principais (pós-hoc).
Uso: python scripts/10_robustez.py [raiz_do_repositorio]
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
of = pd.read_csv(R/"data/raw/cib84_2025_municipios.csv", dtype=str, encoding="utf-8-sig").set_index("codigo_ibge_7")["regiao_saude_codigo"]
mp = pd.read_csv(R/"data/processed/mapas_sorteados.csv", dtype=str).drop(columns=["cadeia","ordem"])
cod = list(mp.columns)
L = np.vstack([of.reindex(cod).to_numpy().astype(int), mp.to_numpy().astype(int)])  # linha 0 = oficial
_, L = np.unique(L, return_inverse=True); L = L.reshape(1001, len(cod)); K = L.max()+1
viz = pd.read_csv(R/"data/raw/vizinhanca_municipal_SP.csv", dtype=str, encoding="utf-8-sig", sep=None, engine="python")

def prop_entre(idx, y, w):
    out = np.empty(len(L)); yc = y - np.average(y, weights=w); vt = np.sum(w*yc**2)
    for i in range(len(L)):
        g = L[i, idx]; sw = np.bincount(g, w, K); sy = np.bincount(g, w*yc, K); m = sw > 0
        out[i] = np.sum(sy[m]**2/sw[m]) / vt
    return out

E = {}
for s in (1, 2):
    e = pd.read_csv(R/f"data/processed/e0_municipal_SP_2008-2024_sexo{s}.csv", sep=";", dtype={"codigo_ibge_7":str}, encoding="utf-8-sig")
    e["porte"] = e.pessoas_ano / e.anos_periodo.astype(str).str.split(",").str.len()
    for per, b in e.groupby("periodo_efetivo"):
        E[(s, per)] = b[b.e0.notna()].set_index("codigo_ibge_7")
painel = sorted(set.intersection(*[set(b.index) for b in E.values()]))

pos = {c:i for i,c in enumerate(cod)}
def amostra(nome, b):
    if nome.startswith("porte_"): return b[b.porte >= int(nome.split("_")[1])]
    if nome == "painel_fixo": return b.loc[painel]
    return b
linhas, V = [], {}
for nome, pond in [("principal","populacao"),("principal","municipio"),("porte_10000","municipio"),("porte_20000","municipio"),("painel_fixo","municipio"),("painel_fixo","populacao")]:
    for k,b in E.items():
        d = amostra(nome, b); idx = np.array([pos[c] for c in d.index])
        w = d.pessoas_ano.to_numpy(float) if pond=="populacao" else np.ones(len(d))
        v = prop_entre(idx, d.e0.to_numpy(float), w); V[(nome,pond,k)] = v
        linhas.append(dict(analise=nome, ponderacao=pond, sexo=k[0], periodo=k[1], n=len(d), oficial=v[0],
            mediana=np.median(v[1:]), dif_pp=100*(v[0]-np.median(v[1:])), percentil=100*np.mean(v[1:]<=v[0]), p=(1+np.sum(v[1:]>=v[0]))/1001))
T = pd.DataFrame(linhas)

# Ajuste conjunto (min-P de Westfall-Young, passo único) e teste global, por família de 10 cenários
glob = []
for (nome,pond), g in T.groupby(["analise","ponderacao"], sort=False):
    M = np.array([V[(nome,pond,(r.sexo,r.periodo))] for r in g.itertuples()])
    P = np.array([(len(c) - np.searchsorted(np.sort(c), c, "left"))/len(c) for c in M])
    mn = P.min(axis=0)
    T.loc[g.index, "p_ajustado_minP"] = [(1+np.sum(mn[1:] <= P[j,0]))/1001 for j in range(len(P))]
    Z = (M - M[:,1:].mean(1, keepdims=True)) / M[:,1:].std(1, keepdims=True)
    t = Z.mean(0)
    glob.append(dict(analise=nome, ponderacao=pond, z_medio_oficial=t[0], p_global=(1+np.sum(t[1:]>=t[0]))/1001,
                     dif_pp_media=g.dif_pp.mean()))
G = pd.DataFrame(glob)

# Distância ao mapa oficial: fração dos pares vizinhos oficiais mantidos
a, b = viz.columns[:2]
par = np.array([(pos[x], pos[y]) for x,y in zip(viz[a], viz[b]) if x in pos and y in pos])
mesmo = L[0, par[:,0]] == L[0, par[:,1]]
ret = (L[1:, par[mesmo,0]] == L[1:, par[mesmo,1]]).mean(1)
ordem = np.argsort(ret, kind="stable"); longe = 1 + ordem[:250]; perto = 1 + ordem[-250:]
dist = []
for pond in ("populacao","municipio"):
    for k in E:
        v = V[("principal",pond,k)]
        dist.append(dict(ponderacao=pond, sexo=k[0], periodo=k[1], percentil_longe=100*np.mean(v[longe]<=v[0]),
                         percentil_perto=100*np.mean(v[perto]<=v[0]), correlacao=np.corrcoef(ret, v[1:])[0,1]))
D = pd.DataFrame(dist)
out = R/"outputs"
T.to_csv(out/"robustez_cenarios.csv", index=False); G.to_csv(out/"robustez_global.csv", index=False); D.to_csv(out/"robustez_distancia.csv", index=False)
pd.set_option("display.width", 220)
print("painel fixo:", len(painel), "| pares:", len(par), "mesma regiao oficial:", mesmo.sum(), "| retencao min/med/max:", ret.min().round(3), np.median(ret).round(3), ret.max().round(3), "| q25:", np.quantile(ret,.25).round(3))
print(T.round(4).to_string(index=False)); print(G.round(4).to_string(index=False)); print(D.round(2).to_string(index=False))
