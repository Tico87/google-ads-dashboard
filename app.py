import dash
from dash import dcc, html, Input, Output, dash_table
from dash.dash_table.Format import Format, Scheme, Symbol
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data.fetch_data import _fetch, fetch_keywords, fetch_ads, get_client

CUSTOMER_ID = "5047091660"

COLORS = {
    "custo":        {"bg": "linear-gradient(135deg,#f7971e,#ffd200)", "icon": "💰", "text": "#7a4f00"},
    "impressoes":   {"bg": "linear-gradient(135deg,#6a11cb,#2575fc)", "icon": "👁️", "text": "#fff"},
    "cliques":      {"bg": "linear-gradient(135deg,#11998e,#38ef7d)", "icon": "🖱️", "text": "#003d2e"},
    "ctr":          {"bg": "linear-gradient(135deg,#fc5c7d,#6a82fb)", "icon": "📊", "text": "#fff"},
    "cpc":          {"bg": "linear-gradient(135deg,#f7971e,#ffd200)", "icon": "💵", "text": "#7a4f00"},
    "cpm":          {"bg": "linear-gradient(135deg,#43cea2,#185a9d)", "icon": "📢", "text": "#fff"},
    "conversoes":   {"bg": "linear-gradient(135deg,#11998e,#38ef7d)", "icon": "🎯", "text": "#003d2e"},
    "valor_conv":   {"bg": "linear-gradient(135deg,#f953c6,#b91d73)", "icon": "💎", "text": "#fff"},
    "taxa_conv":    {"bg": "linear-gradient(135deg,#fc5c7d,#6a82fb)", "icon": "📈", "text": "#fff"},
    "all_conv":     {"bg": "linear-gradient(135deg,#43cea2,#185a9d)", "icon": "✅", "text": "#fff"},
    "all_valor":    {"bg": "linear-gradient(135deg,#f953c6,#b91d73)", "icon": "🏆", "text": "#fff"},
    "roas":         {"bg": "linear-gradient(135deg,#6a11cb,#2575fc)", "icon": "🚀", "text": "#fff"},
}

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Google Ads Dashboard"
server = app.server  # necessário para o gunicorn

app.index_string = """
<!DOCTYPE html>
<html>
<head>
  {%metas%}
  <title>{%title%}</title>
  {%favicon%}
  {%css%}
  <style>
    body { background: #f3f4f6; font-family: 'Segoe UI', sans-serif; color: #111; }
    .kpi-card {
      background: #fff;
      border: 1px solid #e5e7eb;
      border-radius: 12px;
      padding: 18px 20px;
      margin-bottom: 14px;
      position: relative;
      transition: box-shadow 0.2s;
    }
    .kpi-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,0.08); }
    .kpi-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .kpi-icon { font-size: 1.1rem; color: #9ca3af; }
    .kpi-title { font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; color: #6b7280; }
    .kpi-value { font-size: 1.6rem; font-weight: 700; color: #111827; margin-bottom: 6px; line-height: 1.2; }
    .kpi-delta-pos { color: #16a34a; font-size: 0.8rem; font-weight: 600; }
    .kpi-delta-neg { color: #dc2626; font-size: 0.8rem; font-weight: 600; }
    .kpi-prev { font-size: 0.8rem; color: #6b7280; }
    .navbar-custom {
      background: #fff;
      border-bottom: 1px solid #e5e7eb;
      padding: 16px 32px;
      margin-bottom: 24px;
    }
    .section-title {
      color: #6b7280;
      font-size: 0.7rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 2px;
      margin: 24px 0 10px;
      border-left: 3px solid #6b7280;
      padding-left: 10px;
    }
    .graph-card {
      background: #fff;
      border: 1px solid #e5e7eb;
      border-radius: 12px;
      padding: 8px;
      margin-bottom: 16px;
    }
    .period-btn {
      padding: 6px 14px;
      border: 1px solid #e5e7eb;
      border-radius: 8px;
      background: #fff;
      color: #374151;
      font-size: 0.82rem;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.15s;
      white-space: nowrap;
    }
    .period-btn:hover { border-color: #6b7280; color: #111; }
    .period-btn.active { background: #111827; color: #fff; border-color: #111827; font-weight: 600; }
  </style>
</head>
<body>{%app_entry%}<footer>{%config%}{%scripts%}{%renderer%}</footer></body>
</html>
"""

