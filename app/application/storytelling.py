from __future__ import annotations
from typing import Dict, Any, Optional, List
import pandas as pd
import numpy as np

from app.core.config import GROQ_API_KEY, GROQ_MODEL

try:
    from groq import Groq
except ImportError:
    Groq = None


# ==========================================
# 1. CLIENTE GROQ (Lazy Load)
# ==========================================
def _get_groq_client():
    if not Groq:
        print("⚠️ Error: Librería 'groq' no instalada. Ejecuta 'pip install groq'.")
        return None

    if not GROQ_API_KEY:
        print("⚠️ Error: GROQ_API_KEY no encontrada en variables de entorno (.env).")
        return None

    return Groq(api_key=GROQ_API_KEY)


# ==========================================
# 2. HELPER DE LLAMADA A API
# ==========================================
def _query_groq(context_text: str, instruction: str, max_tokens: int = 1024) -> str:
    """
    context_text: texto con los datos (KPIs, resúmenes de gráficos, etc.).
    instruction: reglas de estilo / rol del analista (system prompt).
    """
    client = _get_groq_client()
    if not client:
        return "IA no disponible (Verifica API Key)."

    try:
        system_content = (
            "Eres un experto en análisis de datos de negocios. "
            "Responde estrictamente basado en los datos proporcionados. "
            "No inventes cifras ni hagas sumas mentales aproximadas: usa exactamente "
            "los totales y porcentajes ya calculados en el texto.\n\n"
            + instruction
        )

        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": context_text},
        ]

        chat_completion = client.chat.completions.create(
            messages=messages,
            model=GROQ_MODEL,
            temperature=0.3,
            max_tokens=max(max_tokens, 1024),
            extra_body={"reasoning_effort": "low"},
        )

        content = (chat_completion.choices[0].message.content or "").strip()
        if not content:
            print(f"[Groq] Respuesta vacía (finish_reason={chat_completion.choices[0].finish_reason})")
            return "No se pudo generar el texto con IA."

        return content

    except Exception as e:
        print(f"Error llamando a Groq: {e}")
        return "No se pudo generar el texto con IA."


# ==========================================
# 3. HELPERS NUMÉRICOS
# ==========================================
def _fmt_number(value: float, decimals: int = 0) -> str:
    if pd.isna(value):
        return "-"
    return f"{value:,.{decimals}f}"


def _safe_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _resample_monthly_sum(series: pd.Series) -> pd.Series:
    try:
        return series.resample("ME").sum()
    except ValueError:
        return series.resample("M").sum()


