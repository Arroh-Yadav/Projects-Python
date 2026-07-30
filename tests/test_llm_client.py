import unittest

import config
import analyzer
from llm_client import call_llm_or_local


class LLMClientTests(unittest.TestCase):
    def test_fallback_to_local_when_no_keys(self):
        # Temporarily unset any configured keys
        orig_gemini = getattr(config, "GEMINI_API_KEY", None)
        orig_openai = getattr(config, "OPENAI_API_KEY", None)
        try:
            config.GEMINI_API_KEY = None
            config.OPENAI_API_KEY = None
            res = call_llm_or_local("Python developer", "Looking for Python developer")
            self.assertIsInstance(res, analyzer.AnalysisResult)
        finally:
            config.GEMINI_API_KEY = orig_gemini
            config.OPENAI_API_KEY = orig_openai


if __name__ == "__main__":
    unittest.main()