app.layout = html.Div([
    html.Div([
        dbc.Row([
            dbc.Col([
                html.Div("📊", style={"fontSize": "2rem", "display": "inline", "marginRight": "12px"}),
                html.Span("Google Ads Dashboard", style={"fontSize": "1.3rem", "fontWeight": "700", "color": "#111"}),
                html.Br(),
                html.Span("Pharmes Juiz de Fora", style={"fontSize": "0.82rem", "color": "#6b7280"}),
            ], width=6),
            dbc.Col([
                html.Div([
                    html.Button("Hoje",          id="btn-1",  n_clicks=0, className="period-btn"),
                    html.Button("7 dias",        id="btn-7",  n_clicks=0, className="period-btn"),
                    html.Button("30 dias",       id="btn-30", n_clicks=0, className="period-btn active"),
                    html.Button("90 dias",       id="btn-90", n_clicks=0, className="period-btn"),
                    html.Button("Personalizado", id="btn-0",  n_clicks=0, className="period-btn"),
                    dcc.Store(id="filtro-periodo", data=30),
                ], style={"display": "flex", "gap": "6px", "flexWrap": "wrap"}),
            ], width=6, className="d-flex align-items-center justify-content-end"),
            dbc.Col([
                dcc.DatePickerRange(
                    id="date-picker",
                    display_format="DD/MM/YYYY",
                    start_date_placeholder_text="Início",
                    end_date_placeholder_text="Fim",
                    style={"display": "none"},
                ),
            ], width=3, className="d-flex align-items-center"),
        ], align="center"),
    ], className="navbar-custom"),

    dbc.Container([
        dbc.Row([
            dbc.Col(dcc.Dropdown(
                id="filtro-campanha",
                multi=True,
                placeholder="🔍  Filtrar por campanha...",
                style={"background": "#1a1a2e"},
            ), width=12),
        ], className="mb-3"),

        html.Div("Investimento & Alcance", className="section-title"),
        dbc.Row(id="kpi-row-1"),

        html.Div("Eficiência", className="section-title"),
        dbc.Row(id="kpi-row-2"),

        html.Div("Conversões & Retorno", className="section-title"),
        dbc.Row(id="kpi-row-3"),

        html.Div("Evolução Diária", className="section-title"),
        dbc.Row([
            dbc.Col(html.Div(dcc.Graph(id="grafico-custo-conversoes"), className="graph-card"), width=6),
            dbc.Col(html.Div(dcc.Graph(id="grafico-ctr-cpc"),          className="graph-card"), width=6),
        ]),

        html.Div("Desempenho por Campanha", className="section-title"),
        dbc.Row([
            dbc.Col(html.Div(dcc.Graph(id="grafico-roas-cpa"), className="graph-card"), width=12),
        ]),

        html.Div("Tabela Detalhada", className="section-title"),
        dbc.Row([
            dbc.Col(html.Div(id="tabela-campanhas", className="graph-card",
                             style={"overflowX": "auto", "padding": "12px"}), width=12),
        ]),

        html.Div("Conversões por Anúncio", className="section-title"),
        dbc.Row([
            dbc.Col(html.Div(id="tabela-ads", className="chart-card",
                             style={"overflowX": "auto", "padding": "12px"}), width=12),
        ]),

        html.Div("Resumo das Palavras-Chave de Pesquisa", className="section-title"),
        dbc.Row([
            dbc.Col(html.Div(id="tabela-keywords", className="chart-card",
                             style={"overflowX": "auto", "padding": "12px"}), width=12),
        ]),

        html.Div("Resumo Financeiro", className="section-title"),
        dbc.Row([
            dbc.Col(html.Div(id="tabela-resumo", className="graph-card",
                             style={"overflowX": "auto", "padding": "12px"}), width=12),
        ]),

        dcc.Store(id="dados-store"),
        dcc.Store(id="keywords-store"),
        dcc.Store(id="ads-store"),
    ], fluid=True),
])


def _kpi(titulo, valor, anterior, key, prefixo="", sufixo="", decimais=2):
    icon = COLORS.get(key, {}).get("icon", "📌")
    fmt = f"{{:,.{decimais}f}}"
    return dbc.Col(
        html.Div([
            html.Div([
                html.Span(titulo, className="kpi-title"),
                html.Span(icon,   className="kpi-icon"),
            ], className="kpi-top"),
            html.Div(f"{prefixo}{fmt.format(valor)}{sufixo}", className="kpi-value"),
        ], className="kpi-card"),
        width=3,
    )