# ==========================================
# 4. CONTEXTO GLOBAL DEL DATASET
# ==========================================
def get_dataset_fingerprint(df: pd.DataFrame, spec: Dict[str, Any]) -> str:
    kpis = spec.get("kpis", [])
    kpi_text: List[str] = []
    for k in kpis:
        val: str | float = "-"
        col = k.get("col")
        op = k.get("op")
        title = k.get("title", "Métrica")

        if op == "count_rows":
            val = _fmt_number(len(df))
        elif col and col in df.columns:
            series = _safe_numeric(df[col])
            if op == "sum":
                val = _fmt_number(series.sum())
            elif op == "mean":
                val = _fmt_number(series.mean(), decimals=2)
                title = f"{title} por registro (ticket promedio)"
            elif op == "nunique":
                val = _fmt_number(df[col].nunique())
        kpi_text.append(f"- {title}: {val}")

    schema = spec.get("schema", {})
    date_col: Optional[str] = schema.get("primary_date")
    metric_col: Optional[str] = schema.get("primary_metric")
    trend_text = "No se detectó serie temporal clara."

    if date_col and date_col in df.columns:
        try:
            cols = [date_col]
            if metric_col and metric_col in df.columns:
                cols.append(metric_col)

            df_t = df[cols].copy()
            df_t[date_col] = pd.to_datetime(df_t[date_col], errors="coerce")
            df_t = df_t.dropna(subset=[date_col]).sort_values(date_col)

            if not df_t.empty:
                start = df_t[date_col].iloc[0]
                end = df_t[date_col].iloc[-1]
                duration = (end - start).days
                trend_text = f"Periodo analizado: del {start.date()} al {end.date()} ({duration} días)."

                if metric_col and metric_col in df_t.columns:
                    df_t[metric_col] = _safe_numeric(df_t[metric_col])
                    df_t = df_t.dropna(subset=[metric_col]).set_index(date_col)

                    monthly_data = _resample_monthly_sum(df_t[metric_col])
                    monthly_data = monthly_data[monthly_data > 0]

                    if len(monthly_data) >= 2:
                        v_start = monthly_data.iloc[0]
                        v_end = monthly_data.iloc[-1]
                        growth = ((v_end - v_start) / v_start) * 100
                        trend_text += (
                            f" Variación acumulada del periodo completo ({len(monthly_data)} meses): "
                            f"primer mes {_fmt_number(v_start)} vs último mes {_fmt_number(v_end)} "
                            f"({_fmt_number(growth, 1)}% acumulado, NO es tasa mensual)."
                        )
        except Exception:
            trend_text += " (Cálculo de tendencia no disponible)."

    pareto_text = ""
    dims: List[str] = schema.get("dims", []) or []
    if dims and metric_col and metric_col in df.columns and dims[0] in df.columns:
        dim = dims[0]
        try:
            grouped = _safe_numeric(df[metric_col]).groupby(df[dim]).sum().sort_values(ascending=False)
            total_val = grouped.sum()
            if total_val > 0:
                top_3_pct = (grouped.head(3).sum() / total_val) * 100
                top_3_labels = ", ".join(str(idx) for idx in grouped.head(3).index)
                pareto_text = (
                    f"Concentración en '{dim}': Top 3 ({top_3_labels}) "
                    f"concentra el {_fmt_number(top_3_pct, 1)}% del total."
                )
        except Exception:
            pareto_text = ""

    parts = ["CONTEXTO GLOBAL DEL NEGOCIO:", *kpi_text, trend_text]
    if pareto_text:
        parts.append(pareto_text)
    return "\n".join(parts)


# ==========================================
# 5. PREPARACIÓN LOCAL DE CADA GRÁFICO
# ==========================================
def _summarize_categorical_distribution(
    series: pd.Series,
    values: Optional[pd.Series] = None,
    max_items: int = 5,
    value_label: str = "valor",
) -> str:
    if values is not None:
        v = _safe_numeric(values)
        grouped = v.groupby(series).sum().sort_values(ascending=False)
        metric_desc = f"sobre '{value_label}'"
    else:
        grouped = series.value_counts(dropna=False)
        metric_desc = "por frecuencia de registros"

    grouped = grouped.dropna()
    total = grouped.sum()
    if total <= 0 or grouped.empty:
        return "No se pudo calcular distribución."

    n_cats = len(grouped)
    top = grouped.head(max_items)
    chunks: List[str] = []

    for i, (cat, val) in enumerate(top.items(), 1):
        pct = (val / total) * 100
        chunks.append(f"#{i} {cat}: {_fmt_number(pct, 1)}% ({_fmt_number(val)})")

    extra: List[str] = []
    if n_cats >= 2:
        top2_pct = (grouped.head(2).sum() / total) * 100
        extra.append(f"Acumulado Top 2: {_fmt_number(top2_pct, 1)}%")
    if n_cats >= 3:
        top3_pct = (grouped.head(3).sum() / total) * 100
        extra.append(f"Acumulado Top 3: {_fmt_number(top3_pct, 1)}%")
    if n_cats > max_items:
        top_n_pct = (top.sum() / total) * 100
        rest_val = grouped.iloc[max_items:].sum()
        rest_pct = (rest_val / total) * 100
        extra.append(
            f"Top {max_items} combinado: {_fmt_number(top_n_pct, 1)}%; "
            f"Resto ({n_cats - max_items} elementos fuera del Top {max_items}): "
            f"{_fmt_number(rest_pct, 1)}% ({_fmt_number(rest_val)})"
        )

    return (
        f"Distribución categórica {metric_desc} ({n_cats} categorías en total). "
        f"Total: {_fmt_number(total)}. "
        + "; ".join(chunks)
        + (". " + " | ".join(extra) + "." if extra else ".")
    )


