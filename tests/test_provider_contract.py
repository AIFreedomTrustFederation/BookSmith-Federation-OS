import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest

spec = importlib.util.spec_from_file_location("provider_contract", Path(__file__).resolve().parents[1] / "scripts/provider_contract.py")
provider = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = provider
spec.loader.exec_module(provider)

class ProviderTests(unittest.TestCase):
    def test_success_is_not_acceptance(self):
        result = provider.invoke([sys.executable, "-c", "pass"], ".")
        self.assertEqual(result.status, "executed")
        self.assertIn("verification required", result.detail)

    def test_nonzero(self):
        self.assertEqual(provider.invoke([sys.executable, "-c", "raise SystemExit(2)"], ".").status, "failed")

    def test_unavailable_and_recovery(self):
        def missing(*args, **kwargs):
            raise FileNotFoundError()
        self.assertEqual(provider.invoke(["missing"], ".", runner=missing).status, "unavailable")
        self.assertEqual(provider.invoke([sys.executable, "-c", "pass"], ".").status, "executed")

    def test_timeout(self):
        def expired(*args, **kwargs):
            raise subprocess.TimeoutExpired("provider", 1)
        self.assertEqual(provider.invoke(["provider"], ".", runner=expired).status, "timeout")
