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

    def test_health_pass_requires_each_readback_and_one_depletion(self):
        from scripts.verify_pickup_runtime import health_hud_verified
        rows = [f"LogSDKPickupHUD: Display: SDK_HEALTH_HUD health={hp} text=HP: {hp} / 100"
                for hp in (100, 65, 30, 0)]
        signal = "LogBlueprintUserMessages: [AC_Health] UAB_HEALTH_DEPLETED"
        self.assertTrue(health_hud_verified(rows + [signal]))
        self.assertFalse(health_hud_verified(rows))
        self.assertFalse(health_hud_verified(rows[1:] + [signal]))
        self.assertFalse(health_hud_verified(rows + [signal, signal]))

    def test_exit_requires_locked_and_unlocked_results_and_win_hud(self):
        from scripts.verify_pickup_runtime import exit_verified
        rows = [
            "LogSDKPickupHUD: Display: SDK_EXIT_RESULT cores=0 open=0",
            "LogSDKPickupHUD: Display: SDK_SCORE_HUD cores=3 score=3 text=Cores: 3 / 3",
            "LogSDKPickupHUD: Display: SDK_EXIT_HUD STATE: WON",
            "LogSDKPickupHUD: Display: SDK_EXIT_RESULT cores=3 open=1",
        ]
        self.assertTrue(exit_verified(rows))
        self.assertFalse(exit_verified(rows[1:]))
        self.assertFalse(exit_verified(rows[:2] + rows[3:]))
