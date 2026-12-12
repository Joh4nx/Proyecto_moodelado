"""Concordancia entre el modelo NetLogo (referencia) y el modelo Vensim alineado.
# -*- coding: utf-8 -*-
Uso: python comparar_vensim_netlogo.py <carpeta informe>
Lee datos/resumen_por_corrida_*.csv, serie_15min_*.csv.gz, vensim_escenarios.csv y vensim_serie_*.csv."""
import sys, json; sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
OUT = Path(sys.argv[1]); DAT = OUT / "datos"; GRA = OUT / "graficos"
plt.rcParams.update({"figure.dpi": 130, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .3})
NLc, VSc = "#2a6f97", "#e07a5f"
ZON = ["Ágora", "Piso 1", "Piso 2", "Piso 3", "Piso 4", "Piso 5"]; CAP = [200, 60, 80, 80, 30, 30]
F = ["tiempo-max-mochila", "ruido-agora-base", "acople-ruido-agora-biblio", "prob-en-grupo", "regla-desvio"]
EXP = ["Inf_Base_14dias", "Inf_Mochilas_14dias", "Inf_Ruido_Acoplamiento_14dias", "Inf_Agrupacion_Desvios_14dias", "Inf_Factorial_14dias"]
R = {n: pd.read_csv(DAT / f"resumen_por_corrida_{n}.csv") for n in EXP + ["Inf_Demanda_x2_14dias"]}
V = pd.read_csv(DAT / "vensim_escenarios.csv"); V1 = V[V["factor-demanda"] == 1]; V2 = V[V["factor-demanda"] == 2].iloc[0]
MET = {"pct_media_biblio": "Ocupación media Biblioteca (%)", "pct_media_agora": "Ocupación media Ágora (%)",
       **{f"pct_media_p{i}": f"Ocupación media Piso {i} (%)" for i in range(1, 6)}, "mochilas_media": "Puestos con mochila (media)",
       "ruido_p0": "Ruido medio Ágora", **{f"ruido_p{i}": f"Ruido medio Piso {i}" for i in range(1, 6)},
       "flujo-a-agora": "Movimientos hacia el Ágora", "flujo-a-biblioteca": "Movimientos hacia la Biblioteca",
       "total-llegadas": "Llegadas en 14 días", "rechazos-acumulados": "Rechazos"}
out = {}
# --- base
rb = R["Inf_Base_14dias"]; k = rb[F].iloc[0]; vb = V1[(V1[F] == k).all(axis=1)].iloc[0]
def tabla(r, v):
    return pd.DataFrame([{"indicador": t, "clave": c, "netlogo_media": r[c].mean(), "netlogo_sd": r[c].std(), "vensim": v[c],
                          "diferencia": v[c] - r[c].mean(), "dif_relativa_%": 100 * (v[c] / r[c].mean() - 1) if r[c].mean() else np.nan} for c, t in MET.items()])
tb = tabla(rb, vb); tb.round(4).to_csv(DAT / "comparacion_base_vensim_netlogo.csv", index=False, encoding="utf-8-sig")
t2 = tabla(R["Inf_Demanda_x2_14dias"], V2); t2.round(4).to_csv(DAT / "comparacion_demanda_x2_vensim_netlogo.csv", index=False, encoding="utf-8-sig")
out["base"] = {r.clave: [r.netlogo_media, r.netlogo_sd, r.vensim] for r in tb.itertuples()}; out["x2"] = {r.clave: [r.netlogo_media, r.netlogo_sd, r.vensim] for r in t2.itertuples()}
out["abandono"] = [float(vb["abandono_ruido"]), float(V2["abandono_ruido"])]
def tost(dif, m):
    n = len(dif); se = np.std(dif, ddof=1) / np.sqrt(n); d = np.mean(dif); h = stats.t.ppf(.95, n - 1) * se
    return {"n": n, "dif": float(d), "ic90": [float(d - h), float(d + h)], "margen": m, "p": float(max(stats.t.sf((d + m) / se, n - 1), stats.t.cdf((d - m) / se, n - 1)))}
out["tost_base"] = {c: tost(vb[c] - rb[c], 1.0) for c in ["pct_media_biblio", "pct_media_agora"]}
# --- escenarios
nl = pd.concat([R[n] for n in EXP]); g = nl.groupby(F)[list(MET)].mean().reset_index(); m = g.merge(V1, on=F, suffixes=("_nl", "_vs")); assert len(m) == len(V1) == len(g)
m[F + [f"{c}_{s}" for c in MET for s in ("nl", "vs")]].round(4).to_csv(DAT / "concordancia_37_escenarios.csv", index=False, encoding="utf-8-sig")
fil = []
for c, t in MET.items():
    if c in ("total-llegadas", "rechazos-acumulados"): continue
    a, b = m[c + "_nl"], m[c + "_vs"]; e = b - a
    fil.append({"indicador": t, "clave": c, "r": a.corr(b), "MAE": e.abs().mean(), "sesgo": e.mean(), "RMSE": np.sqrt((e ** 2).mean()), "error_max": e.abs().max(), "min_netlogo": a.min(), "max_netlogo": a.max()})
