from pathlib import Path
from subprocess import run

import pytest

from market_data.config import resolve_catalog_manifest, resolve_company_evidence_root
from market_data_tools.legacy.region_database import RegionDatabase
from market_leadership.config import load_settings


def test_default_data_paths_share_data_root(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("market_data.config.load_dotenv", lambda **_: False)
    monkeypatch.setattr("market_leadership.config.load_dotenv", lambda **_: False)
    for name in (
        "MARKET_CATALOG_MANIFEST_PATH", "COMPANY_EVIDENCE_ROOT", "MARKET_LEADERSHIP_SNAPSHOT_DIR",
        "EXPERIMENTAL_UNIVERSE_CATALOG", "MARKET_UNIVERSE_DATABASE_PATH",
    ):
        monkeypatch.delenv(name, raising=False)

    settings = load_settings()
    assert settings.catalog_manifest_path == str(
        tmp_path / "data/catalog-us-etf-clusters/CURRENT.json"
    )
    assert settings.company_evidence_root == "data/company-evidence"
    assert settings.snapshot_dir == "data/snapshots"
    assert settings.experimental_universe_catalog == "data/experimental-us-industry-catalog.json"
    assert RegionDatabase().path == Path("data/market-universe.sqlite")


def test_data_path_overrides_remain_supported(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("market_data.config.load_dotenv", lambda **_: False)
    monkeypatch.setenv("MARKET_CATALOG_MANIFEST_PATH", str(tmp_path / "custom/CURRENT.json"))
    monkeypatch.setenv("COMPANY_EVIDENCE_ROOT", str(tmp_path / "private"))
    monkeypatch.setenv("MARKET_UNIVERSE_DATABASE_PATH", str(tmp_path / "custom.sqlite"))
    explicit = tmp_path / "explicit/CURRENT.json"
    assert resolve_catalog_manifest() == tmp_path / "custom/CURRENT.json"
    assert resolve_catalog_manifest(explicit) == explicit
    assert resolve_company_evidence_root() == tmp_path / "private"
    assert RegionDatabase().path == tmp_path / "custom.sqlite"


def test_local_data_is_ignored_but_published_catalog_remains_trackable() -> None:
    root = Path(__file__).resolve().parents[2]
    for local_path in (
        "data/company-evidence/price-sources/CURRENT.json",
        "data/snapshots/example.json",
        "data/market-universe.sqlite",
        "data/industry-etf-overrides.json",
        "data/industry-etf-overrides.json.lock",
        "data/experimental-us-industry-catalog.json",
        "data/catalog-validation/CURRENT.json",
        "data/catalog-us-etf-clusters/.writer.lock",
        "data/catalog-us-etf-clusters/.staging/example",
    ):
        result = run(
            ["git", "check-ignore", "--no-index", "-q", local_path], cwd=root, check=False
        )
        assert result.returncode == 0, f"{local_path} is not ignored"
    tracked = run(
        ["git", "check-ignore", "--no-index", "-q", "data/catalog-us-etf-clusters/CURRENT.json"],
        cwd=root,
        check=False,
    )
    assert tracked.returncode == 1


def test_runtime_provider_is_always_yfinance(monkeypatch) -> None:
    monkeypatch.setenv("MARKET_DATA_PROVIDER", "massive")
    monkeypatch.setenv("MARKET_DATA_PROVIDERS", "fixture,massive")
    monkeypatch.setenv("MASSIVE_API_KEY", "test-key")

    settings = load_settings()

    assert settings.default_provider == "yfinance"
    assert settings.provider_ids == ("yfinance",)
    assert settings.provider_priorities == ()
    assert settings.massive_available is False


def test_market_data_cache_path_can_be_configured(monkeypatch) -> None:
    monkeypatch.setenv("MARKET_DATA_CACHE_PATH", "/tmp/market-cache")

    settings = load_settings()

    assert settings.market_data_cache_path == "/tmp/market-cache"
    assert settings.source_cache_path == "/tmp/market-cache"


def test_source_cache_path_can_override_legacy_cache_path(monkeypatch) -> None:
    monkeypatch.setenv("MARKET_DATA_CACHE_PATH", "/tmp/legacy-cache")
    monkeypatch.setenv("MARKET_DATA_SOURCE_CACHE_PATH", "/tmp/source-cache")

    assert load_settings().source_cache_path == "/tmp/source-cache"


def test_retry_limit_remains_configurable(monkeypatch) -> None:
    monkeypatch.setenv("MARKET_DATA_RETRY_LIMIT", "1")

    settings = load_settings()

    assert settings.retry_limit == 1


@pytest.mark.parametrize(
    ("name", "value"),
    [
    ("MARKET_DATA_RETRY_LIMIT", "-1"),
    ("MARKET_DATA_RETRY_LIMIT", "3"),
    ],
)
def test_invalid_provider_configuration_fails_explicitly(
    monkeypatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValueError):
        load_settings()
