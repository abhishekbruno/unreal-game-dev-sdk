import unittest

from scripts.verify_pickup_runtime import score_hud_verified


class ScoreHudEvidenceTests(unittest.TestCase):
    def test_requires_exact_score_and_widget_readback(self):
        before = "LogSDKPickupHUD: Display: SDK_SCORE_HUD cores=0 score=0 text=Cores: 0 / 3"
        after = "LogSDKPickupHUD: Display: SDK_SCORE_HUD cores=1 score=1 text=Cores: 1 / 3"
        self.assertTrue(score_hud_verified([before, after]))
        self.assertFalse(score_hud_verified([before]))
        self.assertFalse(score_hud_verified([after]))
        self.assertFalse(score_hud_verified([before, after.replace("score=1", "score=0")]))
        self.assertFalse(score_hud_verified([before, after, after]))