@app.callback(
    Output("filtro-periodo", "data"),
    Output("btn-1",  "className"),
    Output("btn-7",  "className"),
    Output("btn-30", "className"),
    Output("btn-90", "className"),
    Output("btn-0",  "className"),
    Input("btn-1",  "n_clicks"),
    Input("btn-7",  "n_clicks"),
    Input("btn-30", "n_clicks"),
    Input("btn-90", "n_clicks"),
    Input("btn-0",  "n_clicks"),
)
def selecionar_periodo(c1, c7, c30, c90, c0):
    from dash import ctx
    triggered = ctx.triggered_id if ctx.triggered_id else "btn-30"
    mapping = {"btn-1": 1, "btn-7": 7, "btn-30": 30, "btn-90": 90, "btn-0": 0}
    periodo = mapping.get(triggered, 30)
    classes = {k: "period-btn" for k in mapping}
    classes[triggered] = "period-btn active"
    return periodo, classes["btn-1"], classes["btn-7"], classes["btn-30"], classes["btn-90"], classes["btn-0"]


@app.callback(
    Output("date-picker", "style"),
    Input("filtro-periodo", "data"),
)
def toggle_date_picker(periodo):
    return {"display": "block"} if periodo == 0 else {"display": "none"}


@app.callback(
    Output("dados-store",     "data"),
    Output("filtro-campanha", "options"),
    Input("filtro-periodo",   "data"),
    Input("date-picker",      "start_date"),
    Input("date-picker",      "end_date"),
)
def carregar_dados(periodo, start_date, end_date):
    from datetime import datetime, timedelta
    try:
        today = datetime.today().date()
        if periodo == 0:
            if not start_date or not end_date:
                return "{}", []
            start = datetime.strptime(start_date[:10], "%Y-%m-%d").date()
            end   = datetime.strptime(end_date[:10],   "%Y-%m-%d").date()
            days  = (end - start).days + 1
        elif periodo == 1:
            start = today
            end   = today
            days  = 1
        else:
            end   = today - timedelta(days=1)
            start = end   - timedelta(days=periodo - 1)
            days  = periodo

        prev_end   = start - timedelta(days=1)
        prev_start = prev_end - timedelta(days=days - 1)

        client  = get_client()
        service = client.get_service("GoogleAdsService")

        df_a = _fetch(service, CUSTOMER_ID, start.strftime("%Y-%m-%d"),      end.strftime("%Y-%m-%d"))
        df_p = _fetch(service, CUSTOMER_ID, prev_start.strftime("%Y-%m-%d"), prev_end.strftime("%Y-%m-%d"))

        campanhas = [{"label": c, "value": c} for c in sorted(df_a["campanha"].unique())]
        payload   = {
            "atual": df_a.to_json(date_format="iso", orient="records"),
            "prev":  df_p.to_json(date_format="iso", orient="records"),
            "dias":  days,
        }
        return json.dumps(payload), campanhas
    except Exception as e:
        print(f"Erro: {e}")
        return "{}", []


