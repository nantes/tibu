import unittest
from unittest.mock import patch
from src.narrative.analyzer import analyze_narratives, get_narrative_signal

class TestNarrativeAnalyzer(unittest.TestCase):

    def test_get_narrative_signal(self):
        """Test the narrative signal generation."""
        # Test BUY signal (one narrative is >50% dominant)
        buy_narratives = {'RWA': 2500, 'AI': 1500, 'DePIN': 500} # RWA is 2500/4500 = 55.5%
        self.assertEqual(get_narrative_signal(buy_narratives), 1)

        # Test NEUTRAL signal (no single narrative is dominant)
        neutral_narratives = {'RWA': 2000, 'AI': 1500, 'DePIN': 1000} # RWA is 2000/4500 = 44.4%
        self.assertEqual(get_narrative_signal(neutral_narratives), 0)

        # Test NEUTRAL signal (empty input)
        self.assertEqual(get_narrative_signal({}), 0)

    @patch('src.narrative.analyzer.news_fetcher.get_crypto_news')
    def test_analyze_narratives(self, mock_get_news):
        """Test that narratives are correctly counted and sorted."""
        # 1. Setup the mock
        # This function will be called by the analyzer for each narrative.
        # We configure it to return different results based on the query.
        def mock_side_effect(query, page_size, client=None):
            if query == 'AI':
                return {'articles': [], 'totalResults': 1500}
            elif query == 'RWA':
                return {'articles': [], 'totalResults': 2500}
            elif query == 'DePIN':
                return {'articles': [], 'totalResults': 500}
            else:
                return {'articles': [], 'totalResults': 0}

        mock_get_news.side_effect = mock_side_effect

        # 2. Call the function
        narratives_to_test = ['AI', 'RWA', 'DePIN']
        # The client object is not used in this test because get_crypto_news is mocked,
        # so we can pass None.
        result = analyze_narratives(narratives_to_test, client=None)

        # 3. Assertions
        self.assertIsInstance(result, dict)

        # Check that the counts are correct
        self.assertEqual(result.get('AI'), 1500)
        self.assertEqual(result.get('RWA'), 2500)
        self.assertEqual(result.get('DePIN'), 500)

        # Check that the result is sorted by count, descending
        # The keys should be in the order RWA, AI, DePIN
        self.assertEqual(list(result.keys()), ['RWA', 'AI', 'DePIN'])

if __name__ == '__main__':
    unittest.main()