def _summarize_treemap(
    df: pd.DataFrame,
    cat_field: str,
    sub_field: Optional[str],
    val_col: Optional[str],
) -> str:
    base = _summarize_categorical_distribution(
        df[cat_field],
        df[val_col] if (val_col and val_col in df.columns) else None,
        value_label=val_col or "frecuencia",
    )
    if sub_field and sub_field in df.columns and val_col and val_col in df.columns:
        v = _safe_numeric(df[val_col])
        top_sub = v.groupby(df[sub_field]).sum().sort_values(ascending=False).head(3)
        total = v.sum()
        if total > 0 and not top_sub.empty:
            sub_str = "; ".join(
                f"{p}: {_fmt_number(val)} ({_fmt_number(val / total * 100, 1)}%)"
                for p, val in top_sub.items()
            )
            top3_sub_pct = (top_sub.sum() / total) * 100
            base += (
                f" Top 3 en '{sub_field}' (suman exactamente {_fmt_number(top3_sub_pct, 1)}% del total): "
                f"{sub_str}."
            )
    return base


def _summarize_line_series(df: pd.DataFrame, x: str, y: Optional[str]) -> str:
    if x not in df.columns:
        return "Columna temporal no encontrada."

    df_t = df.copy()
    df_t[x] = pd.to_datetime(df_t[x], errors="coerce")
    df_t = df_t.dropna(subset=[x]).sort_values(x)
    if df_t.empty:
        return "Sin fechas válidas."

    if y and y in df_t.columns:
        df_t[y] = _safe_numeric(df_t[y])
        df_t = df_t.dropna(subset=[y])
    else:
        df_t["_count"] = 1
        df_t = df_t.groupby(x)["_count"].sum().reset_index()
        y = "_count"

    if df_t.empty:
        return "Sin datos válidos para la serie temporal."

    try:
        series = df_t.set_index(x)[y]
        monthly = _resample_monthly_sum(series)
        monthly = monthly[monthly > 0]

        if len(monthly) >= 2:
            first_val = monthly.iloc[0]
            last_val = monthly.iloc[-1]
            change_pct = ((last_val - first_val) / first_val) * 100 if first_val else 0
            max_m = monthly.idxmax().strftime("%Y-%m")
            min_m = monthly.idxmin().strftime("%Y-%m")
            return (
                f"Serie mensual '{y}' sobre '{x}' ({len(monthly)} meses). "
                f"Primer mes ({monthly.index[0].strftime('%Y-%m')}): {_fmt_number(first_val)}; "
                f"último mes ({monthly.index[-1].strftime('%Y-%m')}): {_fmt_number(last_val)}. "
                f"Variación acumulada inicio-fin: {_fmt_number(change_pct, 1)}%. "
                f"Mes más alto: {max_m} ({_fmt_number(monthly.max())}); "
                f"mes más bajo: {min_m} ({_fmt_number(monthly.min())})."
            )
    except Exception:
        pass

    first_val = df_t[y].iloc[0]
    last_val = df_t[y].iloc[-1]
    change_pct = ((last_val - first_val) / first_val) * 100 if first_val else 0
    return (
        f"Serie temporal '{y}' sobre '{x}'. "
        f"Inicio: {_fmt_number(first_val)}; Fin: {_fmt_number(last_val)}. "
        f"Variación acumulada: {_fmt_number(change_pct, 1)}%."
    )


