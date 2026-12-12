"""Resume las corridas BehaviorSpace del informe y genera tablas + graficos."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

NL = Path(sys.argv[1]); OUT = Path(sys.argv[2])
DAT = OUT / "datos"; GRA = OUT / "graficos"
DAT.mkdir(parents=True, exist_ok=True); GRA.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"figure.dpi": 130, "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .3})
COL = ["#2a6f97", "#e07a5f", "#3d9970", "#8e6bbf", "#d4a017", "#5c5c5c"]
PISOS = ["Ágora", "Piso 1", "Piso 2", "Piso 3", "Piso 4", "Piso 5"]
CAP = [200, 60, 80, 80, 30, 30]
FACT = ["tiempo-max-mochila", "ruido-agora-base", "acople-ruido-agora-biblio", "prob-en-grupo", "regla-desvio"]

def leer(nombre):
    d = pd.read_csv(NL / f"{nombre}.csv", skiprows=6)
    d.columns = [c.replace('count turtles with [estado = "', "n_").replace('"]', "")
                 .replace("count turtles with [en-grupo?]", "n_en_grupo").replace("count turtles", "n_agentes")
                 for c in d.columns]
    d = d.rename(columns={"[run number]": "run", "[step]": "tick", "horario-abierto?": "abierto"})
    d["abierto"] = d["abierto"].astype(str).str.lower().eq("true")
    for i in range(6):
        d[f"pct_p{i}"] = 100 * d[f"ocupacion-piso-{i}"] / CAP[i]
    d["ocup_biblio"] = d[[f"ocupacion-piso-{i}" for i in range(1, 6)]].sum(axis=1)
    d["pct_biblio"] = 100 * d["ocup_biblio"] / 280
    d["pct_total"] = 100 * d["puestos-fisicamente-ocupados"] / 480
    return d

def resumen(d):
    ab = d[d["abierto"]]
    g = ab.groupby("run")
    r = pd.DataFrame({
        "ocup_media_total": g["puestos-fisicamente-ocupados"].mean(),
        "ocup_max_total": g["puestos-fisicamente-ocupados"].max(),
        "pct_media_total": g["pct_total"].mean(),
        "pct_media_biblio": g["pct_biblio"].mean(),
        "pct_max_biblio": g["pct_biblio"].max(),
        "pct_media_agora": g["pct_p0"].mean(),
        "pct_max_agora": g["pct_p0"].max(),
        **{f"pct_max_p{i}": g[f"pct_p{i}"].max() for i in range(1, 6)},
        **{f"pct_media_p{i}": g[f"pct_p{i}"].mean() for i in range(1, 6)},
        "mochilas_media": g["puestos-por-mochila"].mean(),
        "mochilas_max": g["puestos-por-mochila"].max(),
        "buscando_media": g["n_buscando"].mean(),
        **{f"ruido_p{i}": g[c].mean() for i, c in enumerate(["ruido-promedio-agora"] + [f"ruido-promedio-piso-{k}" for k in range(1, 6)])},
    })
    fin = d.sort_values("tick").groupby("run").last()
    for c in ["total-llegadas", "rechazos-acumulados", "tasa-rechazo", "flujo-a-agora", "flujo-a-biblioteca", "total-usuarios-cierre"]:
        r[c] = fin[c]
    for f in FACT:
        r[f] = fin[f]
    return r.reset_index()

res = {}
for nom in ["Inf_Base_14dias", "Inf_Mochilas_14dias", "Inf_Ruido_Acoplamiento_14dias",
            "Inf_Agrupacion_Desvios_14dias", "Inf_Factorial_14dias"]:
    print("procesando", nom, flush=True)
    d = leer(nom)
    r = resumen(d); r.to_csv(DAT / f"resumen_por_corrida_{nom}.csv", index=False, encoding="utf-8-sig")
    res[nom] = r
    if nom == "Inf_Base_14dias":
        base = d
    # serie compacta cada 15 min para los anexos de datos
    d[d["tick"] % 15 == 0].drop(columns=[c for c in d.columns if c.startswith("pct_")]).to_csv(
        DAT / f"serie_15min_{nom}.csv.gz", index=False, compression="gzip")

stats_out = {}

# ---------- BASE: perfil horario y serie de 14 dias ----------
b = base.copy(); b["hora"] = b["minuto-del-dia"] // 60
lab = b[(b["dia-semana"] <= 5)]
perf = lab.groupby(["run", "hora"])[[f"pct_p{i}" for i in range(6)] + ["n_agentes", "puestos-fisicamente-ocupados", "tasa-llegada"]].mean()
pm = perf.groupby("hora").mean(); ps = perf.groupby("hora").std()
pm.round(2).to_csv(DAT / "perfil_horario_base_lunes_viernes.csv", encoding="utf-8-sig")
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for i in range(6):
    ax.plot(pm.index, pm[f"pct_p{i}"], color=COL[i], lw=1.8, label=PISOS[i])
    ax.fill_between(pm.index, pm[f"pct_p{i}"] - ps[f"pct_p{i}"], pm[f"pct_p{i}"] + ps[f"pct_p{i}"], color=COL[i], alpha=.15)
ax.set_xlim(7, 22); ax.set_xlabel("Hora del día"); ax.set_ylabel("Ocupación física (% de la capacidad)")
ax.set_title("Perfil horario de ocupación – escenario base (lunes a viernes, 5 réplicas)")
ax.legend(ncol=3, fontsize=8, frameon=False); fig.tight_layout(); fig.savefig(GRA / "01_perfil_horario_base.png"); plt.close(fig)

r1 = b[b["run"] == b["run"].min()]
fig, ax = plt.subplots(figsize=(7.2, 3.2))
ax.plot(r1["tick"] / 1440, r1["puestos-fisicamente-ocupados"], color=COL[0], lw=.7, label="Puestos ocupados (de 480)")
ax.plot(r1["tick"] / 1440, r1["n_agentes"], color=COL[1], lw=.7, alpha=.8, label="Agentes presentes")
ax.set_xlabel("Día de simulación"); ax.set_ylabel("Personas / puestos"); ax.set_xlim(0, 14)
ax.set_title("Evolución en 14 días – escenario base (réplica 1)"); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(GRA / "02_serie_14dias_base.png"); plt.close(fig)

rb = res["Inf_Base_14dias"]
stats_out["base"] = {
    "n_rep": int(len(rb)),
    "llegadas_media": float(rb["total-llegadas"].mean()), "llegadas_sd": float(rb["total-llegadas"].std()),
    "llegadas_dia_habil": float(rb["total-llegadas"].mean() / 12),
    "pct_media_total": float(rb["pct_media_total"].mean()), "pct_media_biblio": float(rb["pct_media_biblio"].mean()),
    "pct_media_biblio_sd": float(rb["pct_media_biblio"].std()),
    "pct_media_agora": float(rb["pct_media_agora"].mean()),
    "ocup_max_total": float(rb["ocup_max_total"].max()), "pct_max_biblio": float(rb["pct_max_biblio"].max()),
    "pct_max_pisos": {i: float(rb[f"pct_max_p{i}"].max()) for i in range(1, 6)},
    "pct_max_agora": float(rb["pct_max_agora"].max()),
    "rechazos": float(rb["rechazos-acumulados"].sum()), "mochilas_max": float(rb["mochilas_max"].max()),
    "mochilas_media": float(rb["mochilas_media"].mean()),
    "flujo_agora": float(rb["flujo-a-agora"].mean()), "flujo_biblio": float(rb["flujo-a-biblioteca"].mean()),
    "pico_hora": int(pm["puestos-fisicamente-ocupados"].idxmax()), "pico_valor": float(pm["puestos-fisicamente-ocupados"].max()),
}
# IC 95% ocupacion media biblioteca (t de Student)
x = rb["pct_media_biblio"]; h = stats.t.ppf(.975, len(x) - 1) * x.std() / np.sqrt(len(x))
stats_out["base"]["ic95_biblio"] = [float(x.mean() - h), float(x.mean() + h)]

# ---------- Demanda x2 (copia del modelo con tasa-llegada duplicada; H5) ----------
# La comparacion con Vensim se hace en comparar_vensim_netlogo.py
nom = "Inf_Demanda_x2_14dias"
d2 = leer(nom); r2 = resumen(d2); r2.to_csv(DAT / f"resumen_por_corrida_{nom}.csv", index=False, encoding="utf-8-sig")
d2[d2["tick"] % 15 == 0].drop(columns=[c for c in d2.columns if c.startswith("pct_")]).to_csv(DAT / f"serie_15min_{nom}.csv.gz", index=False, compression="gzip")
stats_out["demanda_x2"] = {c: float(r2[c].mean()) for c in ["pct_media_biblio", "pct_media_agora", "rechazos-acumulados", "tasa-rechazo", "total-llegadas", "mochilas_media"] + [f"pct_media_p{i}" for i in range(1, 6)]}
stats_out["demanda_x2"] |= {"rechazos_min": float(r2["rechazos-acumulados"].min()), "rechazos_max": float(r2["rechazos-acumulados"].max()), "pct_max_p2": float(r2["pct_max_p2"].max()), "pct_max_biblio": float(r2["pct_max_biblio"].max())}

# ---------- utilidades de escenarios ----------
def caja(r, fac, met, titulo, ylab, fname, etiquetas=None):
    niveles = sorted(r[fac].unique(), key=lambda v: (str(type(v)), v))
    datos = [r.loc[r[fac] == n, met].values for n in niveles]
    fig, ax = plt.subplots(figsize=(5.4, 3.0))
    bp = ax.boxplot(datos, patch_artist=True, widths=.5)
    for p, c in zip(bp["boxes"], COL): p.set_facecolor(c); p.set_alpha(.55)
    for i, dd in enumerate(datos):
        ax.scatter(np.random.normal(i + 1, .04, len(dd)), dd, s=10, color="k", alpha=.6, zorder=3)
    ax.set_xticks(range(1, len(niveles) + 1), etiquetas or [str(n) for n in niveles])
    ax.set_xlabel(fac); ax.set_ylabel(ylab); ax.set_title(titulo)
    fig.tight_layout(); fig.savefig(GRA / fname); plt.close(fig)
    if all(len(dd) > 1 for dd in datos) and len(datos) > 1 and np.ptp(np.concatenate(datos)) > 0:
        F, p = stats.f_oneway(*datos); H, pk = stats.kruskal(*datos)
    else:
        F = p = H = pk = float("nan")
    return {"niveles": [str(n) for n in niveles], "medias": [float(np.mean(dd)) for dd in datos],
            "sd": [float(np.std(dd, ddof=1)) for dd in datos], "F": float(F), "p_anova": float(p), "H": float(H), "p_kruskal": float(pk)}

def tabla_esc(r, facs, mets, fname):
    t = r.groupby(facs)[mets].agg(["mean", "std"]).round(3)
    t.columns = [f"{a}_{b}" for a, b in t.columns]
    t.to_csv(DAT / fname, encoding="utf-8-sig"); return t

# ---------- Mochilas ----------
rm = res["Inf_Mochilas_14dias"]
stats_out["mochilas"] = {m: caja(rm, "tiempo-max-mochila", m, t, y, f) for m, t, y, f in [
    ("mochilas_media", "Puestos bloqueados por mochila", "Puestos con mochila (media, horario abierto)", "04_mochilas_bloqueo.png"),
    ("pct_media_biblio", "Ocupación media de la biblioteca", "Ocupación (%)", "05_mochilas_ocupacion.png"),
    ("mochilas_max", "Máximo de puestos con mochila", "Puestos", "05b_mochilas_max.png")]}
tabla_esc(rm, ["tiempo-max-mochila"], ["mochilas_media", "mochilas_max", "pct_media_biblio", "rechazos-acumulados", "total-llegadas"], "escenario_mochilas.csv")

# ---------- Ruido ----------
rr = res["Inf_Ruido_Acoplamiento_14dias"]
t = rr.groupby(["ruido-agora-base", "acople-ruido-agora-biblio"])[["ruido_p1", "ruido_p0", "flujo-a-biblioteca", "flujo-a-agora", "pct_media_biblio", "pct_media_agora"]].mean()
t.round(2).to_csv(DAT / "escenario_ruido_acoplamiento.csv", encoding="utf-8-sig")
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.0))
for j, (met, tt) in enumerate([("ruido_p1", "Ruido medio piso 1 (índice 0-100)"), ("flujo-a-biblioteca", "Movimientos hacia la biblioteca")]):
    for k, a in enumerate(sorted(rr["acople-ruido-agora-biblio"].unique())):
        s = rr[rr["acople-ruido-agora-biblio"] == a].groupby("ruido-agora-base")[met]
        axs[j].errorbar(s.mean().index, s.mean(), yerr=s.std(), marker="o", capsize=3, color=COL[k], label=f"acople = {a}")
    axs[j].set_xlabel("ruido-agora-base"); axs[j].set_title(tt, fontsize=9)
axs[0].legend(frameon=False, fontsize=7.5); fig.tight_layout(); fig.savefig(GRA / "06_ruido_acoplamiento.png"); plt.close(fig)
import statsmodels.formula.api as smf  # noqa
rr2 = rr.rename(columns={"ruido-agora-base": "rb", "acople-ruido-agora-biblio": "ac", "flujo-a-biblioteca": "fb"})
m1 = smf.ols("ruido_p1 ~ rb * ac", data=rr2).fit(); m2 = smf.ols("fb ~ rb * ac", data=rr2).fit()
stats_out["ruido"] = {"r2_ruido_p1": float(m1.rsquared), "coef_ruido_p1": {k: float(v) for k, v in m1.params.items()},
                      "p_ruido_p1": {k: float(v) for k, v in m1.pvalues.items()},
                      "r2_flujo_b": float(m2.rsquared), "coef_flujo_b": {k: float(v) for k, v in m2.params.items()},
                      "p_flujo_b": {k: float(v) for k, v in m2.pvalues.items()}}

# ---------- Agrupacion y desvios ----------
ra = res["Inf_Agrupacion_Desvios_14dias"]
tabla_esc(ra, ["prob-en-grupo", "regla-desvio"], ["pct_media_p3", "ruido_p3", "pct_media_agora", "rechazos-acumulados", "tasa-rechazo", "flujo-a-agora", "buscando_media"], "escenario_agrupacion_desvios.csv")
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.0))
for j, (met, tt) in enumerate([("ruido_p3", "Ruido medio piso 3"), ("flujo-a-agora", "Movimientos hacia el Ágora (14 días)")]):
    for k, rg in enumerate(sorted(ra["regla-desvio"].unique())):
        s = ra[ra["regla-desvio"] == rg].groupby("prob-en-grupo")[met]
        axs[j].errorbar(s.mean().index, s.mean(), yerr=s.std(), marker="o", capsize=3, color=COL[k], label=rg)
    axs[j].set_xlabel("prob-en-grupo"); axs[j].set_title(tt, fontsize=9)
axs[0].legend(frameon=False, fontsize=7.5); fig.tight_layout(); fig.savefig(GRA / "07_agrupacion_desvios.png"); plt.close(fig)
ra2 = ra.rename(columns={"prob-en-grupo": "pg", "regla-desvio": "rd"})
m3 = smf.ols("ruido_p3 ~ pg * C(rd)", data=ra2).fit()
stats_out["agrupacion"] = {"r2_ruido_p3": float(m3.rsquared), "p_pg": float(m3.pvalues.get("pg", np.nan)),
                           "coef_pg": float(m3.params.get("pg", np.nan)),
                           "rechazos_total": float(ra["rechazos-acumulados"].sum()),
                           "ruido_p3_por_pg": ra.groupby("prob-en-grupo")["ruido_p3"].mean().round(2).to_dict()}

# ---------- Factorial 2^4 ----------
rf = res["Inf_Factorial_14dias"]
facs = ["tiempo-max-mochila", "ruido-agora-base", "acople-ruido-agora-biblio", "prob-en-grupo"]
mets = {"pct_media_biblio": "Ocupación media biblioteca (%)", "mochilas_media": "Puestos con mochila (media)",
        "ruido_p1": "Ruido medio piso 1", "ruido_p3": "Ruido medio piso 3", "flujo-a-biblioteca": "Movimientos a biblioteca"}
efectos = []
for m in mets:
    for f in facs:
        lo, hi = sorted(rf[f].unique())
        a, bb = rf.loc[rf[f] == lo, m], rf.loc[rf[f] == hi, m]
        tt = stats.ttest_ind(bb, a, equal_var=False)
        efectos.append({"metrica": m, "factor": f, "bajo": lo, "alto": hi, "media_bajo": a.mean(), "media_alto": bb.mean(),
                        "efecto_alto_menos_bajo": bb.mean() - a.mean(), "p_valor": tt.pvalue})
ef = pd.DataFrame(efectos); ef.round(4).to_csv(DAT / "factorial_efectos_principales.csv", index=False, encoding="utf-8-sig")
fig, axs = plt.subplots(1, 3, figsize=(7.6, 2.8))
for ax, m in zip(axs, ["pct_media_biblio", "mochilas_media", "ruido_p3"]):
    e = ef[ef["metrica"] == m]
    ax.barh(range(4), e["efecto_alto_menos_bajo"], color=[COL[0] if p < .05 else "#bbbbbb" for p in e["p_valor"]])
    ax.set_yticks(range(4), ["mochila", "ruido Ágora", "acople", "grupos"] if ax is axs[0] else [""] * 4)
    ax.axvline(0, color="k", lw=.6); ax.set_title(mets[m], fontsize=8)
fig.suptitle("Diseño factorial 2^4: efecto de pasar de nivel bajo a alto (azul = p < 0,05)", fontsize=9)
fig.tight_layout(); fig.savefig(GRA / "08_factorial_efectos.png"); plt.close(fig)
stats_out["factorial"] = {"n_runs": int(len(rf))}

# ---------- Ocupacion maxima por piso (todas las corridas) ----------
todo = pd.concat(res.values())
mx = {PISOS[i]: float(todo[f"pct_max_p{i}"].max()) for i in range(1, 6)}; mx["Ágora"] = float(todo["pct_max_agora"].max())
stats_out["max_global"] = mx; stats_out["n_corridas_total"] = int(len(todo))
stats_out["rechazos_total_todas"] = float(todo["rechazos-acumulados"].sum())
fig, ax = plt.subplots(figsize=(6.0, 2.8))
ks = ["Ágora"] + PISOS[1:]
ax.bar(ks, [mx[k] for k in ks], color=COL[0], alpha=.8)
ax.axhline(100, color=COL[1], ls="--", lw=1); ax.text(5.4, 101, "capacidad", color=COL[1], fontsize=8, ha="right")
for i, k in enumerate(ks): ax.text(i, mx[k] + 2, f"{mx[k]:.0f}%", ha="center", fontsize=8)
ax.set_ylim(0, 115); ax.set_ylabel("Ocupación máxima observada (%)")
ax.set_title(f"Pico de ocupación en las {len(todo)} corridas de 14 días"); fig.tight_layout()
fig.savefig(GRA / "09_ocupacion_maxima_por_piso.png"); plt.close(fig)

json.dump(stats_out, open(DAT / "estadisticos_informe.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False, default=str)
print(json.dumps(stats_out, indent=1, ensure_ascii=False, default=str))
