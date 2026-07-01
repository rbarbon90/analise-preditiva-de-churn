from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PREDICTIONS_PATH = PROJECT_ROOT / "data" / "processed" / "customer_risk_scores.csv"

PRIORITY_ORDER = ["Alta", "Média", "Baixa"]
PRIORITY_COLORS = {
    "Alta": "#B42318",
    "Média": "#B7791F",
    "Baixa": "#027A48",
}
CHART_BLUE = "#1D4ED8"
TEXT = "#101828"
MUTED = "#667085"
BORDER = "#D0D5DD"
SURFACE = "#FFFFFF"


def normalize_text(value: object) -> str:
    text = str(value)
    replacements = {
        "MÃƒÂ©dio": "Médio",
        "MÃ©dio": "Médio",
        "MÃƒÆ’Ã‚Â©dio": "Médio",
        "reativaÃƒÂ§ÃƒÂ£o": "reativação",
        "reativaÃ§Ã£o": "reativação",
        "reativaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o": "reativação",
        "ReforÃƒÂ§ar": "Reforçar",
        "ReforÃ§ar": "Reforçar",
        "ReforÃƒÆ’Ã‚Â§ar": "Reforçar",
        "rÃƒÂ©gua": "régua",
        "rÃ©gua": "régua",
        "rÃƒÆ’Ã‚Â©gua": "régua",
        "comunicaÃƒÂ§ÃƒÂ£o": "comunicação",
        "comunicaÃ§Ã£o": "comunicação",
        "comunicaÃƒÆ’Ã‚Â§ÃƒÆ’Ã‚Â£o": "comunicação",
        "padrÃƒÂ£o": "padrão",
        "padrÃ£o": "padrão",
        "padrÃƒÆ’Ã‚Â£o": "padrão",
        "ArÃ¡bia Saudita": "Arábia Saudita",
        "BÃ©lgica": "Bélgica",
        "RepÃºblica Tcheca": "República Tcheca",
        "SuÃ©cia": "Suécia",
        "SuÃ­ça": "Suíça",
        "LÃ­bano": "Líbano",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def priority_label(value: object) -> str:
    normalized = normalize_text(value)
    return {"Alto": "Alta", "Médio": "Média", "Baixo": "Baixa"}.get(normalized, normalized)


def short_action(value: object) -> str:
    action = normalize_text(value)
    if "consultivo" in action:
        return "Contato consultivo"
    if "reativação" in action:
        return "Reativação com incentivo"
    if "segmentada" in action:
        return "Relacionamento segmentado"
    return "Régua padrão"


def currency(value: float) -> str:
    return f"£ {value:,.0f}".replace(",", ".")


def integer(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def percent(value: float) -> str:
    return f"{value:.1%}".replace(".", ",")


def safe_ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0


def safe_median(data: pd.Series) -> str:
    if data.empty or pd.isna(data.median()):
        return "0"
    return integer(data.median())


def load_predictions() -> pd.DataFrame:
    if not PREDICTIONS_PATH.exists():
        return pd.DataFrame()

    data = pd.read_csv(PREDICTIONS_PATH, parse_dates=["snapshot_date", "first_purchase_at", "last_purchase_at"])
    data["priority_score"] = data["risk_score"] * 100
    data["priority"] = data["risk_band"].map(priority_label)
    data["country"] = data["country"].map(normalize_text)
    data["recommended_action"] = data["recommended_action"].map(normalize_text)
    data["action_short"] = data["recommended_action"].map(short_action)
    return data.sort_values(["risk_score", "monetary"], ascending=False).reset_index(drop=True)


PREDICTIONS = load_predictions()


def css() -> str:
    return """
    :root {
        --bg: #f3f5f8;
        --surface: #ffffff;
        --surface-soft: #f8fafc;
        --text: #101828;
        --muted: #667085;
        --border: #d0d5dd;
        --blue: #1d4ed8;
        --navy: #111827;
        --shadow: 0 14px 34px rgba(16, 24, 40, 0.08);
    }
    * { box-sizing: border-box; }
    body {
        margin: 0;
        background: var(--bg);
        color: var(--text);
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    .app-shell {
        min-height: 100vh;
        display: grid;
        grid-template-columns: 304px minmax(0, 1fr);
    }
    .sidebar {
        position: sticky;
        top: 0;
        height: 100vh;
        padding: 28px 24px;
        background: #111827;
        color: white;
        overflow-y: auto;
    }
    .brand-kicker {
        color: #93c5fd;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: .11em;
        text-transform: uppercase;
        margin-bottom: 8px;
    }
    .brand-title {
        font-size: 24px;
        line-height: 1.08;
        font-weight: 850;
        margin: 0 0 10px;
    }
    .brand-copy {
        color: #cbd5e1;
        font-size: 13px;
        line-height: 1.52;
        margin: 0 0 24px;
    }
    .filter-group { margin-bottom: 18px; }
    .filter-label {
        display: block;
        color: #e5e7eb;
        font-size: 12px;
        font-weight: 750;
        margin-bottom: 8px;
    }
    .filter-help {
        color: #94a3b8;
        font-size: 12px;
        line-height: 1.45;
        border-top: 1px solid rgba(255,255,255,.14);
        padding-top: 18px;
        margin-top: 24px;
    }
    .Select-control,
    .Select-menu-outer,
    .dash-dropdown .Select-control {
        border-color: rgba(255,255,255,.18) !important;
        background: #1f2937 !important;
        color: white !important;
    }
    .Select-value-label,
    .Select-placeholder,
    .Select-input,
    .Select-input input { color: white !important; }
    .Select-menu-outer { background: #1f2937 !important; }
    .VirtualizedSelectOption { background: #1f2937; color: white; }
    .VirtualizedSelectFocusedOption { background: #374151; color: white; }
    .dash-input {
        width: 100%;
        min-height: 38px;
        border: 1px solid rgba(255,255,255,.18);
        border-radius: 6px;
        background: #1f2937;
        color: white;
        padding: 0 10px;
        font-size: 14px;
    }
    .rc-slider-track { background-color: #60a5fa; }
    .rc-slider-handle {
        border-color: #60a5fa;
        background-color: #ffffff;
    }
    .rc-slider-mark-text { color: #cbd5e1; }
    .content {
        min-width: 0;
        padding: 30px 34px 46px;
    }
    .hero {
        display: flex;
        justify-content: space-between;
        gap: 24px;
        align-items: flex-start;
        margin-bottom: 24px;
    }
    .eyebrow {
        color: var(--blue);
        font-size: 12px;
        font-weight: 850;
        text-transform: uppercase;
        letter-spacing: .09em;
        margin-bottom: 8px;
    }
    h1 {
        font-size: 38px;
        line-height: 1.04;
        letter-spacing: 0;
        margin: 0;
    }
    .subtitle {
        color: var(--muted);
        margin-top: 10px;
        max-width: 820px;
        font-size: 15px;
        line-height: 1.5;
    }
    .date-pill {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 999px;
        padding: 10px 14px;
        color: #344054;
        font-size: 13px;
        white-space: nowrap;
        box-shadow: 0 1px 2px rgba(16, 24, 40, .04);
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 16px;
    }
    .kpi-card,
    .panel,
    .segment-card,
    .insight-card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        box-shadow: 0 1px 2px rgba(16, 24, 40, .04);
    }
    .kpi-card { padding: 18px; min-height: 128px; }
    .kpi-label {
        color: var(--muted);
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: .07em;
        font-weight: 850;
    }
    .kpi-value {
        color: var(--text);
        font-size: 30px;
        line-height: 1;
        font-weight: 850;
        margin-top: 13px;
    }
    .kpi-note {
        color: var(--muted);
        font-size: 13px;
        line-height: 1.35;
        margin-top: 10px;
    }
    .insight-card {
        padding: 20px 22px;
        margin-bottom: 16px;
        border-color: #b2ccff;
        background: linear-gradient(135deg, #ffffff 0%, #eef4ff 100%);
    }
    .insight-label {
        color: var(--blue);
        font-size: 11px;
        font-weight: 850;
        letter-spacing: .08em;
        text-transform: uppercase;
        margin-bottom: 8px;
    }
    .insight-title {
        font-size: 18px;
        font-weight: 850;
        margin-bottom: 7px;
    }
    .insight-copy {
        color: #344054;
        font-size: 14px;
        line-height: 1.55;
        max-width: 1020px;
    }
    .segment-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 24px;
    }
    .segment-card {
        padding: 16px;
        min-height: 132px;
    }
    .segment-title {
        font-size: 13px;
        font-weight: 850;
        margin-bottom: 8px;
    }
    .segment-number {
        font-size: 26px;
        font-weight: 850;
        margin-bottom: 7px;
    }
    .segment-copy {
        color: var(--muted);
        font-size: 13px;
        line-height: 1.42;
    }
    .section-head {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        gap: 18px;
        margin: 10px 0 12px;
    }
    .section-title {
        font-size: 22px;
        line-height: 1.2;
        font-weight: 850;
        margin: 0;
    }
    .section-copy {
        color: var(--muted);
        font-size: 14px;
        margin-top: 5px;
    }
    .chart-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px;
        margin-bottom: 24px;
    }
    .panel { padding: 10px; min-width: 0; }
    .table-panel {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 1px 2px rgba(16, 24, 40, .04);
    }
    .empty-state {
        background: var(--surface);
        border: 1px dashed var(--border);
        border-radius: 12px;
        padding: 30px;
        color: var(--muted);
        font-size: 15px;
    }
    @media (max-width: 1180px) {
        .app-shell { grid-template-columns: 1fr; }
        .sidebar {
            position: relative;
            height: auto;
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px 18px;
        }
        .brand, .filter-help { grid-column: 1 / -1; }
        .content { padding: 24px 20px 40px; }
        .kpi-grid, .chart-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 760px) {
        .hero, .section-head { flex-direction: column; align-items: flex-start; }
        .kpi-grid, .segment-grid, .chart-grid, .sidebar { grid-template-columns: 1fr; }
        h1 { font-size: 30px; }
    }
    """


def chart_layout(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family="Inter, Arial, sans-serif", color=TEXT, size=12),
        title=dict(font=dict(size=16, color=TEXT), x=0.02, xanchor="left"),
        margin=dict(l=42, r=28, t=58, b=42),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor="#EEF2F7", linecolor=BORDER, tickfont=dict(color=MUTED), title_font=dict(color=MUTED))
    fig.update_yaxes(gridcolor="#EEF2F7", linecolor=BORDER, tickfont=dict(color=MUTED), title_font=dict(color=MUTED))
    return fig


def filter_predictions(priority: list[str], country: str, min_recency: int, min_revenue: int) -> pd.DataFrame:
    if PREDICTIONS.empty:
        return PREDICTIONS.copy()

    selected_priority = priority or PRIORITY_ORDER
    country_mask = True if country == "Todos" else PREDICTIONS["country"].eq(country)
    return PREDICTIONS[
        PREDICTIONS["priority"].isin(selected_priority)
        & country_mask
        & (PREDICTIONS["recency_days"] >= min_recency)
        & (PREDICTIONS["monetary"] >= min_revenue)
    ].copy()


def priority_summary(data: pd.DataFrame) -> pd.DataFrame:
    summary = (
        data.groupby("priority", as_index=False)
        .agg(clientes=("customer_id", "nunique"), receita=("monetary", "sum"))
        .assign(priority=lambda frame: pd.Categorical(frame["priority"], categories=PRIORITY_ORDER, ordered=True))
        .sort_values("priority")
    )
    summary["priority"] = summary["priority"].astype(str)
    return summary


def action_summary(data: pd.DataFrame) -> pd.DataFrame:
    return (
        data.groupby("action_short", as_index=False)
        .agg(clientes=("customer_id", "nunique"), receita=("monetary", "sum"))
        .sort_values("receita", ascending=False)
    )


def kpi_card(label: str, value: str, note: str) -> html.Div:
    return html.Div(
        [html.Div(label, className="kpi-label"), html.Div(value, className="kpi-value"), html.Div(note, className="kpi-note")],
        className="kpi-card",
    )


def segment_card(title: str, number: str, copy: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(title, className="segment-title", style={"color": color}),
            html.Div(number, className="segment-number"),
            html.Div(copy, className="segment-copy"),
        ],
        className="segment-card",
    )


