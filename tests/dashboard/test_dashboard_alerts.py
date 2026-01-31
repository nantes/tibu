import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from src.dashboard.utils import check_stability_and_alert

class TestDashboardAlerts(unittest.TestCase):
    @patch('src.dashboard.utils.st')
    def test_alert_triggered_low_score(self, mock_st):
        data = {
            'Regime': ['Uptrend', 'Downtrend'],
            'Stability Score Numeric': [0.8, 0.3]
        }
        df = pd.DataFrame(data)

        check_stability_and_alert(df, threshold=0.5)

        mock_st.error.assert_called_once()
        args, _ = mock_st.error.call_args
        self.assertIn("Downtrend (0.30)", args[0])

    @patch('src.dashboard.utils.st')
    def test_no_alert_high_score(self, mock_st):
        data = {
            'Regime': ['Uptrend', 'Downtrend'],
            'Stability Score Numeric': [0.8, 0.6]
        }
        df = pd.DataFrame(data)

        check_stability_and_alert(df, threshold=0.5)

        mock_st.error.assert_not_called()

    @patch('src.dashboard.utils.st')
    def test_empty_df(self, mock_st):
        df = pd.DataFrame()
        check_stability_and_alert(df)
        mock_st.error.assert_not_called()

    @patch('src.dashboard.utils.st')
    def test_missing_column(self, mock_st):
        df = pd.DataFrame({'Regime': ['Uptrend']})
        check_stability_and_alert(df)
        mock_st.error.assert_not_called()

if __name__ == '__main__':
    unittest.main()