def _summarize_numeric_distribution(series: pd.Series, col_name: str) -> str:
    s = _safe_numeric(series).dropna()
    if s.empty:
        return "Sin datos numéricos."
    return (
        f"Distribución '{col_name}' ({len(s)} registros): "
        f"Min {_fmt_number(s.min())}, Mediana {_fmt_number(s.median())}, "
        f"Promedio {_fmt_number(s.mean())}, P95 {_fmt_number(s.quantile(0.95))}, "
        f"Max {_fmt_number(s.max())}."
    )


def _summarize_heatmap_pivot(
    df: pd.DataFrame, date_col: Optional[str], row_col: Optional[str], val_col: Optional[str]
) -> str:
    if not all(c and c in df.columns for c in [date_col, row_col, val_col]):
        return "Datos de mapa de calor insuficientes."

    tmp = pd.DataFrame({
        "date": pd.to_datetime(df[date_col], errors="coerce"),
        "row": df[row_col].astype(str),
        "val": _safe_numeric(df[val_col]),
    }).dropna()
    if tmp.empty:
        return "Sin datos válidos para el mapa de calor."

    tmp["mes"] = tmp["date"].dt.strftime("%Y-%m")
    piv = tmp.pivot_table(index="row", columns="mes", values="val", aggfunc="sum").fillna(0)
    stacked = piv.stack().sort_values(ascending=False)
    top3 = stacked[stacked > 0].head(3)
    peaks = "; ".join(f"{r} en {m}: {_fmt_number(v)}" for (r, m), v in top3.items())

    row_totals = piv.sum(axis=1).sort_values(ascending=False)
    return (
        f"Mapa de calor '{row_col}' vs meses sobre '{val_col}'. "
        f"Celdas pico más altas: {peaks}. "
        f"Mayor acumulado: {row_totals.index[0]} ({_fmt_number(row_totals.iloc[0])}); "
        f"menor acumulado: {row_totals.index[-1]} ({_fmt_number(row_totals.iloc[-1])})."
    )


def _summarize_calendar(df: pd.DataFrame, date_col: Optional[str], val_col: Optional[str]) -> str:
    if not date_col or date_col not in df.columns:
        return "Sin columna de fecha para calendario."

    tmp = pd.DataFrame({"date": pd.to_datetime(df[date_col], errors="coerce")})
    tmp["val"] = _safe_numeric(df[val_col]) if (val_col and val_col in df.columns) else 1.0
    tmp = tmp.dropna()
    if tmp.empty:
        return "Sin datos diarios válidos."

    daily = tmp.groupby(tmp["date"].dt.date)["val"].sum().sort_values(ascending=False)
    n_days_active = len(daily)
    total_days_span = (max(daily.index) - min(daily.index)).days + 1
    avg_active = daily.mean()
    avg_calendar = daily.sum() / max(1, total_days_span)
    top3 = "; ".join(f"{d}: {_fmt_number(v)}" for d, v in daily.head(3).items())
    return (
        f"Intensidad diaria sobre '{val_col or 'registros'}' "
        f"({n_days_active} días con ventas de {total_days_span} días calendario). "
        f"Promedio por día calendario: {_fmt_number(avg_calendar)}; "
        f"promedio por día activo: {_fmt_number(avg_active)}. "
        f"Días pico: {top3}."
    )


def _summarize_scatter(df: pd.DataFrame, x_col: Optional[str], y_col: Optional[str]) -> str:
    if not x_col or not y_col or x_col not in df.columns or y_col not in df.columns:
        return "Columnas numéricas insuficientes para dispersión."

    tmp = pd.DataFrame({
        "x": _safe_numeric(df[x_col]),
        "y": _safe_numeric(df[y_col]),
    }).dropna()
    if len(tmp) < 3:
        return "Muy pocos puntos para analizar correlación."

    corr = tmp["x"].corr(tmp["y"])
    q95_x = tmp["x"].quantile(0.95)
    q95_y = tmp["y"].quantile(0.95)
    high_y = tmp[tmp["y"] > q95_y]
    high_x_low_y = tmp[(tmp["x"] > q95_x) & (tmp["y"] <= tmp["y"].median())]
    return (
        f"Dispersión '{x_col}' vs '{y_col}' ({len(tmp)} registros). "
        f"Correlación de Pearson: {_fmt_number(corr, 2)}. "
        f"Mediana '{x_col}': {_fmt_number(tmp['x'].median())} (máx {_fmt_number(tmp['x'].max())}); "
        f"Mediana '{y_col}': {_fmt_number(tmp['y'].median())} (máx {_fmt_number(tmp['y'].max())}). "
        f"Casos atípicos: {len(high_y)} pedidos de alto volumen ('{y_col}' > {_fmt_number(q95_y)}) "
        f"y {len(high_x_low_y)} pedidos de alto monto con baja cantidad ('{x_col}' > {_fmt_number(q95_x)})."
    )