def build_priority_figures(data: pd.DataFrame) -> tuple[go.Figure, go.Figure]:
    summary = priority_summary(data)
    clients_fig = px.bar(
        summary,
        x="priority",
        y="clientes",
        color="priority",
        text=summary["clientes"].map(integer),
        title="Clientes por prioridade",
        labels={"priority": "", "clientes": "Clientes"},
        color_discrete_map=PRIORITY_COLORS,
        category_orders={"priority": PRIORITY_ORDER},
    )
    clients_fig.update_traces(textposition="outside", cliponaxis=False, marker_line_width=0)

    revenue_fig = px.bar(
        summary,
        x="priority",
        y="receita",
        color="priority",
        text=summary["receita"].map(currency),
        title="Receita histórica por prioridade",
        labels={"priority": "", "receita": "Receita histórica"},
        color_discrete_map=PRIORITY_COLORS,
        category_orders={"priority": PRIORITY_ORDER},
    )
    revenue_fig.update_traces(textposition="outside", cliponaxis=False, marker_line_width=0)
    return chart_layout(clients_fig), chart_layout(revenue_fig)


def build_action_figures(data: pd.DataFrame) -> tuple[go.Figure, go.Figure]:
    actions = action_summary(data).sort_values("receita")
    action_fig = px.bar(
        actions,
        x="receita",
        y="action_short",
        orientation="h",
        text=actions["receita"].map(currency),
        title="Receita por ação recomendada",
        labels={"receita": "Receita histórica", "action_short": ""},
        color_discrete_sequence=[CHART_BLUE],
    )
    action_fig.update_traces(textposition="outside", cliponaxis=False, marker_line_width=0)

    countries = (
        data.groupby("country", as_index=False)
        .agg(clientes=("customer_id", "nunique"), receita=("monetary", "sum"))
        .sort_values("receita", ascending=False)
        .head(8)
        .sort_values("receita")
    )
    country_fig = px.bar(
        countries,
        x="receita",
        y="country",
        orientation="h",
        text=countries["receita"].map(currency),
        title="Mercados com maior exposição",
        labels={"receita": "Receita histórica", "country": ""},
        color_discrete_sequence=["#475467"],
    )
    country_fig.update_traces(textposition="outside", cliponaxis=False, marker_line_width=0)
    return chart_layout(action_fig, 390), chart_layout(country_fig, 390)


