import unittest

from scripts.verify_blueprint_runtime import EXPECTED_SIGNAL, summarize


class BlueprintRuntimeEvidenceTests(unittest.TestCase):
    def test_pass_requires_exact_blueprint_message_and_clean_shutdown(self):
        report = {"verification": dict(successful_pie_startup=True, stop_successful=True,
                                      no_runtime_errors_detected=True),
                  "log_telemetry": {"gameplay_events": ["generic score event"]}}
        self.assertFalse(summarize(report)["passed"])
        report["log_telemetry"]["gameplay_events"].append(
            "LogBlueprintUserMessages: [BP_SDK_Certification] " + EXPECTED_SIGNAL
        )
        self.assertTrue(summarize(report)["passed"])
        report["verification"]["stop_successful"] = False
        self.assertFalse(summarize(report)["passed"])