def _summarize_chart_data(df: pd.DataFrame, chart: Dict[str, Any]) -> str:
    enc = chart.get("encoding", {})
    x = enc.get("x", {}).get("field")
    y = enc.get("y", {}).get("field")
    val_col = y or enc.get("value", {}).get("field")
    chart_type = chart.get("type", "generic")

    try:
        if chart_type == "treemap":
            cat_field = enc.get("category", {}).get("field", x)
            sub_field = enc.get("sub", {}).get("field")
            if cat_field and cat_field in df.columns:
                return _summarize_treemap(df, cat_field, sub_field, val_col)

        elif chart_type in ["bar", "pie"]:
            cat_field = enc.get("category", {}).get("field", x)
            if cat_field and cat_field in df.columns:
                if val_col and val_col in df.columns:
                    return _summarize_categorical_distribution(
                        df[cat_field], df[val_col], value_label=val_col
                    )
                return _summarize_categorical_distribution(
                    df[cat_field], value_label="frecuencia"
                )

        elif chart_type == "line" and x:
            return _summarize_line_series(df, x, val_col)

        elif chart_type == "histogram" and x and x in df.columns:
            return _summarize_numeric_distribution(df[x], x)

        elif chart_type == "heatmap_pivot":
            return _summarize_heatmap_pivot(df, x, y, enc.get("value", {}).get("field") or val_col)

        elif chart_type == "calendar":
            date_field = enc.get("date", {}).get("field") or x
            return _summarize_calendar(df, date_field, enc.get("value", {}).get("field") or val_col)

        elif chart_type == "scatter":
            return _summarize_scatter(df, x, y)

    except Exception:
        pass

    return "Datos del gráfico no extraíbles."


# ==========================================
# 6. CEREBRO IA (Consultor Senior - Párrafos)
# ==========================================
def generate_chart_story(
    df: pd.DataFrame,
    chart: Dict[str, Any],
    full_spec: Optional[Dict[str, Any]] = None,
) -> str:
    global_context = (
        get_dataset_fingerprint(df, full_spec) if full_spec else "Sin contexto global."
    )
    local_data = _summarize_chart_data(df, chart)
    title = chart.get("title", "Gráfico")

    system_prompt = (
        "Actúa como un Consultor de Negocios Senior escribiendo un reporte ejecutivo.\n"
        "Recibirás contexto global y los datos específicos de UN gráfico calculados en Python.\n"
        "TU OBJETIVO: Escribir un análisis breve e interpretativo (máx 75 palabras) "
        "centrado PRINCIPALMENTE en los datos específicos de este gráfico.\n"
        "REGLAS CRÍTICAS:\n"
        "1. Escribe un ÚNICO párrafo fluido. NO uses listas ni viñetas.\n"
        "2. NO uses títulos, encabezados ni asteriscos Markdown.\n"
        "3. Usa etiquetas HTML <b> solo para resaltar la cifra más importante.\n"
        "4. Usa únicamente cifras textuales entregadas (no hagas sumas mentales nuevas ni "
        "confundas el ticket promedio por registro con el promedio diario, ni la variación "
        "acumulada del periodo con una tasa mensual)."
    )

    user_msg = (
        f"--- CONTEXTO GLOBAL (solo referencia) ---\n{global_context}\n\n"
        f"--- DATOS ESPECÍFICOS DEL GRÁFICO A ANALIZAR ---\n"
        f"Título: {title}\n"
        f"Datos extraídos: {local_data}\n\n"
        "Redacta el análisis enfocado en este gráfico:"
    )

    return _query_groq(user_msg, system_prompt, max_tokens=1024)


