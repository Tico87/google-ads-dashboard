import os
from datetime import datetime, timedelta
from google.ads.googleads.client import GoogleAdsClient
import pandas as pd

YAML_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "google-ads.yaml")


def get_client() -> GoogleAdsClient:
    # Usa variáveis de ambiente se disponíveis (produção), senão usa yaml (local)
    if os.environ.get("GOOGLE_ADS_DEVELOPER_TOKEN"):
        config = {
            "developer_token":   os.environ["GOOGLE_ADS_DEVELOPER_TOKEN"],
            "client_id":         os.environ["GOOGLE_ADS_CLIENT_ID"],
            "client_secret":     os.environ["GOOGLE_ADS_CLIENT_SECRET"],
            "refresh_token":     os.environ["GOOGLE_ADS_REFRESH_TOKEN"],
            "login_customer_id": os.environ["GOOGLE_ADS_LOGIN_CUSTOMER_ID"],
            "use_proto_plus":    True,
        }
        return GoogleAdsClient.load_from_dict(config)
    return GoogleAdsClient.load_from_storage(YAML_PATH)


def _query(start: str, end: str) -> str:
    return f"""
        SELECT
            campaign.name,
            segments.date,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions,
            metrics.conversions_value,
            metrics.all_conversions,
            metrics.all_conversions_value,
            metrics.average_cpc,
            metrics.average_cpm
        FROM campaign
        WHERE segments.date BETWEEN '{start}' AND '{end}'
          AND campaign.status = 'ENABLED'
        ORDER BY segments.date DESC
    """


def _fetch(service, customer_id: str, start: str, end: str) -> pd.DataFrame:
    response = service.search_stream(customer_id=customer_id, query=_query(start, end))
    rows = []
    for batch in response:
        for row in batch.results:
            rows.append({
                "campanha": row.campaign.name,
                "data": row.segments.date,
                "impressoes": row.metrics.impressions,
                "cliques": row.metrics.clicks,
                "custo": row.metrics.cost_micros / 1_000_000,
                "conversoes": row.metrics.conversions,
                "valor_conversoes": row.metrics.conversions_value,
                "cpc_medio": row.metrics.average_cpc / 1_000_000,
                "cpm_medio": row.metrics.average_cpm / 1_000_000,
                "all_conversoes": row.metrics.all_conversions,
                "all_valor_conversoes": row.metrics.all_conversions_value,
            })
    if not rows:
        return pd.DataFrame(columns=[
            "campanha", "data", "impressoes", "cliques", "custo",
            "conversoes", "valor_conversoes", "cpc_medio", "cpm_medio",
            "all_conversoes", "all_valor_conversoes"
        ])
    df = pd.DataFrame(rows)
    df["data"] = pd.to_datetime(df["data"])
    return df


def fetch_keywords(customer_id: str, start: str, end: str) -> pd.DataFrame:
    client = get_client()
    service = client.get_service("GoogleAdsService")

    query = f"""
        SELECT
            ad_group_criterion.keyword.text,
            metrics.clicks,
            metrics.cost_micros,
            metrics.impressions,
            metrics.conversions,
            metrics.search_absolute_top_impression_share,
            metrics.cost_per_conversion,
            metrics.average_cpc,
            metrics.all_conversions,
            metrics.cost_per_all_conversions
        FROM keyword_view
        WHERE segments.date BETWEEN '{start}' AND '{end}'
          AND campaign.status = 'ENABLED'
          AND ad_group.status = 'ENABLED'
          AND ad_group_criterion.status = 'ENABLED'
          AND metrics.impressions > 0
        ORDER BY metrics.clicks DESC
        LIMIT 50
    """

    response = service.search_stream(customer_id=customer_id, query=query)
    rows = []
    for batch in response:
        for row in batch.results:
            rows.append({
                "palavra_chave": row.ad_group_criterion.keyword.text,
                "cliques": row.metrics.clicks,
                "custo": row.metrics.cost_micros / 1_000_000,
                "impressoes": row.metrics.impressions,
                "conversoes": row.metrics.conversions,
                "pct_1a_posicao": row.metrics.search_absolute_top_impression_share * 100,
                "custo_por_conv": row.metrics.cost_per_conversion / 1_000_000,
                "cpc_medio": row.metrics.average_cpc / 1_000_000,
                "todas_conversoes": row.metrics.all_conversions,
                "custo_todas_conv": row.metrics.cost_per_all_conversions / 1_000_000,
            })

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df = df.groupby("palavra_chave").agg({
        "cliques": "sum", "custo": "sum", "impressoes": "sum",
        "conversoes": "sum", "pct_1a_posicao": "mean",
        "custo_por_conv": "mean", "cpc_medio": "mean",
        "todas_conversoes": "sum", "custo_todas_conv": "mean",
    }).reset_index()
    return df.sort_values("cliques", ascending=False)


def fetch_ads(customer_id: str, start: str, end: str) -> pd.DataFrame:
    client = get_client()
    service = client.get_service("GoogleAdsService")

    query = f"""
        SELECT
            campaign.name,
            ad_group.name,
            ad_group_ad.ad.id,
            ad_group_ad.ad.name,
            ad_group_ad.ad.type,
            metrics.conversions,
            metrics.all_conversions,
            metrics.clicks,
            metrics.impressions,
            metrics.cost_micros,
            metrics.conversions_value
        FROM ad_group_ad
        WHERE segments.date BETWEEN '{start}' AND '{end}'
          AND campaign.status = 'ENABLED'
          AND ad_group.status = 'ENABLED'
          AND ad_group_ad.status = 'ENABLED'
          AND metrics.impressions > 0
        ORDER BY metrics.conversions DESC
    """

    response = service.search_stream(customer_id=customer_id, query=query)
    rows = []
    for batch in response:
        for row in batch.results:
            nome = row.ad_group_ad.ad.name or f"Anúncio #{row.ad_group_ad.ad.id}"
            rows.append({
                "campanha":       row.campaign.name,
                "grupo_anuncio":  row.ad_group.name,
                "anuncio":        nome,
                "tipo":           row.ad_group_ad.ad.type.name.replace("_", " ").title(),
                "conversoes":     row.metrics.conversions,
                "all_conversoes": row.metrics.all_conversions,
                "cliques":        row.metrics.clicks,
                "impressoes":     row.metrics.impressions,
                "custo":          row.metrics.cost_micros / 1_000_000,
                "valor_conv":     row.metrics.conversions_value,
            })

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df["cpa"] = df["custo"] / df["conversoes"].replace(0, 1)
    df["roas"] = df["valor_conv"] / df["custo"].replace(0, 1)
    return df.sort_values("conversoes", ascending=False)


def fetch_campaign_data(customer_id: str, days: int = 30):
    client = get_client()
    service = client.get_service("GoogleAdsService")

    today = datetime.today().date()
    end = today - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)

    df_atual = _fetch(service, customer_id, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
    df_prev = _fetch(service, customer_id, prev_start.strftime("%Y-%m-%d"), prev_end.strftime("%Y-%m-%d"))

    return df_atual, df_prev