@app.callback(
    Output("keywords-store", "data"),
    Input("filtro-periodo",  "data"),
    Input("date-picker",     "start_date"),
    Input("date-picker",     "end_date"),
)
def carregar_keywords(periodo, start_date, end_date):
    from datetime import datetime, timedelta
    try:
        today = datetime.today().date()
        if periodo == 0:
            if not start_date or not end_date:
                return "{}"
            start = datetime.strptime(start_date[:10], "%Y-%m-%d").date()
            end   = datetime.strptime(end_date[:10],   "%Y-%m-%d").date()
        elif periodo == 1:
            start = end = today
        else:
            end   = today - timedelta(days=1)
            start = end - timedelta(days=periodo - 1)

        df = fetch_keywords(CUSTOMER_ID, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
        return df.to_json(orient="records") if not df.empty else "[]"
    except Exception as e:
        print(f"Erro keywords: {e}")
        return "[]"


@app.callback(
    Output("ads-store", "data"),
    Input("filtro-periodo", "data"),
    Input("date-picker",    "start_date"),
    Input("date-picker",    "end_date"),
)
def carregar_ads(periodo, start_date, end_date):
    from datetime import datetime, timedelta
    try:
        today = datetime.today().date()
        if periodo == 0:
            if not start_date or not end_date:
                return "[]"
            start = datetime.strptime(start_date[:10], "%Y-%m-%d").date()
            end   = datetime.strptime(end_date[:10],   "%Y-%m-%d").date()
        elif periodo == 1:
            start = end = today
        else:
            end   = today - timedelta(days=1)
            start = end - timedelta(days=periodo - 1)

        df = fetch_ads(CUSTOMER_ID, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
        return df.to_json(orient="records") if not df.empty else "[]"
    except Exception as e:
        print(f"Erro ads: {e}")
        return "[]"


@app.callback(
    Output("tabela-ads",  "children"),
    Input("ads-store",    "data"),
)
def render_ads(data):
    if not data or data == "[]":
        return html.P("Sem dados disponíveis.", style={"color": "#9ca3af", "padding": "16px"})

    try:
        df = pd.DataFrame(json.loads(data))
    except Exception:
        return html.P("Erro ao carregar dados.", style={"color": "#dc2626"})

    fmt_brl = Format(scheme=Scheme.fixed, precision=2, symbol=Symbol.yes, symbol_prefix="R$ ")
    fmt_int = Format(scheme=Scheme.fixed, precision=0, group=True)
    fmt_dec = Format(scheme=Scheme.fixed, precision=1, group=True)

    records = df.rename(columns={
        "campanha":       "Campanha",
        "grupo_anuncio":  "Grupo de Anúncios",
        "anuncio":        "Anúncio",
        "tipo":           "Tipo",
        "conversoes":     "Conversões",
        "all_conversoes": "Todas as Conv.",
        "cliques":        "Cliques",
        "impressoes":     "Impressões",
        "custo":          "Custo",
        "valor_conv":     "Valor Conv.",
        "cpa":            "CPA",
        "roas":           "ROAS",
    }).to_dict("records")

    columns = [
        {"name": "Campanha",          "id": "Campanha",          "type": "text"},
        {"name": "Grupo de Anúncios", "id": "Grupo de Anúncios", "type": "text"},
        {"name": "Anúncio",           "id": "Anúncio",           "type": "text"},
        {"name": "Tipo",              "id": "Tipo",              "type": "text"},
        {"name": "Conversões",        "id": "Conversões",        "type": "numeric", "format": fmt_dec},
        {"name": "Todas as Conv.",    "id": "Todas as Conv.",    "type": "numeric", "format": fmt_dec},
        {"name": "Cliques",           "id": "Cliques",           "type": "numeric", "format": fmt_int},
        {"name": "Impressões",        "id": "Impressões",        "type": "numeric", "format": fmt_int},
        {"name": "Custo",             "id": "Custo",             "type": "numeric", "format": fmt_brl},
        {"name": "Valor Conv.",       "id": "Valor Conv.",       "type": "numeric", "format": fmt_brl},
        {"name": "CPA",               "id": "CPA",               "type": "numeric", "format": fmt_brl},
        {"name": "ROAS",              "id": "ROAS",              "type": "numeric",
         "format": Format(scheme=Scheme.fixed, precision=2)},
    ]

    return dash_table.DataTable(
        data=records,
        columns=columns,
        sort_action="native",
        sort_mode="single",
        page_size=20,
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#f9fafb",
            "color": "#374151",
            "fontWeight": "700",
            "fontSize": "11px",
            "fontFamily": "Segoe UI",
            "border": "1px solid #e5e7eb",
            "borderBottom": "2px solid #e5e7eb",
            "textAlign": "left",
            "padding": "10px 14px",
            "cursor": "pointer",
        },
        style_cell={
            "backgroundColor": "#fff",
            "color": "#111827",
            "fontSize": "12px",
            "fontFamily": "Segoe UI",
            "border": "1px solid #e5e7eb",
            "textAlign": "left",
            "padding": "10px 14px",
            "minWidth": "90px",
            "maxWidth": "200px",
            "overflow": "hidden",
            "textOverflow": "ellipsis",
        },
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#f9fafb"},
            {"if": {"column_id": "Conversões"}, "fontWeight": "700", "color": "#16a34a"},
            {"if": {"state": "selected"}, "backgroundColor": "#eff6ff",
             "border": "1px solid #bfdbfe"},
        ],
    )