def build_table(data: pd.DataFrame) -> list[dict[str, Any]]:
    table = data[
        [
            "customer_id",
            "priority",
            "priority_score",
            "recency_days",
            "frequency",
            "monetary",
            "avg_ticket",
            "country",
            "recommended_action",
        ]
    ].copy()
    table["priority_score"] = table["priority_score"].map(lambda value: f"{value:.1f}%".replace(".", ","))
    table["recency_days"] = table["recency_days"].map(integer)
    table["frequency"] = table["frequency"].map(integer)
    table["monetary"] = table["monetary"].map(currency)
    table["avg_ticket"] = table["avg_ticket"].map(currency)
    table = table.rename(
        columns={
            "customer_id": "Cliente",
            "priority": "Prioridade",
            "priority_score": "Score (%)",
            "recency_days": "Dias sem compra",
            "frequency": "Pedidos",
            "monetary": "Receita histórica",
            "avg_ticket": "Ticket médio",
            "country": "País",
            "recommended_action": "Ação recomendada",
        }
    )
    return table.to_dict("records")


def build_dashboard(data: pd.DataFrame, campaign_percent: int) -> html.Div:
    if data.empty:
        return html.Div("Nenhum cliente encontrado para os filtros selecionados.", className="empty-state")

    selected_n = min(len(data), max(1, int(len(data) * campaign_percent / 100)))
    campaign = data.head(selected_n)
    high = data[data["priority"] == "Alta"]
    medium = data[data["priority"] == "Média"]
    low = data[data["priority"] == "Baixa"]
    campaign_actions = action_summary(campaign)
    main_action = campaign_actions.iloc[0]["action_short"]
    top_country = campaign.groupby("country")["monetary"].sum().sort_values(ascending=False).index[0]
    clients_fig, revenue_fig = build_priority_figures(data)
    action_fig, country_fig = build_action_figures(data)

    return html.Div(
        [
            html.Div(
                [
                    kpi_card("Carteira filtrada", integer(len(data)), f"{integer(len(PREDICTIONS))} clientes na base"),
                    kpi_card("Prioridade alta", integer(len(high)), f"{percent(safe_ratio(len(high), len(data)))} da carteira"),
                    kpi_card("Receita em risco", currency(high["monetary"].sum()), "histórico em prioridade alta"),
                    kpi_card("Público sugerido", integer(len(campaign)), f"top {campaign_percent}% por prioridade"),
                ],
                className="kpi-grid",
            ),
            html.Div(
                [
                    html.Div("Resumo executivo", className="insight-label"),
                    html.Div(
                        f"Começar por {integer(len(campaign))} clientes com maior prioridade comercial",
                        className="insight-title",
                    ),
                    html.Div(
                        [
                            "Esse público concentra ",
                            html.Strong(currency(campaign["monetary"].sum())),
                            " em receita histórica. A principal frente de atuação é ",
                            html.Strong(main_action),
                            ", com maior exposição em ",
                            html.Strong(top_country),
                            ". A fila final já está ordenada para acionamento.",
                        ],
                        className="insight-copy",
                    ),
                ],
                className="insight-card",
            ),
            html.Div(
                [
                    segment_card(
                        "Alta prioridade",
                        integer(len(high)),
                        f"Mediana de {safe_median(high['recency_days'])} dias sem compra. Público para ação imediata.",
                        PRIORITY_COLORS["Alta"],
                    ),
                    segment_card(
                        "Prioridade média",
                        integer(len(medium)),
                        f"Mediana de {safe_median(medium['recency_days'])} dias sem compra. Público para prevenção.",
                        PRIORITY_COLORS["Média"],
                    ),
                    segment_card(
                        "Prioridade baixa",
                        integer(len(low)),
                        f"Mediana de {safe_median(low['recency_days'])} dias sem compra. Manter comunicação regular.",
                        PRIORITY_COLORS["Baixa"],
                    ),
                ],
                className="segment-grid",
            ),
            section_header(
                "Exposição da carteira",
                "Volume de clientes e receita histórica agrupados por prioridade comercial.",
            ),
            html.Div(
                [
                    html.Div(dcc.Graph(figure=clients_fig, config={"displayModeBar": False}), className="panel"),
                    html.Div(dcc.Graph(figure=revenue_fig, config={"displayModeBar": False}), className="panel"),
                ],
                className="chart-grid",
            ),
            section_header(
                "Plano comercial",
                "Distribuição sugerida de esforço para a próxima campanha de retenção.",
            ),
            html.Div(
                [
                    html.Div(dcc.Graph(figure=action_fig, config={"displayModeBar": False}), className="panel"),
                    html.Div(dcc.Graph(figure=country_fig, config={"displayModeBar": False}), className="panel"),
                ],
                className="chart-grid",
            ),
            section_header("Fila de acionamento", "Lista priorizada para orientar a operação comercial."),
            html.Div(
                dash_table.DataTable(
                    data=build_table(campaign),
                    columns=[
                        {"name": "Cliente", "id": "Cliente"},
                        {"name": "Prioridade", "id": "Prioridade"},
                        {"name": "Score (%)", "id": "Score (%)"},
                        {"name": "Dias sem compra", "id": "Dias sem compra"},
                        {"name": "Pedidos", "id": "Pedidos"},
                        {"name": "Receita histórica", "id": "Receita histórica"},
                        {"name": "Ticket médio", "id": "Ticket médio"},
                        {"name": "País", "id": "País"},
                        {"name": "Ação recomendada", "id": "Ação recomendada"},
                    ],
                    page_size=12,
                    sort_action="native",
                    filter_action="native",
                    style_table={"overflowX": "auto"},
                    style_header={
                        "backgroundColor": "#F8FAFC",
                        "color": TEXT,
                        "fontWeight": "700",
                        "borderBottom": f"1px solid {BORDER}",
                    },
                    style_cell={
                        "fontFamily": "Inter, Arial, sans-serif",
                        "fontSize": 13,
                        "padding": "12px 14px",
                        "border": "none",
                        "borderBottom": "1px solid #EAECF0",
                        "textAlign": "left",
                        "whiteSpace": "normal",
                        "height": "auto",
                    },
                    style_data_conditional=[
                        {"if": {"filter_query": "{Prioridade} = Alta"}, "color": PRIORITY_COLORS["Alta"], "fontWeight": "700"},
                        {"if": {"filter_query": "{Prioridade} = Média"}, "color": PRIORITY_COLORS["Média"], "fontWeight": "700"},
                        {"if": {"filter_query": "{Prioridade} = Baixa"}, "color": PRIORITY_COLORS["Baixa"], "fontWeight": "700"},
                    ],
                ),
                className="table-panel",
            ),
        ]
    )


