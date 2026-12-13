"""The price series the study knows about. One place to add an asset."""

from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent.parent
PRICES = ROOT / 'data' / 'prices'


class Asset(NamedTuple):
    asset_id: str
    label: str
    unit: str
    source: str        # 'eia', 'norges-bank', 'tiingo', or 'tiingo-crypto'
    route: str         # EIA route or Norges Bank series path
    series: str        # EIA series id or Tiingo ticker ('' for Norges Bank)
    starts_by: str = '2000-01-01'  # a full history must begin on or before this date
    allow_nonpositive: bool = False

    @property
    def csv_path(self) -> Path:
        if self.source in ('tiingo', 'tiingo-crypto'):
            return PRICES / 'stocks' / f'{self.series}.csv'
        return PRICES / f'{self.asset_id}.csv'


ASSETS = (
    Asset('brent', 'Brent', 'USD/barrel', 'eia', 'petroleum/pri/spt', 'RBRTE',
          starts_by='1988-01-01'),
    # WTI settled at -36.98 on 2020-04-20. Kept as published; the study skips
    # any event whose entry close is not positive.
    Asset('wti', 'WTI', 'USD/barrel', 'eia', 'petroleum/pri/spt', 'RWTC',
          starts_by='1987-01-01', allow_nonpositive=True),
    Asset('henry_hub', 'Henry Hub gas', 'USD/MMBtu', 'eia', 'natural-gas/pri/fut', 'RNGWHHD',
          starts_by='1998-01-01'),
    Asset('usd_nok', 'USD/NOK', 'NOK per USD', 'norges-bank', 'EXR/B.USD.NOK.SP', ''),
)

MARKET_ASSETS = (
    Asset('gold', 'Gold, GLD fund', 'USD', 'tiingo', '', 'GLD', starts_by='2004-12-31'),
    Asset('spy', 'S&P 500', 'USD', 'tiingo', '', 'SPY'),
    Asset('qqq', 'Nasdaq 100', 'USD', 'tiingo', '', 'QQQ'),
    # Request from the first year of BTC/USD trading to include all Tiingo has.
    Asset('btc', 'Bitcoin', 'USD', 'tiingo-crypto', '', 'btcusd', starts_by='2010-01-01'),
    Asset('energy', 'Energy (XLE)', 'USD', 'tiingo', '', 'XLE'),
    Asset('defence', 'Defence (ITA)', 'USD', 'tiingo', '', 'ITA', starts_by='2006-12-31'),
    Asset('cyber', 'Cybersecurity (CIBR)', 'USD', 'tiingo', '', 'CIBR', starts_by='2015-12-31'),
    Asset('tech', 'Technology (XLK)', 'USD', 'tiingo', '', 'XLK'),
    Asset('banks', 'Banks (KBE)', 'USD', 'tiingo', '', 'KBE', starts_by='2005-12-31'),
)

ALL_ASSETS = ASSETS + MARKET_ASSETS
BY_ID = {a.asset_id: a for a in ALL_ASSETS}
CATEGORY_ASSETS = {
    'mideast-conflict': ('brent', 'wti', 'henry_hub', 'usd_nok', 'gold', 'spy', 'energy', 'defence'),
    'ceo-exit': ('spy',),
    'tech-shock': ('btc', 'cyber', 'tech', 'qqq', 'spy'),
}
# The default catalog of each category.
CATEGORY_EVENTS = {name: ROOT / 'data' / 'events' / f'{name}.csv'
                   for name in ('mideast-conflict', 'ceo-exit', 'tech-shock')}


def category_assets(name):
    return tuple(BY_ID[asset_id] for asset_id in CATEGORY_ASSETS[name])
