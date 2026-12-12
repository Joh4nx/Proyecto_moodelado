"""Ejecuta 01_UCB_Base.mdl (leido con PySD) en las 37 combinaciones de parametros de NetLogo y con demanda x2.
Uso: python ejecutar_escenarios_vensim.py <01_UCB_Base.mdl> <carpeta informe/datos> <carpeta de trabajo>
Los valores de la corrida base y de la demanda x2 coinciden con los de las tablas de Vensim PLE."""
import sys, warnings, pandas as pd
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings("ignore")
F = ["tiempo-max-mochila", "ruido-agora-base", "acople-ruido-agora-biblio", "prob-en-grupo", "regla-desvio"]
REG = {"otro-piso-biblio": 1, "ir-a-agora": 2, "salir": 3}
BASE = (15, 40, .25, .2, "otro-piso-biblio")
C = {"Ocupacion media biblioteca": "pct_media_biblio", "Ocupacion media Agora": "pct_media_agora", **{f"Ocupacion media piso {i}": f"pct_media_p{i}" for i in range(1, 6)},
     "Mochilas medias": "mochilas_media", "Ruido medio Agora": "ruido_p0", **{f"Ruido medio piso {i}": f"ruido_p{i}" for i in range(1, 6)}, "Flujo a Agora": "flujo-a-agora",
     "Flujo a biblioteca": "flujo-a-biblioteca", "Llegadas acumuladas": "total-llegadas", "Rechazos acumulados": "rechazos-acumulados", "Porcentaje salida anticipada": "abandono_ruido", "Balance personas": "balance", "Exceso capacidad": "exceso"}
SER = ["Ocupacion biblioteca", "Ocupacion Agora"] + [f"Ocupacion piso {i}" for i in range(1, 6)] + ["Reservas totales", "Puestos reservados totales", "Ocupantes totales", "Minuto del dia", "Dia de semana", "Abierto"]
def correr(a):
    import pysd
    py, dat, k = a
    m = pysd.load(py)
    p = {"Limite mochila": k[0], "Ruido base Agora": k[1], "Acople ruido": k[2], "Prob en grupo": k[3], "Politica desvio": REG[k[4]], "Factor demanda": k[5]}
    r = m.run(params=p, return_columns=list(C) + SER, return_timestamps=list(range(0, 20161, 5)))
    if k[:5] == BASE: r.to_csv(Path(dat) / ("vensim_serie_base.csv" if k[5] == 1 else "vensim_serie_demanda_x2.csv"), index_label="Time")
    return {**dict(zip(F, k)), "factor-demanda": k[5], **{C[c]: float(r[c].iloc[-1]) for c in C}}
if __name__ == "__main__":
    import pysd
    mdl, dat, tmp = map(Path, sys.argv[1:4])
    t = mdl.read_text(encoding="utf-8"); i = t.index("\\\\\\---///"); j = t.index("///---\\\\\\")
    (tmp / "ecuaciones.mdl").write_text(t[:i] + "\\\\\\---/// Sketch information - do not modify anything except names\nV300\n" + t[j:], encoding="utf-8")  # solo ecuaciones
    pysd.read_vensim(str(tmp / "ecuaciones.mdl"))
    df = pd.concat([pd.read_csv(dat / f"resumen_por_corrida_{n}.csv") for n in ["Inf_Base_14dias", "Inf_Mochilas_14dias", "Inf_Ruido_Acoplamiento_14dias", "Inf_Agrupacion_Desvios_14dias", "Inf_Factorial_14dias"]])
    ks = [tuple(x) + (1,) for x in df[F].drop_duplicates().itertuples(index=False, name=None)] + [BASE + (2,)]
    with ProcessPoolExecutor(8) as ex: res = list(ex.map(correr, [(str(tmp / "ecuaciones.py"), str(dat), k) for k in ks]))
    pd.DataFrame(res).to_csv(dat / "vensim_escenarios.csv", index=False); print("listo", len(res))
