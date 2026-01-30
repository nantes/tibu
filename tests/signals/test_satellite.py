import pytest
from unittest.mock import MagicMock, patch
import pandas as pd
from src.signals.satellite import SatelliteAnalyzer

@pytest.fixture
def mock_trend_req():
    with patch('src.signals.satellite.TrendReq') as mock:
        yield mock

@pytest.fixture
def satellite_analyzer(mock_trend_req):
    return SatelliteAnalyzer()

def test_initialization(satellite_analyzer):
    assert satellite_analyzer.cache == {}
    assert satellite_analyzer.z_score_threshold == 2.0

def test_get_keyword(satellite_analyzer):
    assert satellite_analyzer._get_keyword('bitcoin') == 'Bitcoin'
    assert satellite_analyzer._get_keyword('unknown') == 'Unknown'

def test_fetch_interest_success(satellite_analyzer, mock_trend_req):
    mock_pytrends = mock_trend_req.return_value
    mock_df = pd.DataFrame({'Bitcoin': [10, 20, 30]})
    mock_pytrends.interest_over_time.return_value = mock_df

    df = satellite_analyzer._fetch_interest('Bitcoin')
    assert not df.empty
    assert df['Bitcoin'].iloc[-1] == 30
    mock_pytrends.build_payload.assert_called_with(['Bitcoin'], cat=0, timeframe='today 3-m', geo='', gprop='')

def test_fetch_interest_empty(satellite_analyzer, mock_trend_req):
    mock_pytrends = mock_trend_req.return_value
    mock_pytrends.interest_over_time.return_value = pd.DataFrame()

    df = satellite_analyzer._fetch_interest('Bitcoin')
    assert df.empty

def test_signal_generation_neutral(satellite_analyzer, mock_trend_req):
    mock_pytrends = mock_trend_req.return_value
    # Z-score near 0
    mock_df = pd.DataFrame({'Bitcoin': [50, 50, 50, 50, 50, 50, 50, 50, 50, 50]})
    mock_pytrends.interest_over_time.return_value = mock_df

    signal = satellite_analyzer.get_satellite_signal('bitcoin')
    assert signal == 0.0

    # Check cache
    assert 'bitcoin' in satellite_analyzer.cache
    assert satellite_analyzer.cache['bitcoin']['signal'] == 0.0

def test_signal_generation_fomo_bearish(satellite_analyzer, mock_trend_req):
    mock_pytrends = mock_trend_req.return_value
    # Z-score high (last value huge)
    data = [10] * 20 + [100] # Mean ~14, Std ~19, Last=100 -> Z ~ 4.5
    mock_df = pd.DataFrame({'Bitcoin': data})
    mock_pytrends.interest_over_time.return_value = mock_df

    signal = satellite_analyzer.get_satellite_signal('bitcoin')
    assert signal == -1.0

def test_signal_generation_value_bullish(satellite_analyzer, mock_trend_req):
    mock_pytrends = mock_trend_req.return_value
    # Z-score low (last value tiny compared to history)
    data = [100] * 20 + [10] # Mean ~95, Std ~19, Last=10 -> Z ~ -4.4
    mock_df = pd.DataFrame({'Bitcoin': data})
    mock_pytrends.interest_over_time.return_value = mock_df

    signal = satellite_analyzer.get_satellite_signal('bitcoin')
    assert signal == 0.5

def test_caching_logic(satellite_analyzer, mock_trend_req):
    mock_pytrends = mock_trend_req.return_value
    mock_df = pd.DataFrame({'Bitcoin': [50] * 10})
    mock_pytrends.interest_over_time.return_value = mock_df

    # First call
    satellite_analyzer.get_satellite_signal('bitcoin')
    assert mock_pytrends.interest_over_time.call_count == 1

    # Second call (should be cached)
    satellite_analyzer.get_satellite_signal('bitcoin')
    assert mock_pytrends.interest_over_time.call_count == 1