def section_header(title: str, copy: str) -> html.Div:
    return html.Div(
        [
            html.Div([html.H2(title, className="section-title"), html.Div(copy, className="section-copy")]),
        ],
        className="section-head",
    )


def sidebar() -> html.Aside:
    countries = ["Todos"] + sorted(PREDICTIONS["country"].dropna().unique().tolist()) if not PREDICTIONS.empty else ["Todos"]
    return html.Aside(
        [
            html.Div(
                [
                    html.Div("Churn analytics", className="brand-kicker"),
                    html.H2("Painel de retenção", className="brand-title"),
                    html.P(
                        "Simule recortes da carteira e defina o público prioritário para ações comerciais.",
                        className="brand-copy",
                    ),
                ],
                className="brand",
            ),
            html.Div(
                [
                    html.Label("Prioridade", className="filter-label"),
                    dcc.Dropdown(
                        id="priority-filter",
                        options=[{"label": item, "value": item} for item in PRIORITY_ORDER],
                        value=PRIORITY_ORDER,
                        multi=True,
                        clearable=False,
                        className="dash-dropdown",
                    ),
                ],
                className="filter-group",
            ),
            html.Div(
                [
                    html.Label("País", className="filter-label"),
                    dcc.Dropdown(
                        id="country-filter",
                        options=[{"label": item, "value": item} for item in countries],
                        value="Todos",
                        clearable=False,
                        className="dash-dropdown",
                    ),
                ],
                className="filter-group",
            ),
            html.Div(
                [
                    html.Label("Dias mínimos sem compra", className="filter-label"),
                    dcc.Input(id="recency-filter", type="number", value=0, min=0, step=15, className="dash-input"),
                ],
                className="filter-group",
            ),
            html.Div(
                [
                    html.Label("Receita histórica mínima", className="filter-label"),
                    dcc.Input(id="revenue-filter", type="number", value=0, min=0, step=100, className="dash-input"),
                ],
                className="filter-group",
            ),
            html.Div(
                [
                    html.Label("Tamanho da campanha", className="filter-label"),
                    dcc.Slider(
                        id="campaign-filter",
                        min=5,
                        max=50,
                        step=5,
                        value=20,
                        marks={5: "5%", 20: "20%", 35: "35%", 50: "50%"},
                        tooltip={"placement": "bottom", "always_visible": False},
                    ),
                ],
                className="filter-group",
            ),
            html.Div(
                "Este painel exibe decisões de negócio. Métricas técnicas do modelo ficam nos notebooks e relatórios.",
                className="filter-help",
            ),
        ],
        className="sidebar",
    )


