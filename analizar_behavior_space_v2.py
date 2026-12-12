#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANALIZADOR BEHAVIORSPACE V2.0
Modelo ABM: Ocupación de espacios UCB - Sede La Paz

Qué hace:
  1) Lee CSV de BehaviorSpace, incluso cuando cada fila completa está envuelta
     entre comillas (formato que puede aparecer en exportaciones de NetLogo).
  2) Separa resultados finales por ejecución de indicadores calculados sobre
     toda la trayectoria temporal.
  3) Comprueba la calidad y finalización de las ejecuciones.
  4) Resume cada combinación experimental con IC del 95% basados en t de Student.
  5) Calcula efectos, interacciones, correlaciones y pruebas entre reglas.
  6) Genera CSV, gráficos PNG y un informe Markdown por experimento.

Instalación en Thonny / terminal:
    pip install pandas numpy scipy matplotlib seaborn

Uso desde terminal:
    python analizar_behavior_space_v2.py --csv-dir ./csv --output-dir ./resultados
    python analizar_behavior_space_v2.py --csv-dir ./csv --experiment ruido_acoplamiento

Uso sencillo en Thonny:
  - Crea una carpeta llamada "csv" junto a este archivo.
  - Coloca allí los cinco CSV (los nombres están en EXPERIMENT_FILES).
  - Ejecuta este archivo con F5.
  - Los resultados aparecerán en la carpeta "resultados".

IMPORTANTE:
  - El programa no inventa columnas que no estén en el CSV.
  - Para analizar medias temporales, BehaviorSpace debe guardar más de un paso
    por ejecución (idealmente cada tick/minuto).
  - Las pruebas estadísticas requieren varias repeticiones independientes por
    condición. Con una sola repetición se presentan descripciones, no evidencia
    inferencial suficiente.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import math
import re
import sys
import warnings
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from scipy import stats

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

warnings.filterwarnings("ignore", category=RuntimeWarning)
sns.set_theme(style="whitegrid", context="notebook")

# -----------------------------------------------------------------------------
# 1. CONFIGURACIÓN
# -----------------------------------------------------------------------------

EXPERIMENT_FILES = {
    "prueba_1dia": "UCB_Prueba_1dia.csv",
    "factorial_compacto": "UCB_Factorial_Compacto_14dias.csv",
    "sensibilidad_mochilas": "UCB_Sensibilidad_Mochilas_14dias.csv",
    "ruido_acoplamiento": "UCB_Ruido_Acoplamiento_14dias.csv",
    "agrupacion_desvios": "UCB_Agrupacion_Desvios_14dias.csv",
}

FACTORS = {
    "factorial_compacto": [
        "tiempo-max-mochila", "ruido-agora-base",
        "acople-ruido-agora-biblio", "prob-en-grupo",
    ],
    "sensibilidad_mochilas": ["tiempo-max-mochila"],
    "ruido_acoplamiento": ["ruido-agora-base", "acople-ruido-agora-biblio"],
    "agrupacion_desvios": ["prob-en-grupo", "regla-desvio"],
}

# Indicadores finales/cumulativos: se toma su valor final por ejecución.
FINAL_METRICS = [
    "total-llegadas", "rechazos-acumulados", "tasa-rechazo",
    "flujo-a-agora", "flujo-a-biblioteca",
    "total-usuarios-cierre", "usuarios-en-cierre",
    "ticks", "count turtles",
    'count turtles with [estado = "buscando"]',
    'count turtles with [estado = "ocupado"]',
    'count turtles with [estado = "descansando"]',
    'count turtles with [estado = "en_transito"]',
    'count turtles with [estado = "saliendo"]',
    'count turtles with [en-grupo?]',
]

# Indicadores de estado: se resumen sobre los ticks de cada ejecución.
TIME_METRICS = [
    "ocupacion-piso-0", "ocupacion-piso-1", "ocupacion-piso-2",
    "ocupacion-piso-3", "ocupacion-piso-4", "ocupacion-piso-5",
    "puestos-fisicamente-ocupados", "puestos-por-mochila",
    "puestos-reservados", "puestos-usados-total",
    "ruido-promedio-agora", "ruido-promedio-piso-1",
    "ruido-promedio-piso-2", "ruido-promedio-piso-3",
    "ruido-promedio-piso-4", "ruido-promedio-piso-5",
    'count turtles with [estado = "buscando"]',
    'count turtles with [estado = "ocupado"]',
    'count turtles with [estado = "descansando"]',
    'count turtles with [estado = "en_transito"]',
    'count turtles with [estado = "saliendo"]',
    'count turtles with [en-grupo?]', "count turtles",
]

EXPERIMENT_METRICS = {
    "prueba_1dia": [
        "ticks", "count turtles", "total-llegadas",
        "puestos-fisicamente-ocupados", "rechazos-acumulados", "tasa-rechazo",
    ],
    "factorial_compacto": TIME_METRICS + FINAL_METRICS,
    "sensibilidad_mochilas": [
        "puestos-por-mochila", "puestos-fisicamente-ocupados",
        "puestos-reservados", "puestos-usados-total",
        "ocupacion-piso-1", "ocupacion-piso-2", "ocupacion-piso-3",
        "total-llegadas", "rechazos-acumulados", "tasa-rechazo",
        "usuarios-en-cierre", "total-usuarios-cierre",
    ],
    "ruido_acoplamiento": TIME_METRICS + FINAL_METRICS,
    "agrupacion_desvios": [
        "count turtles", 'count turtles with [en-grupo?]',
        'count turtles with [estado = "buscando"]',
        'count turtles with [estado = "ocupado"]',
        'count turtles with [estado = "en_transito"]',
        "ocupacion-piso-0", "ocupacion-piso-1", "ocupacion-piso-2",
        "ocupacion-piso-3", "flujo-a-agora", "flujo-a-biblioteca",
        "total-llegadas", "rechazos-acumulados", "tasa-rechazo",
        "usuarios-en-cierre", "total-usuarios-cierre",
    ],
}

CAPACITIES = {
    "ocupacion-piso-0": 200,
    "ocupacion-piso-1": 60,
    "ocupacion-piso-2": 80,
    "ocupacion-piso-3": 80,
    "ocupacion-piso-4": 30,
    "ocupacion-piso-5": 30,
}

CUMULATIVE_METRICS = {
    "total-llegadas", "rechazos-acumulados", "flujo-a-agora",
    "flujo-a-biblioteca", "total-usuarios-cierre",
}

# -----------------------------------------------------------------------------
# 2. LECTURA ROBUSTA DE CSV BEHAVIORSPACE
# -----------------------------------------------------------------------------

def _parse_csv_line(line: str) -> list[str]:
    """Lee una línea CSV y vuelve a leerla si la fila completa está entrecomillada."""
    first = next(csv.reader([line], skipinitialspace=True))
    if len(first) == 1 and "," in first[0]:
        # Algunas exportaciones quedan como: "6,""20"",""150""..."
        second = next(csv.reader([first[0]], skipinitialspace=True))
        if len(second) > 1:
            return second
    return [x.strip() for x in first]


def _is_header(cells: list[str]) -> bool:
    normalized = [c.strip().strip('"').lower() for c in cells]
    return any(c in {"[run number]", "run number", "[run_number]", "run_id", "run"}
               for c in normalized)


def _clean_columns(columns: Iterable[str]) -> list[str]:
    cleaned = []
    for col in columns:
        name = str(col).strip().strip('"').strip()
        cleaned.append(name)
    return cleaned