@app.callback(
    Output("tabela-keywords", "children"),
    Input("keywords-store",   "data"),
)
def render_keywords(data):
    if not data or data in ("{}", "[]"):
        return html.P("Sem dados disponíveis.", style={"color": "#9ca3af", "padding": "16px"})

    try:
        df = pd.DataFrame(json.loads(data))
    except Exception:
        return html.P("Erro ao carregar dados.", style={"color": "#dc2626"})

    records = df.rename(columns={
        "palavra_chave": "Palavra-chave",
        "cliques":       "Cliques",
        "custo":         "Custo",
        "impressoes":    "Impressões",
        "conversoes":    "Conversões",
        "pct_1a_posicao":"% 1ª Pos.",
        "custo_por_conv":"Custo/Conv.",
        "cpc_medio":     "CPC Médio",
        "todas_conversoes": "Todas Conv.",
        "custo_todas_conv": "Custo/Todas Conv.",
    }).to_dict("records")

    fmt_brl   = Format(scheme=Scheme.fixed, precision=2, symbol=Symbol.yes, symbol_prefix="R$ ")
    fmt_int   = Format(scheme=Scheme.fixed, precision=0, group=True)
    fmt_pct   = Format(scheme=Scheme.fixed, precision=2, symbol=Symbol.yes, symbol_suffix="%")
    fmt_dec   = Format(scheme=Scheme.fixed, precision=2, group=True)

    columns = [
        {"name": "Palavra-chave",    "id": "Palavra-chave",    "type": "text"},
        {"name": "Cliques",          "id": "Cliques",          "type": "numeric", "format": fmt_int},
        {"name": "Custo",            "id": "Custo",            "type": "numeric", "format": fmt_brl},
        {"name": "Impressões",       "id": "Impressões",       "type": "numeric", "format": fmt_int},
        {"name": "Conversões",       "id": "Conversões",       "type": "numeric", "format": fmt_int},
        {"name": "% 1ª Pos.",        "id": "% 1ª Pos.",        "type": "numeric", "format": fmt_pct},
        {"name": "Custo/Conv.",      "id": "Custo/Conv.",      "type": "numeric", "format": fmt_brl},
        {"name": "CPC Médio",        "id": "CPC Médio",        "type": "numeric", "format": fmt_brl},
        {"name": "Todas Conv.",      "id": "Todas Conv.",      "type": "numeric", "format": fmt_dec},
        {"name": "Custo/Todas Conv.","id": "Custo/Todas Conv.","type": "numeric", "format": fmt_brl},
    ]

    return dash_table.DataTable(
        data=records,
        columns=columns,
        sort_action="native",
        sort_mode="single",
        page_size=20,
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#f9fafb",
            "color": "#374151",
            "fontWeight": "700",
            "fontSize": "11px",
            "fontFamily": "Segoe UI",
            "border": "1px solid #e5e7eb",
            "borderBottom": "2px solid #e5e7eb",
            "textAlign": "left",
            "padding": "10px 14px",
            "cursor": "pointer",
        },
        style_cell={
            "backgroundColor": "#fff",
            "color": "#111827",
            "fontSize": "12px",
            "fontFamily": "Segoe UI",
            "border": "1px solid #e5e7eb",
            "textAlign": "left",
            "padding": "10px 14px",
            "minWidth": "90px",
            "maxWidth": "220px",
            "overflow": "hidden",
            "textOverflow": "ellipsis",
        },
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#f9fafb"},
            {"if": {"state": "selected"}, "backgroundColor": "#eff6ff",
             "border": "1px solid #bfdbfe"},
        ],
        tooltip_delay=0,
        tooltip_duration=None,
    )