def header() -> html.Div:
    if PREDICTIONS.empty:
        snapshot = "base não encontrada"
    else:
        snapshot = str(PREDICTIONS["snapshot_date"].max().date())
    return html.Div(
        [
            html.Div(
                [
                    html.Div("Painel executivo de retenção", className="eyebrow"),
                    html.H1("Retenção de Clientes"),
                    html.Div(
                        "Priorização de clientes com maior risco comercial para orientar campanhas de reativação, "
                        "relacionamento e proteção de receita histórica.",
                        className="subtitle",
                    ),
                ]
            ),
            html.Div(f"Carteira avaliada em {snapshot}", className="date-pill"),
        ],
        className="hero",
    )


app = Dash(__name__, title="Retenção de Clientes")
server = app.server

app.index_string = f"""
<!DOCTYPE html>
<html>
    <head>
        {{%metas%}}
        <title>{{%title%}}</title>
        {{%favicon%}}
        {{%css%}}
        <style>{css()}</style>
    </head>
    <body>
        {{%app_entry%}}
        <footer>
            {{%config%}}
            {{%scripts%}}
            {{%renderer%}}
        </footer>
    </body>
</html>
"""

app.layout = html.Div(
    [
        sidebar(),
        html.Main([header(), html.Div(id="dashboard-content")], className="content"),
    ],
    className="app-shell",
)


@app.callback(
    Output("dashboard-content", "children"),
    Input("priority-filter", "value"),
    Input("country-filter", "value"),
    Input("recency-filter", "value"),
    Input("revenue-filter", "value"),
    Input("campaign-filter", "value"),
)
def update_dashboard(
    priority: list[str] | None,
    country: str | None,
    min_recency: int | None,
    min_revenue: int | None,
    campaign_percent: int | None,
) -> html.Div:
    if PREDICTIONS.empty:
        return html.Div(
            [
                html.Div("Base de clientes priorizados não encontrada.", className="insight-title"),
                html.Div("Execute poetry run train-model para gerar os artefatos do painel.", className="insight-copy"),
            ],
            className="empty-state",
        )

    filtered = filter_predictions(
        priority or PRIORITY_ORDER,
        country or "Todos",
        int(min_recency or 0),
        int(min_revenue or 0),
    )
    return build_dashboard(filtered, int(campaign_percent or 20))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8501, debug=False)