con = pd.DataFrame(fil); con.round(4).to_csv(DAT / "concordancia_resumen.csv", index=False, encoding="utf-8-sig")
out["esc"] = {r["clave"]: {k: float(r[k]) for k in ("r", "MAE", "sesgo", "RMSE", "error_max", "min_netlogo", "max_netlogo")} for r in fil}; out["n_esc"] = len(m)
out["tost_esc"] = {c: tost(m[c + "_vs"] - m[c + "_nl"], 1.0) for c in ["pct_media_biblio", "pct_media_agora"]}
# --- perfil horario lunes a viernes, cada 15 min
def perfil(exp, serie):
    d = pd.read_csv(DAT / f"serie_15min_{exp}.csv.gz"); d = d[d["abierto"] & (d["dia-semana"] <= 5)]
    n = pd.DataFrame({z: 100 * d[f"ocupacion-piso-{i}"] / CAP[i] for i, z in enumerate(ZON)}); n["Biblioteca"] = 100 * sum(d[f"ocupacion-piso-{i}"] for i in range(1, 6)) / 280
    n["min"] = d["minuto-del-dia"]; n = n.groupby("min").mean()
    s = pd.read_csv(DAT / serie); s = s[(s["Abierto"] == 1) & (s["Dia de semana"] <= 5)]; s["min"] = s["Minuto del dia"].round().astype(int)
    w = s.groupby("min")[["Ocupacion Agora"] + [f"Ocupacion piso {i}" for i in range(1, 6)] + ["Ocupacion biblioteca"]].mean(); w.columns = ZON + ["Biblioteca"]
    j = n.index.intersection(w.index); return n.loc[j], w.loc[j]
pb = perfil("Inf_Base_14dias", "vensim_serie_base.csv"); p2 = perfil("Inf_Demanda_x2_14dias", "vensim_serie_demanda_x2.csv")
for nom, (n, w) in (("perfil_base", pb), ("perfil_x2", p2)):
    out[nom] = {z: {"r": float(n[z].corr(w[z])), "rmse": float(np.sqrt(((n[z] - w[z]) ** 2).mean())), "n": len(n)} for z in n}
n, w = pb; n.add_suffix(" NetLogo").join(w.add_suffix(" Vensim")).round(3).to_csv(DAT / "perfil_15min_base_netlogo_vs_vensim.csv", encoding="utf-8-sig")
# --- efectos de los experimentos en ambos modelos
def ef(exp, c, f, lo, hi, filt=None):
    r = R[exp]; keys = r[F].drop_duplicates(); v = V1.merge(keys, on=F)
    if filt: r = r.query(filt); v = v.query(filt)
    return float(r.loc[r[f] == hi, c].mean() - r.loc[r[f] == lo, c].mean()), float(v.loc[v[f] == hi, c].mean() - v.loc[v[f] == lo, c].mean())
E = [("H1", "Mochila 15→10 min: puestos bloqueados", "Inf_Mochilas_14dias", "mochilas_media", F[0], 15, 10), ("H1", "Mochila 15→10 min: ocupación Biblioteca (pp)", "Inf_Mochilas_14dias", "pct_media_biblio", F[0], 15, 10),
     ("H4", "Acople 0→0,5: ocupación Biblioteca (pp)", "Inf_Factorial_14dias", "pct_media_biblio", F[2], 0, .5), ("H4", "Acople 0→0,5: ruido Piso 1", "Inf_Factorial_14dias", "ruido_p1", F[2], 0, .5), ("H4", "Acople 0→0,5: ruido Piso 3", "Inf_Factorial_14dias", "ruido_p3", F[2], 0, .5),
     ("H2", "Ruido Ágora 30→70: ocupación Ágora (pp)", "Inf_Ruido_Acoplamiento_14dias", "pct_media_agora", F[1], 30, 70), ("H2", "Ruido Ágora 30→70: movimientos a Biblioteca", "Inf_Ruido_Acoplamiento_14dias", "flujo-a-biblioteca", F[1], 30, 70),
     ("H3", "Grupos 0,1→0,4: ruido Piso 3", "Inf_Agrupacion_Desvios_14dias", "ruido_p3", F[3], .1, .4), ("H3", "Regla otro-piso→ir-a-agora: movimientos al Ágora", "Inf_Agrupacion_Desvios_14dias", "flujo-a-agora", F[4], "otro-piso-biblio", "ir-a-agora")]