# ==========================================
# 7. CONCLUSIÓN FINAL (Calculada + IA)
# ==========================================
def generate_executive_conclusion(df: pd.DataFrame, spec: Dict[str, Any]) -> str:
    schema = spec.get("schema", {})
    date_col = schema.get("primary_date")
    metric_col = schema.get("primary_metric")
    trend_text = ""

    if date_col and date_col in df.columns and metric_col and metric_col in df.columns:
        try:
            df_t = df[[date_col, metric_col]].copy()
            df_t[date_col] = pd.to_datetime(df_t[date_col], errors="coerce")
            df_t = df_t.dropna(subset=[date_col]).sort_values(date_col)

            if not df_t.empty:
                df_t[metric_col] = _safe_numeric(df_t[metric_col])
                df_t = df_t.dropna(subset=[metric_col]).set_index(date_col)
                monthly = _resample_monthly_sum(df_t[metric_col])
                monthly = monthly[monthly > 0]

                if len(monthly) >= 2:
                    v_start = monthly.iloc[0]
                    v_end = monthly.iloc[-1]
                    growth = ((v_end - v_start) / v_start) * 100
                    trend_text = (
                        f"La facturación acumulada varió un {_fmt_number(growth, 1)}% "
                        f"entre el primer mes ({_fmt_number(v_start)}) y el último ({_fmt_number(v_end)})."
                    )
        except Exception:
            pass

    top_driver_text = ""
    try:
        cat_col = next((c for c in df.columns if "cat" in c.lower()), None)
        city_col = next((c for c in df.columns if "ciudad" in c.lower() or "city" in c.lower()), None)

        parts: List[str] = []
        if cat_col:
            if metric_col and metric_col in df.columns:
                g_cat = _safe_numeric(df[metric_col]).groupby(df[cat_col]).sum().sort_values(ascending=False)
                top_cat = g_cat.index[0]
                pct_cat = (g_cat.iloc[0] / g_cat.sum() * 100) if g_cat.sum() else 0
                parts.append(f"la categoría líder por monto es '{top_cat}' ({_fmt_number(pct_cat, 1)}%)")
            else:
                parts.append(f"la categoría líder es '{df[cat_col].value_counts().idxmax()}'")

        if city_col:
            if metric_col and metric_col in df.columns:
                g_city = _safe_numeric(df[metric_col]).groupby(df[city_col]).sum().sort_values(ascending=False)
                top_city = g_city.index[0]
                pct_city = (g_city.iloc[0] / g_city.sum() * 100) if g_city.sum() else 0
                parts.append(f"la mayor facturación se concentra en '{top_city}' ({_fmt_number(pct_city, 1)}%)")
            else:
                parts.append(f"la mayor concentración está en '{df[city_col].value_counts().idxmax()}'")

        if parts:
            top_driver_text = "Se destaca que " + " y ".join(parts) + "."
    except Exception:
        pass

    context = (
        f"Contexto real de los datos: {trend_text} {top_driver_text} "
        f"El dataset tiene {len(df)} registros limpios."
    )

    prompt = (
        "Actúa como un Estratega de Negocios. Escribe una conclusión final compacta (máx 75 palabras).\n"
        "REGLAS:\n"
        "1. NO uses títulos, ni 'Conclusión:', ni asteriscos. Texto fluido 100%.\n"
        "2. Empieza directo con una frase clara sobre el desempeño general.\n"
        "3. Menciona qué categoría y ciudad sostienen el negocio usando los datos entregados.\n"
        "4. Cierra con una recomendación concreta de una sola frase."
    )

    return _query_groq(context, prompt, max_tokens=1024)