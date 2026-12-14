import unittest
from unittest.mock import patch, Mock
import launcher


class LaunchTests(unittest.TestCase):
    @patch("launcher.subprocess.Popen")
    def test_exit(self, spawn):
        spawn.return_value.poll.return_value = 1
        with self.assertRaises(RuntimeError):
            launcher.launch(".", "app_hub.py", [])
        self.assertEqual(spawn.call_args.args[0][1:3], ["-m", "streamlit"])

    @patch("launcher.http.client.HTTPConnection")
    def test_health_and_exit(self, connection):
        connection.return_value.getresponse.return_value.status = 200
        process = Mock()
        process.poll.return_value = None
        self.assertTrue(launcher.running((process, 8502)))
        process.poll.return_value = 1
        self.assertFalse(launcher.running((process, 8502)))