efe = [(h, t, *ef(x, c, f, lo, hi)) for h, t, x, c, f, lo, hi in E]
pd.DataFrame(efe, columns=["hipotesis", "efecto", "netlogo", "vensim"]).round(3).to_csv(DAT / "efectos_netlogo_vs_vensim.csv", index=False, encoding="utf-8-sig"); out["efectos"] = efe
moc = V1.merge(R["Inf_Mochilas_14dias"][F].drop_duplicates(), on=F).sort_values(F[0]); out["moch_vs"] = {str(int(a)): [float(b), float(c)] for a, b, c in zip(moc[F[0]], moc["mochilas_media"], moc["pct_media_biblio"])}
# --- graficos
def barras(r, v, tit, fn):
    cs = ["pct_media_biblio", "pct_media_agora"] + [f"pct_media_p{i}" for i in range(1, 6)]; x = np.arange(7); fig, ax = plt.subplots(figsize=(7.2, 3.2)); top = max(r[cs].mean().max(), max(v[c] for c in cs))
    ax.bar(x - .2, r[cs].mean(), .38, yerr=r[cs].std(), capsize=3, color=NLc, label="NetLogo (media de 5 réplicas ± 1 DE)"); ax.bar(x + .2, [v[c] for c in cs], .38, color=VSc, label="Vensim")
    for i, c in enumerate(cs):
        ax.text(i - .2, r[c].mean() + r[c].std() + top * .02, f"{r[c].mean():.1f}".replace(".", ","), ha="center", fontsize=7.5); ax.text(i + .2, v[c] + top * .02, f"{v[c]:.1f}".replace(".", ","), ha="center", fontsize=7.5)
    ax.set_xticks(x, ["Biblioteca", "Ágora"] + ZON[1:]); ax.set_ylim(0, top * 1.25); ax.grid(axis="x", visible=False); ax.set_ylabel("Ocupación media (%)"); ax.set_title(tit); ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=2); fig.tight_layout(); fig.savefig(GRA / fn); plt.close(fig)
barras(rb, vb, "Ocupación media en horario abierto – escenario base", "03_netlogo_vs_vensim.png")
barras(R["Inf_Demanda_x2_14dias"], V2, "Ocupación media en horario abierto – demanda × 2", "12_demanda_x2_netlogo_vs_vensim.png")
fig, axs = plt.subplots(2, 3, figsize=(7.6, 4.4), sharex=True)
for ax, z in zip(axs.flat, ["Biblioteca", "Ágora", "Piso 1", "Piso 2", "Piso 3", "Piso 4"]):
    ax.plot(n.index / 60, n[z], color=NLc, lw=1.8, label="NetLogo"); ax.plot(w.index / 60, w[z], color=VSc, lw=1.5, ls="--", label="Vensim")
    ax.set_title(f"{z} (r = {out['perfil_base'][z]['r']:.3f})".replace(".", ","), fontsize=8.5); ax.set_ylim(0); ax.set_xticks([7, 12, 17, 22])
axs[0, 0].legend(frameon=False, fontsize=7.5); axs[0, 0].set_ylabel("Ocupación (%)"); axs[1, 0].set_ylabel("Ocupación (%)"); [a.set_xlabel("Hora") for a in axs[1]]
fig.suptitle("Perfil horario de lunes a viernes – escenario base", fontsize=10); fig.tight_layout(); fig.savefig(GRA / "10_perfil_netlogo_vs_vensim.png"); plt.close(fig)
fig, axs = plt.subplots(1, 4, figsize=(7.8, 2.5))
for ax, (c, t) in zip(axs, [("pct_media_biblio", "Biblioteca (%)"), ("pct_media_agora", "Ágora (%)"), ("ruido_p1", "Ruido Piso 1"), ("flujo-a-biblioteca", "Movim. a Biblioteca")]):
    a, b = m[c + "_nl"], m[c + "_vs"]; l = [min(a.min(), b.min()), max(a.max(), b.max())]; p = .06 * (l[1] - l[0]); l = [l[0] - p, l[1] + p]
    ax.plot(l, l, color="#888", lw=.9); ax.scatter(a, b, s=14, color=NLc, alpha=.75, edgecolor="white", lw=.4); ax.set_xlim(l); ax.set_ylim(l); ax.set_aspect("equal"); ax.set_title(t + "\nr = " + f"{a.corr(b):.4f}".replace(".", ","), fontsize=8.5); ax.set_xlabel("NetLogo"); ax.tick_params(labelsize=7)
axs[0].set_ylabel("Vensim"); fig.tight_layout(); fig.savefig(GRA / "11_concordancia_37_escenarios.png"); plt.close(fig)
J = DAT / "estadisticos_informe.json"; s = json.load(open(J, encoding="utf-8")); s.pop("docking", None); s["concordancia"] = out; json.dump(s, open(J, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(tb.round(3).to_string()); print(t2.round(3).to_string()); print(con.round(4).to_string()); print(json.dumps({k: out[k] for k in ("abandono", "tost_base", "tost_esc", "perfil_base", "perfil_x2", "efectos", "moch_vs", "n_esc")}, indent=0, ensure_ascii=False)); print(s["demanda_x2"])