@app.callback(
    Output("kpi-row-1",                "children"),
    Output("kpi-row-2",                "children"),
    Output("kpi-row-3",                "children"),
    Output("grafico-custo-conversoes", "figure"),
    Output("grafico-ctr-cpc",          "figure"),
    Output("grafico-roas-cpa",         "figure"),
    Output("tabela-campanhas",         "children"),
    Output("tabela-resumo",            "children"),
    Input("dados-store",               "data"),
    Input("filtro-campanha",           "value"),
)
def update(dados_json, campanhas_sel):
    DARK  = "simple_white"
    empty = go.Figure()
    empty.update_layout(template=DARK, paper_bgcolor="#fff", plot_bgcolor="#fff")

    if not dados_json or dados_json == "{}":
        return [], [], [], empty, empty, empty, [], []

    try:
        p    = json.loads(dados_json)
        df   = pd.DataFrame(json.loads(p["atual"]))
        dfp  = pd.DataFrame(json.loads(p["prev"]))
        dias = int(p.get("dias", 30))
        if not df.empty:  df["data"]  = pd.to_datetime(df["data"])
        if not dfp.empty: dfp["data"] = pd.to_datetime(dfp["data"])
    except Exception as e:
        print(f"Erro leitura: {e}")
        return [], [], [], empty, empty, empty, [], []

    dff  = df[df["campanha"].isin(campanhas_sel)]   if campanhas_sel else df.copy()
    dffp = dfp[dfp["campanha"].isin(campanhas_sel)] if campanhas_sel else dfp.copy()

    def s(d, col):
        return d[col].sum() if not d.empty and col in d.columns else 0

    custo  = s(dff,  "custo");       custo_p  = s(dffp, "custo")
    imp    = s(dff,  "impressoes");  imp_p    = s(dffp, "impressoes")
    clq    = s(dff,  "cliques");     clq_p    = s(dffp, "cliques")
    conv   = s(dff,  "conversoes");  conv_p   = s(dffp, "conversoes")
    vconv  = s(dff,  "valor_conversoes"); vconv_p  = s(dffp, "valor_conversoes")
    aconv  = s(dff,  "all_conversoes");   aconv_p  = s(dffp, "all_conversoes")
    avalor = s(dff,  "all_valor_conversoes"); avalor_p = s(dffp, "all_valor_conversoes")

    ctr  = clq  / imp   if imp   else 0;  ctr_p  = clq_p  / imp_p  if imp_p  else 0
    cpc  = custo/ clq   if clq   else 0;  cpc_p  = custo_p/ clq_p  if clq_p  else 0
    cpm  = custo/ imp * 1000 if imp else 0; cpm_p = custo_p/ imp_p * 1000 if imp_p else 0
    cpa  = custo/ conv  if conv  else 0;  cpa_p  = custo_p/ conv_p if conv_p else 0
    roas = vconv/ custo if custo else 0;  roas_p = vconv_p/ custo_p if custo_p else 0
    taxa = conv / clq * 100 if clq else 0; taxa_p = conv_p/ clq_p * 100 if clq_p else 0

    row1 = [
        _kpi("Custo Total",  custo, custo_p, "custo",      prefixo="R$ "),
        _kpi("Impressões",   imp,   imp_p,   "impressoes",  decimais=0),
        _kpi("Cliques",      clq,   clq_p,   "cliques",     decimais=0),
        _kpi("CPM Médio",    cpm,   cpm_p,   "cpm",         prefixo="R$ "),
    ]
    row2 = [
        _kpi("CTR",           ctr*100, ctr_p*100, "ctr",       sufixo="%"),
        _kpi("CPC Médio",     cpc,     cpc_p,     "cpc",       prefixo="R$ "),
        _kpi("Taxa de Conv.", taxa,    taxa_p,    "taxa_conv",  sufixo="%"),
        _kpi("CPA",           cpa,     cpa_p,     "conversoes", prefixo="R$ "),
    ]
    row3 = [
        _kpi("Conversões",        conv,   conv_p,   "conversoes", decimais=1),
        _kpi("Valor das Conv.",   vconv,  vconv_p,  "valor_conv", prefixo="R$ "),
        _kpi("Todas as Conv.",    aconv,  aconv_p,  "all_conv",   decimais=2),
        _kpi("ROAS",              roas,   roas_p,   "roas",       sufixo="x"),
    ]

    if not dff.empty:
        diario = dff.groupby("data")[["custo","conversoes"]].sum().reset_index()
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(x=diario["data"], y=diario["custo"],
            name="Custo", line=dict(color="#ffd200", width=2.5),
            fill="tozeroy", fillcolor="rgba(255,210,0,0.08)"))
        fig1.add_trace(go.Scatter(x=diario["data"], y=diario["conversoes"],
            name="Conversões", line=dict(color="#38ef7d", width=2.5), yaxis="y2",
            fill="tozeroy", fillcolor="rgba(56,239,125,0.08)"))
        fig1.update_layout(
            title="Custo vs Conversões", template=DARK, paper_bgcolor="#fff", plot_bgcolor="#fff",
            yaxis=dict(title="Custo (R$)", color="#ffd200"),
            yaxis2=dict(title="Conversões", overlaying="y", side="right", color="#38ef7d"),
            legend=dict(orientation="h", y=1.1),
        )

        diario["ctr_d"] = (dff.groupby("data")["cliques"].sum().values /
                           dff.groupby("data")["impressoes"].sum().replace(0,1).values * 100)
        diario["cpc_d"] = (dff.groupby("data")["custo"].sum().values /
                           dff.groupby("data")["cliques"].sum().replace(0,1).values)
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=diario["data"], y=diario["ctr_d"],
            name="CTR (%)", line=dict(color="#fc5c7d", width=2.5),
            fill="tozeroy", fillcolor="rgba(252,92,125,0.08)"))
        fig2.add_trace(go.Scatter(x=diario["data"], y=diario["cpc_d"],
            name="CPC (R$)", line=dict(color="#6a82fb", width=2.5), yaxis="y2",
            fill="tozeroy", fillcolor="rgba(106,130,251,0.08)"))
        fig2.update_layout(
            title="CTR vs CPC", template=DARK, paper_bgcolor="#fff", plot_bgcolor="#fff",
            yaxis=dict(title="CTR (%)", color="#fc5c7d"),
            yaxis2=dict(title="CPC (R$)", overlaying="y", side="right", color="#6a82fb"),
            legend=dict(orientation="h", y=1.1),
        )
    else:
        fig1 = fig2 = empty

    if not dff.empty:
        pc = dff.groupby("campanha").agg(
            custo=("custo","sum"), conversoes=("conversoes","sum"),
            valor_conv=("valor_conversoes","sum"), cliques=("cliques","sum"),
            impressoes=("impressoes","sum"),
        ).reset_index()
        pc["roas"] = pc["valor_conv"] / pc["custo"].replace(0,1)
        pc["cpa"]  = pc["custo"] / pc["conversoes"].replace(0,1)
        pc["ctr"]  = pc["cliques"] / pc["impressoes"].replace(0,1) * 100
        pc["cpm"]  = pc["custo"] / pc["impressoes"].replace(0,1) * 1000

        fig3 = go.Figure()
        fig3.add_trace(go.Bar(name="ROAS", x=pc["campanha"], y=pc["roas"],
            marker_color="#6a11cb",
            text=pc["roas"].map("{:.2f}x".format), textposition="outside"))
        fig3.add_trace(go.Bar(name="CPA (R$)", x=pc["campanha"], y=pc["cpa"],
            marker_color="#fc5c7d",
            text=pc["cpa"].map("R${:.2f}".format), textposition="outside"))
        fig3.update_layout(
            barmode="group", title="ROAS e CPA por Campanha", template=DARK, paper_bgcolor="#fff", plot_bgcolor="#fff",
        )

        fmt_brl = Format(scheme=Scheme.fixed, precision=2, symbol=Symbol.yes, symbol_prefix="R$ ")
        fmt_int = Format(scheme=Scheme.fixed, precision=0, group=True)
        fmt_pct = Format(scheme=Scheme.fixed, precision=2, symbol=Symbol.yes, symbol_suffix="%")
        fmt_dec = Format(scheme=Scheme.fixed, precision=2)
        fmt_x   = Format(scheme=Scheme.fixed, precision=2)

        pc_tab = pc.copy()
        pc_tab["cpc"] = pc_tab["custo"] / pc_tab["cliques"].replace(0, 1)
        tab_records = pc_tab.rename(columns={
            "campanha":    "Campanha",
            "custo":       "Custo",
            "impressoes":  "Impressões",
            "cliques":     "Cliques",
            "ctr":         "CTR",
            "cpc":         "CPC",
            "cpm":         "CPM",
            "conversoes":  "Conversões",
            "valor_conv":  "Valor Conv.",
            "roas":        "ROAS",
            "cpa":         "CPA",
        })[["Campanha","Custo","Impressões","Cliques","CTR","CPC","CPM",
            "Conversões","Valor Conv.","ROAS","CPA"]].to_dict("records")

        tabela = dash_table.DataTable(
            data=tab_records,
            columns=[
                {"name": "Campanha",    "id": "Campanha",    "type": "text"},
                {"name": "Custo",       "id": "Custo",       "type": "numeric", "format": fmt_brl},
                {"name": "Impressões",  "id": "Impressões",  "type": "numeric", "format": fmt_int},
                {"name": "Cliques",     "id": "Cliques",     "type": "numeric", "format": fmt_int},
                {"name": "CTR",         "id": "CTR",         "type": "numeric", "format": fmt_pct},
                {"name": "CPC",         "id": "CPC",         "type": "numeric", "format": fmt_brl},
                {"name": "CPM",         "id": "CPM",         "type": "numeric", "format": fmt_brl},
                {"name": "Conversões",  "id": "Conversões",  "type": "numeric", "format": fmt_dec},
                {"name": "Valor Conv.", "id": "Valor Conv.", "type": "numeric", "format": fmt_brl},
                {"name": "ROAS",        "id": "ROAS",        "type": "numeric", "format": fmt_x},
                {"name": "CPA",         "id": "CPA",         "type": "numeric", "format": fmt_brl},
            ],
            sort_action="native",
            sort_mode="single",
            style_table={"overflowX": "auto"},
            style_header={
                "backgroundColor": "#f9fafb",
                "color": "#374151",
                "fontWeight": "700",
                "fontSize": "11px",
                "fontFamily": "Segoe UI, sans-serif",
                "border": "1px solid #e5e7eb",
                "borderBottom": "2px solid #e5e7eb",
                "textAlign": "left",
                "padding": "10px 14px",
                "cursor": "pointer",
            },
            style_cell={
                "backgroundColor": "#fff",
                "color": "#111827",
                "fontSize": "12px",
                "fontFamily": "Segoe UI, sans-serif",
                "border": "1px solid #e5e7eb",
                "textAlign": "left",
                "padding": "10px 14px",
                "minWidth": "80px",
                "maxWidth": "220px",
                "overflow": "hidden",
                "textOverflow": "ellipsis",
            },
            style_data_conditional=[
                {"if": {"row_index": "odd"}, "backgroundColor": "#f9fafb"},
                {"if": {"state": "selected"}, "backgroundColor": "#eff6ff",
                 "border": "1px solid #bfdbfe"},
            ],
        )
    else:
        fig3 = empty
        tabela = []

    # Tabela de resumo financeiro
    investimento  = custo
    custo_por_conv = custo / conv if conv else 0
    valor_medio_dia = vconv / dias if dias else 0
    roi = (vconv - custo) / custo * 100 if custo else 0
    dezesseis_pct = vconv * 0.16

    resumo_record = [{
        "Investimento":            investimento,
        "Custo por Conversão":     custo_por_conv,
        "Conversões":              conv,
        "Valor Convertido":        vconv,
        "Valor Médio por Dia":     valor_medio_dia,
        "ROI":                     roi,
        "16% dos Valores Conv.":   dezesseis_pct,
    }]

    fmt_brl_r = Format(scheme=Scheme.fixed, precision=2, symbol=Symbol.yes, symbol_prefix="R$ ")
    fmt_pct_r = Format(scheme=Scheme.fixed, precision=2, symbol=Symbol.yes, symbol_suffix="%")
    fmt_dec_r = Format(scheme=Scheme.fixed, precision=1)

    resumo = dash_table.DataTable(
        data=resumo_record,
        columns=[
            {"name": "Investimento",          "id": "Investimento",          "type": "numeric", "format": fmt_brl_r},
            {"name": "Custo por Conversão",   "id": "Custo por Conversão",   "type": "numeric", "format": fmt_brl_r},
            {"name": "Conversões",            "id": "Conversões",            "type": "numeric", "format": fmt_dec_r},
            {"name": "Valor Convertido",      "id": "Valor Convertido",      "type": "numeric", "format": fmt_brl_r},
            {"name": "Valor Médio por Dia",   "id": "Valor Médio por Dia",   "type": "numeric", "format": fmt_brl_r},
            {"name": "ROI",                   "id": "ROI",                   "type": "numeric", "format": fmt_pct_r},
            {"name": "16% dos Valores Conv.", "id": "16% dos Valores Conv.", "type": "numeric", "format": fmt_brl_r},
        ],
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#f9fafb",
            "color": "#374151",
            "fontWeight": "700",
            "fontSize": "11px",
            "fontFamily": "Segoe UI, sans-serif",
            "border": "1px solid #e5e7eb",
            "borderBottom": "2px solid #e5e7eb",
            "textAlign": "left",
            "padding": "10px 14px",
        },
        style_cell={
            "backgroundColor": "#fff",
            "color": "#111827",
            "fontSize": "13px",
            "fontFamily": "Segoe UI, sans-serif",
            "fontWeight": "600",
            "border": "1px solid #e5e7eb",
            "textAlign": "left",
            "padding": "12px 16px",
            "minWidth": "120px",
        },
    )

    return row1, row2, row3, fig1, fig2, fig3, tabela, resumo


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=8050)
