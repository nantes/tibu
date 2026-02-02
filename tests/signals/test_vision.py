import unittest
import pandas as pd
import numpy as np
from src.signals.vision import get_vision_signal, detect_triangles

class TestVisionSense(unittest.TestCase):
    def setUp(self):
        # Create a dummy context object
        class Context:
            pass
        self.context = Context()

    def test_find_extrema(self):
        # Simple sine wave
        x = np.linspace(0, 4*np.pi, 100)
        y = np.sin(x)
        df = pd.DataFrame({'close': y})
        self.context.price_df = df

        # We assume find_extrema works (it's not the target of refactor), but good to verify basic function
        # Calling get_vision_signal to ensure no crashes
        signal = get_vision_signal(self.context)
        # Signal depends on pattern, sine wave is just noise for patterns usually
        pass

    def test_detect_triangles_irregular_intervals_false_positive(self):
        """
        Test a scenario where irregular intervals cause a false positive in the current implementation.

        Scenario: Valleys rise very slowly over a long time (True Slope < 0.01).
        But if time is ignored, they look like they rise quickly (Range Slope > 0.01).
        """
        # Peaks are flat (Slope ~ 0)
        peaks = [(0, 200), (1000, 200), (2000, 200)]

        # Valleys rise very slowly
        # Slope = (102 - 100) / 2000 = 0.001.
        # Threshold for Ascending Triangle is valley_slope > 0.01.
        # So this should NOT be a triangle.
        valleys = [(500, 100), (1500, 101), (2500, 102)]

        # Current implementation uses range(3) -> Slope = (102-100)/2 = 1.0.
        # 1.0 > 0.01 -> DETECTS TRIANGLE (False Positive).

        signal = detect_triangles(peaks, valleys)

        # We expect the CURRENT buggy code to return 1 (Ascending Triangle)
        # We expect the FIXED code to return 0.
        # For now, let's assert what happens currently to confirm the bug,
        # or we can assert the CORRECT behavior and expect failure.
        # Since I'm supposed to write the test first, I will assert the CORRECT behavior,
        # so this test should FAIL initially.
        self.assertEqual(signal, 0, "Should not detect triangle with very slow slope (False Positive due to time ignorance)")

    def test_detect_triangles_irregular_intervals_false_negative(self):
        """
        Scenario: Valleys rise quickly over very short time (True Slope > 0.01).
        But indices are just 0,1,2. Wait, indices are always 0,1,2 in the bug.

        If we have:
        t=0, v=100
        t=1, v=110
        t=2, v=120

        True Slope = 20/2 = 10.
        Range Slope = 20/2 = 10.
        This doesn't break it. The bug exaggerates slope when time is compressed, and underestimates when time is expanded?

        Range is always 0,1,2.
        True Time is T0, T1, T2.

        Slope_Range = dY / dStep.
        Slope_Time = dY / dT.

        If dT >> dStep (Long time), Slope_Time << Slope_Range. (Exaggerated slope in bug).
        If dT << dStep (impossible, minimum dT is 1), so Slope_Time <= Slope_Range.

        So the bug always *overestimates* the slope (assuming step=1 is the minimum unit of time).
        Thus, the bug causes False Positives (detecting slopes that are actually too flat).
        """
        pass

    def test_double_top(self):
        # Create a Double Top pattern manually passing peaks
        peaks = [(10, 100), (20, 99.5)] # 0.5% diff, < 1% tolerance
        valleys = [(15, 90)]

        from src.signals.vision import detect_double_top_bottom
        signal = detect_double_top_bottom(peaks, valleys)
        self.assertEqual(signal, -1)

    def test_head_and_shoulders(self):
        # S1=90, H=100, S2=91
        peaks = [(10, 90), (20, 100), (30, 91)]
        valleys = []

        from src.signals.vision import detect_head_and_shoulders
        # 1/90 = 0.011, which is > 0.01 default tolerance.
        # So we must pass tolerance=0.02 to pass.
        signal = detect_head_and_shoulders(peaks, valleys, tolerance=0.02)
        self.assertEqual(signal, -1)

if __name__ == '__main__':
    unittest.main()
