import unittest
from unittest.mock import patch
from src.narrative.analyzer import analyze_narratives

class TestNarrativeAnalyzer(unittest.TestCase):

    @patch('src.narrative.analyzer.news_fetcher.get_crypto_news')
    def test_analyze_narratives(self, mock_get_news):
        """Test that narratives are correctly counted and sorted."""
        # 1. Setup the mock
        # This function will be called by the analyzer for each narrative.
        # We configure it to return different results based on the query.
        def mock_side_effect(query, page_size):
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
        result = analyze_narratives(narratives_to_test)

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
