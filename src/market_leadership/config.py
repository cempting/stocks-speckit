import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

from market_data.config import (
    DEFAULT_CATALOG_MANIFEST,
    DEFAULT_COMPANY_EVIDENCE_ROOT,
    resolve_company_evidence_root,
)
from market_data.config import resolve_catalog_manifest as resolve_catalog_manifest

DEFAULT_SNAPSHOT_DIR = "data/snapshots"
DEFAULT_EXPERIMENTAL_CATALOG = "data/experimental-us-industry-catalog.json"


@dataclass(frozen=True, slots=True)
class Settings:
    default_provider: str
    massive_available: bool
    market_data_cache_path: str
    source_cache_path: str
    provider_ids: tuple[str, ...]
    provider_priorities: tuple[tuple[str, int], ...]
    retry_limit: int
    massive_api_key_reference: str = "MASSIVE_API_KEY"
    snapshot_dir: str = DEFAULT_SNAPSHOT_DIR
    stock_membership_catalog: str = ""
    fundamental_display_approval: str = ""
    experimental_universe_catalog: str = DEFAULT_EXPERIMENTAL_CATALOG
    catalog_manifest_path: str = DEFAULT_CATALOG_MANIFEST
    yahoo_classification_cache_path: str = ".cache/yahoo-classifications.json"
    company_evidence_root: str = DEFAULT_COMPANY_EVIDENCE_ROOT
    sec_edgar_user_agent: str = field(default="", repr=False)
    industry_etf_overrides_path: str = "data/industry-etf-overrides.json"


def load_settings() -> Settings:
    load_dotenv(override=False)
    market_data_cache_path = os.getenv("MARKET_DATA_CACHE_PATH", ".cache/market-data")
    source_cache_path = os.getenv("MARKET_DATA_SOURCE_CACHE_PATH", market_data_cache_path)
    try:
        retry_limit = int(os.getenv("MARKET_DATA_RETRY_LIMIT", "2"))
    except ValueError as error:
        raise ValueError("MARKET_DATA_RETRY_LIMIT must be an integer from 0 to 2") from error
    if not 0 <= retry_limit <= 2:
        raise ValueError("MARKET_DATA_RETRY_LIMIT must be an integer from 0 to 2")
    return Settings(
        default_provider="yfinance",
        massive_available=False,
        market_data_cache_path=market_data_cache_path,
        source_cache_path=source_cache_path,
        provider_ids=("yfinance",),
        provider_priorities=(),
        retry_limit=retry_limit,
        snapshot_dir=os.getenv("MARKET_LEADERSHIP_SNAPSHOT_DIR", DEFAULT_SNAPSHOT_DIR),
        stock_membership_catalog=os.getenv("STOCK_MEMBERSHIP_CATALOG", ""),
        fundamental_display_approval=os.getenv("FUNDAMENTAL_DISPLAY_APPROVAL", ""),
        experimental_universe_catalog=os.getenv(
            "EXPERIMENTAL_UNIVERSE_CATALOG", DEFAULT_EXPERIMENTAL_CATALOG
        ),
        catalog_manifest_path=str(resolve_catalog_manifest()),
        yahoo_classification_cache_path=os.getenv(
            "YAHOO_CLASSIFICATION_CACHE_PATH", ".cache/yahoo-classifications.json"
        ),
        company_evidence_root=str(resolve_company_evidence_root()),
        sec_edgar_user_agent=os.getenv("SEC_EDGAR_USER_AGENT", "").strip(),
        industry_etf_overrides_path=os.getenv(
            "INDUSTRY_ETF_OVERRIDES_PATH", "data/industry-etf-overrides.json"
        ),
    )
