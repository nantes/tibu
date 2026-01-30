import unittest
from unittest.mock import MagicMock, patch
import time
from src.utils.performance_monitor import PerformanceMonitor

class TestPerformanceMonitor(unittest.TestCase):

    @patch('src.utils.performance_monitor.psutil.Process')
    @patch('src.utils.performance_monitor.os.getpid')
    def test_initialization(self, mock_getpid, mock_process_cls):
        mock_getpid.return_value = 12345
        mock_process = MagicMock()
        mock_process_cls.return_value = mock_process

        pm = PerformanceMonitor()

        mock_process_cls.assert_called_with(12345)
        # Verify priming call happened (it might happen in __init__)
        mock_process.cpu_percent.assert_called()
        self.assertEqual(pm.timers, {})

    @patch('src.utils.performance_monitor.psutil.Process')
    def test_timer(self, mock_process_cls):
        pm = PerformanceMonitor()
        pm.start_timer('test_key')
        self.assertIn('test_key', pm.timers)

        time.sleep(0.1)
        duration = pm.stop_timer('test_key')

        self.assertGreaterEqual(duration, 0.1)
        self.assertNotIn('test_key', pm.timers)

        # Test stopping non-existent timer
        duration_empty = pm.stop_timer('non_existent')
        self.assertEqual(duration_empty, 0.0)

    @patch('src.utils.performance_monitor.psutil.Process')
    def test_get_resource_usage(self, mock_process_cls):
        mock_process = MagicMock()
        mock_process_cls.return_value = mock_process

        # Setup return values
        mock_process.cpu_percent.return_value = 15.5
        mock_memory_info = MagicMock()
        mock_memory_info.rss = 104857600 # 100 MB
        mock_process.memory_info.return_value = mock_memory_info

        pm = PerformanceMonitor()
        cpu, mem = pm.get_resource_usage()

        self.assertEqual(cpu, 15.5)
        self.assertEqual(mem, 100.0)

    @patch('src.utils.performance_monitor.logger')
    @patch('src.utils.performance_monitor.psutil.Process')
    def test_log_performance(self, mock_process_cls, mock_logger):
        mock_process = MagicMock()
        mock_process_cls.return_value = mock_process
        mock_process.cpu_percent.return_value = 10.0
        mock_process.memory_info.return_value.rss = 50 * 1024 * 1024 # 50MB

        pm = PerformanceMonitor()
        pm.log_performance("TestContext", duration=1.2345)

        mock_logger.info.assert_called_with("PERF [TestContext] - CPU: 10.0%, Mem: 50.0MB, Time: 1.2345s")

        pm.log_performance("NoDuration")
        mock_logger.info.assert_called_with("PERF [NoDuration] - CPU: 10.0%, Mem: 50.0MB")

if __name__ == '__main__':
    unittest.main()