def _convert_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte números y booleanos sin destruir factores textuales."""
    for col in df.columns:
        if df[col].dtype != object:
            continue
        s = df[col].astype(str).str.strip().str.strip('"')
        low = s.str.lower()
        nonempty = set(low[low.notna() & (low != "")].unique())
        if nonempty and nonempty.issubset({"true", "false"}):
            df[col] = low.map({"true": True, "false": False})
            continue
        numeric = pd.to_numeric(s.replace({"": np.nan, "nan": np.nan, "None": np.nan}),
                                errors="coerce")
        valid_original = s.notna() & (s != "")
        if valid_original.sum() and numeric.notna().sum() / valid_original.sum() >= 0.90:
            df[col] = numeric
        else:
            df[col] = s.replace({"": np.nan, "nan": np.nan, "None": np.nan})
    return df


def load_behaviorspace_csv(path: Path) -> pd.DataFrame:
    """Carga CSV estándar o exportación de NetLogo con filas doblemente envueltas."""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = [line for line in text.splitlines() if line.strip()]

    header_idx = None
    header = None
    for i, line in enumerate(lines):
        try:
            cells = _parse_csv_line(line)
        except Exception:
            continue
        if _is_header(cells):
            header_idx, header = i, cells
            break

    if header_idx is None or header is None:
        # Respaldo para CSV estándar con encabezados no habituales.
        try:
            df = pd.read_csv(path, comment="#", sep=None, engine="python")
            df.columns = _clean_columns(df.columns)
            return _convert_columns(df)
        except Exception as exc:
            raise ValueError(
                "No se encontró una fila de encabezados BehaviorSpace (por ejemplo, [run number])."
            ) from exc

    header = _clean_columns(header)
    rows = []
    malformed = 0
    for line in lines[header_idx + 1:]:
        try:
            cells = _parse_csv_line(line)
        except Exception:
            malformed += 1
            continue
        if len(cells) == 1 and not cells[0].strip():
            continue
        # A veces hay líneas residuales de metadatos entre el encabezado y los datos.
        if len(cells) != len(header):
            malformed += 1
            continue
        rows.append(cells)

    if not rows:
        raise ValueError("Se encontró el encabezado, pero no hay filas de datos válidas.")

    df = pd.DataFrame(rows, columns=header)
    df = _convert_columns(df)
    df.attrs["malformed_rows"] = malformed
    df.attrs["header_line"] = header_idx + 1
    return df

# -----------------------------------------------------------------------------
# 3. IDENTIFICACIÓN DE EJECUCIONES Y CONTROL DE CALIDAD
# -----------------------------------------------------------------------------

RUN_CANDIDATES = {"[run number]", "run number", "[run_number]", "[run id]", "run_id", "run"}
STEP_CANDIDATES = {"[step]", "step", "ticks", "[ticks]"}


def detect_columns(df: pd.DataFrame) -> tuple[str | None, str | None]:
    lookup = {str(c).strip().lower(): c for c in df.columns}
    run_col = next((lookup[x] for x in RUN_CANDIDATES if x in lookup), None)
    # Prefer [step] to ticks: both can be present, but [step] is BehaviorSpace's index.
    step_col = lookup.get("[step]") or lookup.get("step") or lookup.get("ticks") or lookup.get("[ticks]")
    return run_col, step_col


def get_final_rows(df: pd.DataFrame) -> pd.DataFrame:
    run_col, step_col = detect_columns(df)
    work = df.copy()
    if run_col is None:
        work["__run_id__"] = 1
        run_col = "__run_id__"
    if step_col is not None:
        work["__sort_step__"] = pd.to_numeric(work[step_col], errors="coerce")
        work = work.sort_values([run_col, "__sort_step__"], kind="stable", na_position="first")
    else:
        work = work.reset_index(drop=True)
    final = work.groupby(run_col, dropna=False, sort=False).tail(1).copy()
    return final.drop(columns=[c for c in ["__sort_step__"] if c in final.columns]).reset_index(drop=True)


def _expected_ticks(final_row: pd.Series, experiment: str) -> float:
    if "dias-simulacion" in final_row.index and pd.notna(final_row.get("dias-simulacion")):
        return float(final_row["dias-simulacion"]) * 1440
    if experiment == "prueba_1dia":
        return 1440.0
    return np.nan


def build_quality_report(df: pd.DataFrame, final: pd.DataFrame,
                         experiment: str, path: Path) -> pd.DataFrame:
    run_col, step_col = detect_columns(df)
    if run_col is None:
        run_col = "__run_id__"
        df = df.copy()
        df[run_col] = 1
        final = final.copy()
        final[run_col] = 1

    duplicate_count = 0
    if step_col is not None:
        duplicate_count = int(df.duplicated(subset=[run_col, step_col]).sum())

    rows = []
    for _, r in final.iterrows():
        expected = _expected_ticks(r, experiment)
        observed = np.nan
        # El reporter global ticks es la referencia primaria del horizonte.
        if "ticks" in r.index and pd.notna(r.get("ticks")):
            observed = float(r["ticks"])
        elif step_col and pd.notna(r.get(step_col)):
            observed = float(r[step_col])
        complete = (observed >= expected - 1) if pd.notna(expected) and pd.notna(observed) else np.nan
        rows.append({
            "run": r.get(run_col, np.nan),
            "paso_final": observed,
            "ticks_esperados": expected,
            "completada_segun_horizonte": complete,
            "filas_en_csv": int((df[run_col] == r.get(run_col)).sum()),
        })
    quality = pd.DataFrame(rows)
    quality.to_csv(path, index=False)
    return quality


def make_run_time_features(df: pd.DataFrame, final: pd.DataFrame,
                           factor_cols: list[str]) -> pd.DataFrame:
    """Calcula estadísticas temporales por ejecución, no mezclando ticks entre réplicas."""
    run_col, step_col = detect_columns(df)
    if run_col is None:
        work = df.copy()
        work["__run_id__"] = 1
        run_col = "__run_id__"
        final = final.copy()
        final[run_col] = 1
    else:
        work = df.copy()

    metrics = [m for m in TIME_METRICS if m in work.columns]
    for m in metrics:
        work[m] = pd.to_numeric(work[m], errors="coerce")
    run_params = [c for c in [run_col] + factor_cols if c in final.columns]
    base = final[run_params].drop_duplicates(subset=[run_col]).copy()

    if not metrics or step_col is None:
        return base

    feature_rows = []
    for run_value, group in work.groupby(run_col, dropna=False, sort=False):
        row = {run_col: run_value}
        # Mantener el orden temporal correcto dentro de cada ejecución.
        if step_col in group.columns:
            group = group.sort_values(step_col, kind="stable")
        open_group = None
        if "horario-abierto?" in group.columns:
            flag = group["horario-abierto?"]
            if flag.dtype != bool:
                flag = flag.astype(str).str.strip().str.lower().map({"true": True, "false": False})
            open_group = group.loc[flag.fillna(False)]
        for metric in metrics:
            s = pd.to_numeric(group[metric], errors="coerce").dropna()
            if s.empty:
                continue
            row[f"{metric}__media_tiempo"] = s.mean()
            row[f"{metric}__mediana_tiempo"] = s.median()
            row[f"{metric}__desv_tiempo"] = s.std(ddof=1) if len(s) > 1 else np.nan
            row[f"{metric}__max_tiempo"] = s.max()
            row[f"{metric}__p95_tiempo"] = s.quantile(0.95)
            row[f"{metric}__min_tiempo"] = s.min()
            row[f"{metric}__final"] = s.iloc[-1]
            if open_group is not None and not open_group.empty:
                s_open = pd.to_numeric(open_group[metric], errors="coerce").dropna()
                if not s_open.empty:
                    row[f"{metric}__media_horario_abierto"] = s_open.mean()
                    row[f"{metric}__max_horario_abierto"] = s_open.max()
                    row[f"{metric}__p95_horario_abierto"] = s_open.quantile(0.95)
        # Las siguientes variables son acumulativas. Su primera diferencia
        # aproxima eventos o movimientos ocurridos durante cada tick.
        for metric in ["total-llegadas", "rechazos-acumulados",
                       "flujo-a-agora", "flujo-a-biblioteca"]:
            if metric not in group.columns:
                continue
            cumulative = pd.to_numeric(group[metric], errors="coerce")
            increments = cumulative.diff().dropna()
            increments = increments[increments >= 0]
            if not increments.empty:
                row[f"{metric}__media_incremento_por_tick"] = increments.mean()
                row[f"{metric}__max_incremento_por_tick"] = increments.max()
                row[f"{metric}__ticks_con_incremento"] = int((increments > 0).sum())
        feature_rows.append(row)
    features = pd.DataFrame(feature_rows)
    result = base.merge(features, on=run_col, how="left")
    # Porcentajes de utilización media: capacidad física conocida del modelo.
    for metric, capacity in CAPACITIES.items():
        mean_col = f"{metric}__media_tiempo"
        if mean_col in result.columns:
            result[f"{metric}__utilizacion_media_pct"] = 100 * result[mean_col] / capacity
    return result

def save_data_diagnostics(df: pd.DataFrame, out: Path) -> None:
    """Exporta faltantes, tipos y claves duplicadas para auditar los datos."""
    rows = []
    for col in df.columns:
        rows.append({
            "columna": col,
            "tipo_detectado": str(df[col].dtype),
            "valores_faltantes": int(df[col].isna().sum()),
            "faltantes_pct": 100 * float(df[col].isna().mean()),
            "valores_distintos": int(df[col].nunique(dropna=True)),
        })
    pd.DataFrame(rows).to_csv(out / "diagnostico_columnas.csv", index=False)
    run_col, step_col = detect_columns(df)
    duplicates = int(df.duplicated(subset=[run_col, step_col]).sum()) if run_col and step_col else 0
    malformed = int(df.attrs.get("malformed_rows", 0))
    info = [
        f"Filas: {len(df)}", f"Columnas: {len(df.columns)}",
        f"Duplicados run-step: {duplicates}", f"Filas malformadas omitidas al leer: {malformed}",
        f"Columnas con faltantes: {int(df.isna().any().sum())}",
    ]
    (out / "diagnostico_general.txt").write_text("\n".join(info), encoding="utf-8")


# -----------------------------------------------------------------------------
# 4. ESTADÍSTICA DESCRIPTIVA E INFERENCIAL
# -----------------------------------------------------------------------------

def _ci_mean(series: pd.Series) -> tuple[float, float]:
    s = pd.to_numeric(series, errors="coerce").dropna()
    n = len(s)
    if n < 2:
        return np.nan, np.nan
    mean = float(s.mean())
    se = float(stats.sem(s))
    margin = float(stats.t.ppf(0.975, n - 1) * se)
    return mean - margin, mean + margin


def summarize(df: pd.DataFrame, group_cols: list[str], metric_cols: list[str]) -> pd.DataFrame:
    metric_cols = [m for m in metric_cols if m in df.columns]
    group_cols = [g for g in group_cols if g in df.columns]
    if not metric_cols:
        return pd.DataFrame()

    if group_cols:
        grouped = df.groupby(group_cols, dropna=False, observed=False)
        records = []
        for key, group in grouped:
            if not isinstance(key, tuple):
                key = (key,)
            record = dict(zip(group_cols, key))
            for metric in metric_cols:
                s = pd.to_numeric(group[metric], errors="coerce").dropna()
                low, high = _ci_mean(s)
                record.update({
                    f"{metric}__n": len(s),
                    f"{metric}__media": s.mean() if len(s) else np.nan,
                    f"{metric}__mediana": s.median() if len(s) else np.nan,
                    f"{metric}__desv": s.std(ddof=1) if len(s) > 1 else np.nan,
                    f"{metric}__ic95_inf": low,
                    f"{metric}__ic95_sup": high,
                    f"{metric}__min": s.min() if len(s) else np.nan,
                    f"{metric}__q25": s.quantile(0.25) if len(s) else np.nan,
                    f"{metric}__q75": s.quantile(0.75) if len(s) else np.nan,
                    f"{metric}__max": s.max() if len(s) else np.nan,
                })
            records.append(record)
        return pd.DataFrame(records)

    record = {}
    for metric in metric_cols:
        s = pd.to_numeric(df[metric], errors="coerce").dropna()
        low, high = _ci_mean(s)
        record.update({
            f"{metric}__n": len(s), f"{metric}__media": s.mean() if len(s) else np.nan,
            f"{metric}__mediana": s.median() if len(s) else np.nan,
            f"{metric}__desv": s.std(ddof=1) if len(s) > 1 else np.nan,
            f"{metric}__ic95_inf": low, f"{metric}__ic95_sup": high,
            f"{metric}__min": s.min() if len(s) else np.nan,
            f"{metric}__q25": s.quantile(0.25) if len(s) else np.nan,
            f"{metric}__q75": s.quantile(0.75) if len(s) else np.nan,
            f"{metric}__max": s.max() if len(s) else np.nan,
        })
    return pd.DataFrame([record])


def holm_adjust(p_values: Iterable[float]) -> list[float]:
    values = list(p_values)
    valid = [(i, float(p)) for i, p in enumerate(values) if pd.notna(p)]
    adjusted = [np.nan] * len(values)
    if not valid:
        return adjusted
    ordered = sorted(valid, key=lambda x: x[1])
    m = len(ordered)
    running = 0.0
    for rank, (idx, p) in enumerate(ordered):
        value = min(1.0, (m - rank) * p)
        running = max(running, value)
        adjusted[idx] = running
    return adjusted


def welch_comparison(a: pd.Series, b: pd.Series) -> dict:
    a = pd.to_numeric(a, errors="coerce").dropna()
    b = pd.to_numeric(b, errors="coerce").dropna()
    result = {"n_bajo": len(a), "n_alto": len(b), "media_bajo": np.nan,
              "media_alto": np.nan, "diferencia_alto_menos_bajo": np.nan,
              "ic95_inf_diferencia": np.nan, "ic95_sup_diferencia": np.nan,
              "p_value": np.nan, "hedges_g": np.nan}
    if len(a) < 2 or len(b) < 2:
        return result
    ma, mb = float(a.mean()), float(b.mean())
    va, vb = float(a.var(ddof=1)), float(b.var(ddof=1))
    na, nb = len(a), len(b)
    se2 = va / na + vb / nb
    if se2 > 0:
        se = math.sqrt(se2)
        dfree = (se2 ** 2) / (((va / na) ** 2 / (na - 1)) + ((vb / nb) ** 2 / (nb - 1)))
        tcrit = stats.t.ppf(0.975, dfree)
        diff = mb - ma
        ci_low, ci_high = diff - tcrit * se, diff + tcrit * se
    else:
        diff, ci_low, ci_high = mb - ma, mb - ma, mb - ma
    p = stats.ttest_ind(a, b, equal_var=False).pvalue
    pooled_df = na + nb - 2
    pooled_var = (((na - 1) * va) + ((nb - 1) * vb)) / pooled_df if pooled_df > 0 else np.nan
    d = (mb - ma) / math.sqrt(pooled_var) if pd.notna(pooled_var) and pooled_var > 0 else np.nan
    correction = 1 - (3 / (4 * pooled_df - 1)) if pooled_df > 1 else np.nan
    result.update({"media_bajo": ma, "media_alto": mb,
                   "diferencia_alto_menos_bajo": diff,
                   "ic95_inf_diferencia": ci_low, "ic95_sup_diferencia": ci_high,
                   "p_value": p, "hedges_g": d * correction if pd.notna(d) and pd.notna(correction) else np.nan})
    return result


def factor_effects(df: pd.DataFrame, factor_cols: list[str], metrics: list[str]) -> pd.DataFrame:
    rows = []
    for factor in factor_cols:
        vals = pd.Series(df[factor].dropna().unique()).tolist()
        try:
            vals = sorted(vals)
        except TypeError:
            vals = sorted(vals, key=str)
        if len(vals) < 2:
            continue
        low, high = vals[0], vals[-1]
        for metric in metrics:
            if metric not in df.columns:
                continue
            comp = welch_comparison(df.loc[df[factor] == low, metric],
                                    df.loc[df[factor] == high, metric])
            rows.append({"factor": factor, "metrica": metric,
                         "nivel_bajo": low, "nivel_alto": high, **comp})
    out = pd.DataFrame(rows)
    if not out.empty:
        out["p_ajustado_holm_por_metrica"] = np.nan
        for _, idx in out.groupby("metrica").groups.items():
            out.loc[idx, "p_ajustado_holm_por_metrica"] = holm_adjust(out.loc[idx, "p_value"].tolist())
        out["significativo_5pct_holm"] = out["p_ajustado_holm_por_metrica"] < 0.05
    return out


def _coded_factor(series: pd.Series) -> tuple[np.ndarray, str]:
    """Codifica factores numéricos en [-1, 1] o categóricos mediante dummies."""
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().sum() == series.notna().sum() and numeric.nunique() >= 2:
        lo, hi = numeric.min(), numeric.max()
        if hi == lo:
            return np.zeros(len(series)), "constante"
        return (2 * (numeric.to_numpy(dtype=float) - lo) / (hi - lo) - 1), "numerico_codificado_-1_1"
    codes, uniques = pd.factorize(series, sort=True)
    if len(uniques) == 2:
        return np.where(codes < 0, np.nan, 2 * codes - 1).astype(float), "categorico_2_niveles"
    return codes.astype(float), "categorico_codificado"


def factorial_ols(df: pd.DataFrame, factor_cols: list[str], metrics: list[str]) -> pd.DataFrame:
    """OLS con efectos principales e interacciones de dos factores."""
    if len(factor_cols) < 2:
        return pd.DataFrame()
    coded = {}
    coding = {}
    for f in factor_cols:
        coded[f], coding[f] = _coded_factor(df[f])
    terms = [(f, coded[f]) for f in factor_cols]
    # Para factores numéricos con más de dos niveles, añadir curvatura cuadrática
    # (centrada) para no imponer una relación estrictamente lineal.
    for f in factor_cols:
        numeric = pd.to_numeric(df[f], errors="coerce")
        if numeric.nunique(dropna=True) > 2:
            square = coded[f] ** 2
            finite = np.isfinite(square)
            if finite.any():
                square = square - np.nanmean(square[finite])
            terms.append((f"{f}^2", square))
    terms += [(f"{a} * {b}", coded[a] * coded[b])
              for a, b in itertools.combinations(factor_cols, 2)]
    X = np.column_stack([np.ones(len(df))] + [v for _, v in terms])
    term_names = ["intercepto"] + [name for name, _ in terms]

    rows = []
    for metric in metrics:
        if metric not in df.columns:
            continue
        y = pd.to_numeric(df[metric], errors="coerce").to_numpy(dtype=float)
        ok = np.isfinite(y) & np.isfinite(X).all(axis=1)
        xx, yy = X[ok], y[ok]
        n, k = xx.shape
        if n <= k + 1:
            continue
        beta = np.linalg.pinv(xx) @ yy
        residual = yy - xx @ beta
        df_resid = n - np.linalg.matrix_rank(xx)
        if df_resid <= 0:
            continue
        mse = float((residual @ residual) / df_resid)
        cov = mse * np.linalg.pinv(xx.T @ xx)
        se = np.sqrt(np.maximum(np.diag(cov), 0))
        tvals = np.divide(beta, se, out=np.full_like(beta, np.nan), where=se > 0)
        pvals = 2 * stats.t.sf(np.abs(tvals), df_resid)
        tcrit = stats.t.ppf(0.975, df_resid)
        ss_tot = float(((yy - yy.mean()) ** 2).sum())
        r2 = 1 - float((residual ** 2).sum()) / ss_tot if ss_tot > 0 else np.nan
        r2_adj = 1 - (1 - r2) * (n - 1) / df_resid if pd.notna(r2) else np.nan
        for j, name in enumerate(term_names):
            rows.append({"metrica": metric, "termino": name,
                         "coeficiente": beta[j], "error_estandar": se[j],
                         "ic95_inf": beta[j] - tcrit * se[j],
                         "ic95_sup": beta[j] + tcrit * se[j],
                         "p_value": pvals[j], "r2": r2, "r2_ajustado": r2_adj,
                         "n": n, "codificacion_factores": "; ".join(f"{k}={v}" for k, v in coding.items())})
    out = pd.DataFrame(rows)
    if not out.empty:
        out["p_ajustado_holm_por_metrica"] = np.nan
        for _, idx in out[out["termino"] != "intercepto"].groupby("metrica").groups.items():
            out.loc[idx, "p_ajustado_holm_por_metrica"] = holm_adjust(out.loc[idx, "p_value"].tolist())
    return out

# -----------------------------------------------------------------------------
# 5. GRÁFICOS Y PERFIL TEMPORAL
# -----------------------------------------------------------------------------

def save_fig(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=160, bbox_inches="tight")
    plt.close()


def plot_final_by_factor(final: pd.DataFrame, factors: list[str], metrics: list[str], plots: Path) -> None:
    for metric in metrics:
        if metric not in final.columns:
            continue
        for factor in factors:
            if factor not in final.columns or final[factor].nunique(dropna=True) > 12:
                continue
            data = final[[factor, metric]].copy()
            data[metric] = pd.to_numeric(data[metric], errors="coerce")
            data = data.dropna()
            if data.empty or data[factor].nunique() < 2:
                continue
            fig, ax = plt.subplots(figsize=(7.5, 4.5))
            if data[factor].nunique() <= 8:
                sns.boxplot(data=data, x=factor, y=metric, ax=ax, color="#8bb7d5")
                sns.stripplot(data=data, x=factor, y=metric, ax=ax,
                              color="black", alpha=0.35, size=3)
            else:
                sns.scatterplot(data=data, x=factor, y=metric, ax=ax, alpha=0.65)
            ax.set_title(f"{metric} según {factor}")
            ax.set_xlabel(factor)
            ax.set_ylabel(metric)
            ax.tick_params(axis="x", rotation=25)
            save_fig(plots / f"final_{safe_name(metric)}_por_{safe_name(factor)}.png")


def plot_time_profiles(df: pd.DataFrame, plots: Path, out: Path) -> pd.DataFrame:
    run_col, step_col = detect_columns(df)
    if step_col is None:
        return pd.DataFrame()
    metrics = [m for m in TIME_METRICS if m in df.columns]
    if not metrics:
        return pd.DataFrame()
    work = df.copy()
    work[step_col] = pd.to_numeric(work[step_col], errors="coerce")
    for m in metrics:
        work[m] = pd.to_numeric(work[m], errors="coerce")
    grouped = work.groupby(step_col)[metrics]
    mean = grouped.mean().add_suffix("__media")
    std = grouped.std(ddof=1).add_suffix("__desv")
    count = grouped.count().add_suffix("__n")
    profile = pd.concat([mean, std, count], axis=1).reset_index().rename(columns={step_col: "paso"})
    profile.to_csv(out / "trayectoria_promedio.csv", index=False)

    preferred = [
        "puestos-fisicamente-ocupados", "puestos-por-mochila", "puestos-reservados",
        "ruido-promedio-agora", "ruido-promedio-piso-1", "ruido-promedio-piso-2",
        "ruido-promedio-piso-3", "ruido-promedio-piso-4", "ruido-promedio-piso-5",
    ]
    for metric in [m for m in preferred if m in metrics]:
        y = f"{metric}__media"
        sd = f"{metric}__desv"
        fig, ax = plt.subplots(figsize=(10, 4.5))
        ax.plot(profile["paso"], profile[y], linewidth=1.2, label="Media entre ejecuciones")
        if sd in profile:
            lower = profile[y] - profile[sd]
            upper = profile[y] + profile[sd]
            ax.fill_between(profile["paso"], lower, upper, alpha=0.18, label="±1 desviación estándar")
        ax.set_title(f"Evolución temporal: {metric}")
        ax.set_xlabel("Paso / tick")
        ax.set_ylabel(metric)
        ax.legend()
        save_fig(plots / f"serie_{safe_name(metric)}.png")
    return profile


def plot_correlation(final: pd.DataFrame, plots: Path) -> pd.DataFrame:
    noise_cols = [c for c in ["ruido-promedio-agora", "ruido-promedio-piso-1",
                              "ruido-promedio-piso-2", "ruido-promedio-piso-3",
                              "ruido-promedio-piso-4", "ruido-promedio-piso-5"]
                  if c in final.columns]
    if len(noise_cols) < 2:
        return pd.DataFrame()
    corr = final[noise_cols].apply(pd.to_numeric, errors="coerce").corr(method="spearman")
    fig, ax = plt.subplots(figsize=(7.5, 6))
    sns.heatmap(corr, annot=True, fmt=".2f", vmin=-1, vmax=1, cmap="coolwarm", ax=ax)
    ax.set_title("Correlación de Spearman entre zonas (valores finales)")
    save_fig(plots / "correlacion_ruido_spearman.png")
    return corr

# -----------------------------------------------------------------------------
# 6. ANÁLISIS ESPECÍFICOS DE LOS CINCO EXPERIMENTOS
# -----------------------------------------------------------------------------

def analyze_prueba(final: pd.DataFrame, quality: pd.DataFrame, out: Path) -> dict:
    metrics = [m for m in EXPERIMENT_METRICS["prueba_1dia"] if m in final.columns]
    summary = summarize(final, [], metrics)
    summary.to_csv(out / "resumen_prueba.csv", index=False)
    completion = quality["completada_segun_horizonte"].dropna() if "completada_segun_horizonte" in quality else pd.Series(dtype=float)
    return {"n_runs": len(final), "summary": summary,
            "completion_rate": float(completion.astype(bool).mean()) if len(completion) else np.nan}


def analyze_factorial(final: pd.DataFrame, temporal: pd.DataFrame,
                      factors: list[str], out: Path) -> dict:
    metrics = list(dict.fromkeys(m for m in EXPERIMENT_METRICS["factorial_compacto"] if m in final.columns))
    summary = summarize(final, factors, metrics)
    summary.to_csv(out / "resumen_final_por_combinacion.csv", index=False)
    effects = factor_effects(final, factors, metrics)
    effects.to_csv(out / "efectos_principales_welch.csv", index=False)
    ols = factorial_ols(final, factors, metrics)
    ols.to_csv(out / "modelo_factorial_efectos_interacciones.csv", index=False)

    temporal_metrics = [c for c in temporal.columns if c.endswith("__media_tiempo") or c.endswith("__max_tiempo") or c.endswith("__p95_tiempo") or c.endswith("__media_incremento_por_tick") or c.endswith("__max_incremento_por_tick")
                       or c.endswith("__media_horario_abierto") or c.endswith("__max_horario_abierto") or c.endswith("__p95_horario_abierto")]
    temporal_summary = summarize(temporal, factors, temporal_metrics)
    temporal_summary.to_csv(out / "resumen_temporal_por_combinacion.csv", index=False)
    return {"n_runs": len(final), "summary": summary, "effects": effects,
            "ols": ols, "temporal_summary": temporal_summary}


def analyze_mochilas(final: pd.DataFrame, temporal: pd.DataFrame,
                      factors: list[str], out: Path) -> dict:
    factor = "tiempo-max-mochila"
    metrics = [m for m in EXPERIMENT_METRICS["sensibilidad_mochilas"] if m in final.columns]
    summary = summarize(final, [factor], metrics)
    summary.to_csv(out / "resumen_por_tiempo_mochila.csv", index=False)

    trends = []
    candidate_metrics = list(metrics)
    candidate_metrics += [c for c in temporal.columns
                          if c.endswith("__media_tiempo") or c.endswith("__media_incremento_por_tick") or c.endswith("__media_horario_abierto")]
    run_col = detect_columns(final)[0]
    temporal_value_cols = [c for c in temporal.columns
                           if c.endswith("__media_tiempo") or c.endswith("__max_tiempo") or c.endswith("__p95_tiempo")
                           or c.endswith("__media_incremento_por_tick") or c.endswith("__max_incremento_por_tick")
                       or c.endswith("__media_horario_abierto") or c.endswith("__max_horario_abierto") or c.endswith("__p95_horario_abierto")]
    if run_col and run_col in final.columns and run_col in temporal.columns:
        source = final.merge(temporal[[run_col] + temporal_value_cols], on=run_col, how="left")
    else:
        source = final.copy()
    for metric in candidate_metrics:
        if metric not in source.columns or factor not in source.columns:
            continue
        d = source[[factor, metric]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(d) < 3 or d[factor].nunique() < 2:
            continue
        rho, p = stats.spearmanr(d[factor], d[metric])
        slope, intercept, r, p_lin, stderr = stats.linregress(d[factor], d[metric])
        trends.append({"metrica": metric, "spearman_rho": rho, "p_spearman": p,
                       "pendiente_lineal": slope, "r_lineal": r,
                       "p_lineal": p_lin, "error_pendiente": stderr,
                       "n": len(d)})
    trends_df = pd.DataFrame(trends)
    if not trends_df.empty:
        trends_df["p_spearman_holm"] = holm_adjust(trends_df["p_spearman"].tolist())
    trends_df.to_csv(out / "tendencias_mochilas.csv", index=False)

    temporal_metrics = [c for c in temporal.columns if c.endswith("__media_tiempo") or c.endswith("__max_tiempo") or c.endswith("__p95_tiempo") or c.endswith("__media_incremento_por_tick") or c.endswith("__max_incremento_por_tick")
                       or c.endswith("__media_horario_abierto") or c.endswith("__max_horario_abierto") or c.endswith("__p95_horario_abierto")]
    temporal_summary = summarize(temporal, [factor], temporal_metrics)
    temporal_summary.to_csv(out / "resumen_temporal_mochilas.csv", index=False)
    return {"n_runs": len(final), "summary": summary, "trends": trends_df,
            "temporal_summary": temporal_summary}


def analyze_ruido(final: pd.DataFrame, temporal: pd.DataFrame,
                  factors: list[str], out: Path) -> dict:
    metrics = list(dict.fromkeys(m for m in EXPERIMENT_METRICS["ruido_acoplamiento"] if m in final.columns))
    summary = summarize(final, factors, metrics)
    summary.to_csv(out / "resumen_final_por_combinacion.csv", index=False)
    effects = factor_effects(final, factors, metrics)
    effects.to_csv(out / "efectos_principales_ruido.csv", index=False)
    ols = factorial_ols(final, factors, metrics)
    ols.to_csv(out / "regresion_ruido_con_interaccion.csv", index=False)

    temporal_metrics = [c for c in temporal.columns if c.endswith("__media_tiempo") or c.endswith("__max_tiempo") or c.endswith("__media_incremento_por_tick") or c.endswith("__max_incremento_por_tick")
                       or c.endswith("__media_horario_abierto") or c.endswith("__max_horario_abierto") or c.endswith("__p95_horario_abierto")]
    temporal_summary = summarize(temporal, factors, temporal_metrics)
    temporal_summary.to_csv(out / "resumen_temporal_ruido.csv", index=False)
    corr = plot_correlation(final, out / "plots")
    corr.to_csv(out / "correlacion_ruido_spearman.csv")
    return {"n_runs": len(final), "summary": summary, "effects": effects,
            "ols": ols, "temporal_summary": temporal_summary, "correlation": corr}


def analyze_agrupacion(final: pd.DataFrame, temporal: pd.DataFrame,
                       factors: list[str], out: Path) -> dict:
    metrics = list(dict.fromkeys(m for m in EXPERIMENT_METRICS["agrupacion_desvios"] if m in final.columns))
    group_cols = [c for c in ["regla-desvio", "prob-en-grupo"] if c in final.columns]
    summary = summarize(final, group_cols, metrics)
    summary.to_csv(out / "resumen_por_regla_y_probabilidad.csv", index=False)

    rule_rows = []
    rule_col = "regla-desvio"
    if rule_col in final.columns:
        levels = list(final[rule_col].dropna().unique())
        for metric in metrics:
            samples = [pd.to_numeric(final.loc[final[rule_col] == lev, metric], errors="coerce").dropna().to_numpy()
                       for lev in levels]
            samples = [s for s in samples if len(s) >= 2]
            if len(samples) >= 2:
                try:
                    h, p = stats.kruskal(*samples)
                    n_total, k = sum(len(s) for s in samples), len(samples)
                    eps2 = max(0.0, (h - k + 1) / (n_total - k)) if n_total > k else np.nan
                except Exception:
                    h, p, eps2 = np.nan, np.nan, np.nan
                rule_rows.append({"metrica": metric, "estadistico_kruskal": h,
                                  "p_value": p, "epsilon_cuadrado": eps2,
                                  "n_grupos_comparados": len(samples)})
    rule_tests = pd.DataFrame(rule_rows)
    if not rule_tests.empty:
        rule_tests["p_ajustado_holm"] = holm_adjust(rule_tests["p_value"].tolist())
    rule_tests.to_csv(out / "pruebas_reglas_desvio_kruskal.csv", index=False)

    # Comparaciones post-hoc de cada par de reglas (Mann-Whitney + Holm).
    pair_rows = []
    if rule_col in final.columns:
        levels_pair = list(final[rule_col].dropna().unique())
        for metric in metrics:
            for rule_a, rule_b in itertools.combinations(levels_pair, 2):
                a = pd.to_numeric(final.loc[final[rule_col] == rule_a, metric], errors="coerce").dropna()
                b = pd.to_numeric(final.loc[final[rule_col] == rule_b, metric], errors="coerce").dropna()
                if len(a) < 2 or len(b) < 2:
                    continue
                test = stats.mannwhitneyu(a, b, alternative="two-sided", method="auto")
                u = float(test.statistic)
                rank_biserial = (2 * u / (len(a) * len(b))) - 1
                pair_rows.append({"metrica": metric, "regla_a": rule_a, "regla_b": rule_b,
                                  "mediana_a": a.median(), "mediana_b": b.median(),
                                  "diferencia_mediana_b_menos_a": b.median() - a.median(),
                                  "rank_biserial_a_vs_b": rank_biserial,
                                  "p_value": test.pvalue, "n_a": len(a), "n_b": len(b)})
    pair_tests = pd.DataFrame(pair_rows)
    if not pair_tests.empty:
        pair_tests["p_ajustado_holm_por_metrica"] = np.nan
        for _, idx in pair_tests.groupby("metrica").groups.items():
            pair_tests.loc[idx, "p_ajustado_holm_por_metrica"] = holm_adjust(pair_tests.loc[idx, "p_value"].tolist())
    pair_tests.to_csv(out / "comparaciones_pareadas_reglas_mann_whitney.csv", index=False)

    probability_rows = []
    if "prob-en-grupo" in final.columns:
        for metric in metrics:
            d = final[["prob-en-grupo", metric]].apply(pd.to_numeric, errors="coerce").dropna()
            if len(d) >= 3 and d["prob-en-grupo"].nunique() >= 2:
                rho, p = stats.spearmanr(d["prob-en-grupo"], d[metric])
                probability_rows.append({"metrica": metric, "spearman_rho": rho,
                                         "p_value": p, "n": len(d)})
    prob_tests = pd.DataFrame(probability_rows)
    if not prob_tests.empty:
        prob_tests["p_ajustado_holm"] = holm_adjust(prob_tests["p_value"].tolist())
    prob_tests.to_csv(out / "tendencia_probabilidad_agrupacion.csv", index=False)

    temporal_metrics = [c for c in temporal.columns if c.endswith("__media_tiempo") or c.endswith("__max_tiempo") or c.endswith("__media_incremento_por_tick") or c.endswith("__max_incremento_por_tick")
                       or c.endswith("__media_horario_abierto") or c.endswith("__max_horario_abierto") or c.endswith("__p95_horario_abierto")]
    temporal_summary = summarize(temporal, group_cols, temporal_metrics)
    temporal_summary.to_csv(out / "resumen_temporal_agrupacion.csv", index=False)
    return {"n_runs": len(final), "summary": summary, "rule_tests": rule_tests,
            "pair_tests": pair_tests, "prob_tests": prob_tests, "temporal_summary": temporal_summary}

# -----------------------------------------------------------------------------
# 7. REPORTE AUTOMÁTICO
# -----------------------------------------------------------------------------

def _fmt_num(value, digits=3):
    try:
        if pd.isna(value):
            return "N/D"
        return f"{float(value):.{digits}f}"
    except Exception:
        return str(value)


def generate_report(experiment: str, result: dict, quality: pd.DataFrame,
                    df: pd.DataFrame, factors: list[str], out: Path) -> None:
    lines = [f"# Informe de análisis: {experiment}", ""]
    lines += [f"- Filas válidas en el CSV: **{len(df):,}**",
              f"- Ejecuciones identificadas: **{result.get('n_runs', 0):,}**"]
    run_col, step_col = detect_columns(df)
    if run_col:
        row_counts = df.groupby(run_col, dropna=False).size()
        lines.append(f"- Pasos registrados por ejecución: **mínimo {int(row_counts.min())}, mediana {int(row_counts.median())}, máximo {int(row_counts.max())}**")
        if row_counts.max() <= 1:
            lines.append("- **Aviso:** solo hay una observación por ejecución; no se puede estudiar la evolución temporal.")
    else:
        lines.append("- **Aviso:** no se detectó `[run number]`; el archivo podría no separar correctamente las réplicas.")
    complete = quality.get("completada_segun_horizonte", pd.Series(dtype=object)).dropna()
    if len(complete):
        lines.append(f"- Ejecuciones que alcanzan el horizonte configurado: **{int(complete.astype(bool).sum())}/{len(complete)}**")
    lines += ["", "## Criterios de interpretación", "",
              "- Los resultados finales se calculan con la última observación de cada ejecución.",
              "- Los indicadores temporales se calculan usando todos los pasos disponibles de cada ejecución.",
              "- `puestos-fisicamente-ocupados`, `puestos-por-mochila` y `puestos-reservados` se mantienen separados.",
              "- `flujo-a-agora` y `flujo-a-biblioteca` se interpretan como movimientos acumulados, no como ocupación.",
              "- `rechazos-acumulados` y `tasa-rechazo` respetan el reporter del modelo; no se equiparan con salidas normales o evacuación por cierre.",
              "- Los intervalos y pruebas entre escenarios dependen de que existan repeticiones independientes.",
              "", "## Cómo se interpretan los indicadores del modelo", "",
              "- El modelo representa 480 puestos: 200 en Ágora y 60, 80, 80, 30 y 30 en los pisos 1 a 5.",
              "- En piso 3, los 36 patches grupales forman seis cuartos de seis plazas; si no cabe el grupo completo, sus integrantes pueden recurrir a los 44 escritorios individuales.",
              "- En Ágora se intenta ubicar al grupo en un mismo sector. Si la asignación grupal no se logra, el procedimiento continúa con la búsqueda individual.",
              "- `count turtles with [en-grupo?]` cuenta integrantes que pertenecen a grupos, no el número de grupos.",
              "- La probabilidad efectiva de agrupación recibe un incremento de 0.15 para los objetivos del piso 3 y del Ágora (con tope 1.0). Por ello, `prob-en-grupo` es la probabilidad base.",
              "- Los reporters de ruido promedian los patches de cada piso; el ruido también se asigna a los patches de circulación.",
              "- `puestos-reservados` representa destinos reservados durante el tránsito. No se suma a `puestos-usados-total`, que en el modelo es ocupación física más puestos con mochila.",
              "- `usuarios-en-cierre` corresponde al último cierre registrado; `total-usuarios-cierre` acumula los usuarios presentes en los cierres diarios.", ""]

    missing_factors = [f for f in factors if f not in df.columns]
    if missing_factors:
        lines += ["## Factores no encontrados", "", ", ".join(f"`{x}`" for x in missing_factors), ""]
    present_metrics = [m for m in EXPERIMENT_METRICS.get(experiment, []) if m in df.columns]
    missing_metrics = [m for m in EXPERIMENT_METRICS.get(experiment, []) if m not in df.columns]
    lines += ["## Cobertura de indicadores", "",
              f"- Indicadores previstos presentes: **{len(present_metrics)}**",
              f"- Indicadores previstos ausentes: **{len(missing_metrics)}**"]
    if missing_metrics:
        lines.append("- Ausentes: " + ", ".join(f"`{m}`" for m in missing_metrics))
    lines.append("")

    if "completion_rate" in result:
        cr = result.get("completion_rate")
        lines += ["## Verificación de duración", "",
                  f"- Proporción que alcanza 1440 ticks (o el horizonte informado): **{_fmt_num(cr * 100 if pd.notna(cr) else np.nan, 1)}%**", ""]

    effects = result.get("effects")
    if isinstance(effects, pd.DataFrame) and not effects.empty:
        lines += ["## Efectos principales (comparación nivel bajo vs. alto)", "",
                  "La diferencia se define como media del nivel alto menos media del nivel bajo. Hedges g estandariza la magnitud.", ""]
        selected = effects.sort_values("p_ajustado_holm_por_metrica").head(15)
        lines.append(selected[["factor", "metrica", "nivel_bajo", "nivel_alto",
                               "diferencia_alto_menos_bajo", "hedges_g",
                               "p_ajustado_holm_por_metrica"]].to_string(index=False))
        lines.append("")

    ols = result.get("ols")
    if isinstance(ols, pd.DataFrame) and not ols.empty:
        lines += ["## Modelo factorial e interacciones", "",
                  "Modelo exploratorio con efectos principales e interacciones de dos factores. Para factores numéricos con más de dos niveles también estima términos cuadráticos. Los coeficientes usan factores codificados en una escala común; no son cambios por unidad original.", ""]
        selected = ols[ols["termino"] != "intercepto"].sort_values("p_ajustado_holm_por_metrica").head(20)
        lines.append(selected[["metrica", "termino", "coeficiente", "p_ajustado_holm_por_metrica", "r2_ajustado"]].to_string(index=False))
        lines.append("")

    trends = result.get("trends")
    if isinstance(trends, pd.DataFrame) and not trends.empty:
        lines += ["## Tendencias del tiempo máximo de mochila", "",
                  trends.sort_values("p_spearman_holm").head(15).to_string(index=False), ""]

    tests = result.get("rule_tests")
    if isinstance(tests, pd.DataFrame) and not tests.empty:
        lines += ["## Comparación de reglas de desvío", "",
                  "Kruskal-Wallis compara distribuciones entre reglas. Un resultado significativo indica que al menos una regla difiere; no identifica por sí solo cuál es mejor.", "",
                  tests.sort_values("p_ajustado_holm").head(15).to_string(index=False), ""]

    pair_tests = result.get("pair_tests")
    if isinstance(pair_tests, pd.DataFrame) and not pair_tests.empty:
        lines += ["### Comparaciones por pares entre reglas", "",
                  "Mann-Whitney compara dos reglas a la vez; los valores p se corrigen con Holm por indicador.", "",
                  pair_tests.sort_values("p_ajustado_holm_por_metrica").head(20).to_string(index=False), ""]

    probs = result.get("prob_tests")
    if isinstance(probs, pd.DataFrame) and not probs.empty:
        lines += ["## Relación con la probabilidad de agrupación", "",
                  probs.sort_values("p_ajustado_holm").head(15).to_string(index=False), ""]

    lines += ["## Advertencias para la interpretación", "",
              "1. Una media alta no es automáticamente mejor: debe interpretarse según el indicador. Por ejemplo, más ocupación puede significar uso eficiente, pero también saturación.",
              "2. Una correlación no demuestra causalidad. La lectura causal debe apoyarse en el diseño experimental y en controles adecuados.",
              "3. Si hay pocas repeticiones por combinación, los intervalos serán amplios y las pruebas tendrán poca potencia.",
              "4. Las métricas acumuladas deben compararse al mismo horizonte temporal; ejecuciones incompletas pueden sesgar la comparación.",
              "5. El CSV debe contener una fila por tick para que el análisis temporal represente toda la trayectoria.",
              "6. Las medias temporales globales mezclan todas las condiciones del experimento; para comparar configuraciones se deben consultar las tablas temporales agrupadas por factores.",
              "7. La media temporal global usa todo el horizonte, incluidos horarios cerrados, noches y fines de semana. Si el CSV contiene `horario-abierto?`, el programa calcula además medias, máximos y percentiles solo durante horas abiertas.",
              "8. Los perfiles de trayectoria globales mezclan condiciones experimentales; utiliza los resúmenes temporales por factor para comparar escenarios.", ""]
    (out / "reporte.md").write_text("\n".join(lines), encoding="utf-8")

# -----------------------------------------------------------------------------
# 8. ORQUESTACIÓN Y CLI
# -----------------------------------------------------------------------------

def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(s)).strip("_")[:80]


def analyze_one(experiment: str, csv_path: Path, output_dir: Path) -> dict:
    print(f"\n=== {experiment} ===")
    df = load_behaviorspace_csv(csv_path)
    print(f"CSV: {len(df):,} filas × {len(df.columns)} columnas")
    final = get_final_rows(df)
    # Control independiente del reporter tasa-rechazo del modelo.
    if {"total-llegadas", "rechazos-acumulados"}.issubset(final.columns):
        llegadas = pd.to_numeric(final["total-llegadas"], errors="coerce")
        rechazos = pd.to_numeric(final["rechazos-acumulados"], errors="coerce")
        final["tasa-rechazo_recalculada"] = np.where(
            llegadas.isna() | rechazos.isna(), np.nan,
            np.where(llegadas > 0, 100 * rechazos / llegadas, 0.0))
        if "tasa-rechazo" in final.columns:
            original = pd.to_numeric(final["tasa-rechazo"], errors="coerce")
            final["diferencia_tasa_rechazo_reporter_vs_recalculada"] = original - final["tasa-rechazo_recalculada"]
    out = output_dir / experiment
    plots = out / "plots"
    plots.mkdir(parents=True, exist_ok=True)
    save_data_diagnostics(df, out)

    factors_expected = FACTORS.get(experiment, [])
    factors = [f for f in factors_expected if f in final.columns]
    final.to_csv(out / "resultados_finales_por_ejecucion.csv", index=False)
    if "tasa-rechazo_recalculada" in final.columns:
        validation_cols = [c for c in ["[run number]", "run", "tasa-rechazo",
                                        "tasa-rechazo_recalculada",
                                        "diferencia_tasa_rechazo_reporter_vs_recalculada"]
                           if c in final.columns]
        final[validation_cols].to_csv(out / "validacion_tasa_rechazo.csv", index=False)

    quality = build_quality_report(df, final, experiment, out / "control_calidad_ejecuciones.csv")
    temporal = make_run_time_features(df, final, factors)
    temporal.to_csv(out / "indicadores_temporales_por_ejecucion.csv", index=False)
    profile = plot_time_profiles(df, plots, out)

    # Resumen general según la lista de métricas prevista para el experimento.
    metrics = [m for m in EXPERIMENT_METRICS.get(experiment, []) if m in final.columns]
    if metrics:
        summarize(final, [], metrics).to_csv(out / "estadistica_descriptiva_final.csv", index=False)

    # Gráficos comparativos y registro de columnas no encontradas.
    # Mantener un conjunto reducido de gráficos interpretables y rápidos de generar.
    preferred_plots = [
        "tasa-rechazo", "total-llegadas", "rechazos-acumulados",
        "puestos-fisicamente-ocupados", "puestos-por-mochila",
        "ocupacion-piso-0", "ocupacion-piso-3", "ruido-promedio-agora",
        "flujo-a-agora", "flujo-a-biblioteca",
    ]
    plot_metrics = [m for m in preferred_plots if m in final.columns]
    plot_final_by_factor(final, factors, plot_metrics, plots)
    if experiment in {"factorial_compacto", "ruido_acoplamiento"}:
        result = (analyze_factorial(final, temporal, factors, out)
                  if experiment == "factorial_compacto"
                  else analyze_ruido(final, temporal, factors, out))
    elif experiment == "sensibilidad_mochilas":
        result = analyze_mochilas(final, temporal, factors, out)
    elif experiment == "agrupacion_desvios":
        result = analyze_agrupacion(final, temporal, factors, out)
    else:
        result = analyze_prueba(final, quality, out)

    result["n_runs"] = len(final)
    generate_report(experiment, result, quality, df, factors_expected, out)

    missing = [m for m in EXPERIMENT_METRICS.get(experiment, []) if m not in df.columns]
    pd.DataFrame({"indicador_no_encontrado": missing}).to_csv(out / "indicadores_no_encontrados.csv", index=False)
    (out / "resumen_ejecucion.txt").write_text(
        f"Experimento: {experiment}\nArchivo: {csv_path.name}\n"
        f"Filas: {len(df)}\nEjecuciones: {len(final)}\n"
        f"Factores encontrados: {', '.join(factors) if factors else 'ninguno'}\n"
        f"Métricas temporales calculadas: {'sí' if not temporal.empty and len(temporal.columns) > len(factors) + 1 else 'no / no disponibles'}\n",
        encoding="utf-8")
    print(f"Resultados guardados en: {out}")
    return {"experiment": experiment, "rows": len(df), "runs": len(final), "out": out}


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Analizador avanzado de CSV BehaviorSpace UCB-ABM")
    parser.add_argument("--csv-dir", type=Path, default=script_dir / "csv",
                        help="Carpeta con los CSV BehaviorSpace (por defecto: ./csv)")
    parser.add_argument("--output-dir", type=Path, default=script_dir / "resultados",
                        help="Carpeta de salida (por defecto: ./resultados)")
    parser.add_argument("--experiment", default="all",
                        choices=["all"] + list(EXPERIMENT_FILES),
                        help="Analizar todos o un experimento específico")
    parser.add_argument("--continue-on-error", action="store_true",
                        help="Continuar con los demás experimentos si uno falla")
    args = parser.parse_args()

    if not args.csv_dir.exists():
        print(f"ERROR: no existe la carpeta CSV: {args.csv_dir}")
        print("Crea una carpeta llamada 'csv' junto al programa y coloca allí los archivos.")
        return 2

    args.output_dir.mkdir(parents=True, exist_ok=True)
    experiments = list(EXPERIMENT_FILES) if args.experiment == "all" else [args.experiment]
    completed = []
    failures = []

    for experiment in experiments:
        csv_path = args.csv_dir / EXPERIMENT_FILES[experiment]
        if not csv_path.exists():
            msg = f"No encontrado: {csv_path}"
            print(f"[OMITIDO] {msg}")
            failures.append((experiment, msg))
            continue
        try:
            completed.append(analyze_one(experiment, csv_path, args.output_dir))
        except Exception as exc:
            print(f"[ERROR] {experiment}: {exc}")
            failures.append((experiment, str(exc)))
            if not args.continue_on_error:
                raise

    index = ["# Índice de resultados", ""]
    for item in completed:
        index += [f"## {item['experiment']}",
                  f"- CSV: {item['rows']:,} filas",
                  f"- Ejecuciones: {item['runs']:,}",
                  f"- Carpeta: `{item['out'].name}`", ""]
    if failures:
        index += ["## Archivos omitidos o con errores", ""]
        index += [f"- **{name}**: {message}" for name, message in failures]
    (args.output_dir / "INDEX.md").write_text("\n".join(index), encoding="utf-8")

    print("\n" + "=" * 68)
    print(f"Análisis terminado. Revisar: {args.output_dir}")
    print(f"Experimentos analizados: {len(completed)} | omitidos/con error: {len(failures)}")
    print("Archivo principal de interpretación: cada experimento/reporte.md")
    print("=" * 68)
    return 0 if completed else 1


if __name__ == "__main__":
    raise SystemExit(main())
