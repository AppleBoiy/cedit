"""Unit tests for games/hades_suite.py - the Hades / Hades II Editor Suite's fields and rules, without Qt
(the suite window and hub's cedit plugin both use them)."""
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))

from test_hades import create_synthetic_sgb1  # noqa: E402

from cedit.games import hades2, hades_suite  # noqa: E402


def load():
    return hades2.PROFILE.loads(create_synthetic_sgb1(resources={"MetaCurrency": 664.0, "GiftPoints": 3.0}))


class TestHadesSuite(unittest.TestCase):
    def test_every_field_is_read(self):
        values = hades_suite.read_fields(load())
        self.assertEqual(set(values), {f[0] for f in hades_suite.fields()})
        self.assertEqual(values["MetaCurrency"], 664)
        self.assertEqual(values["Health"], 2000)
        self.assertEqual(values["ChanneledCast"], {"level": 1, "unlocked": False})

    def test_a_resource_write_keeps_lifetime_viewed_and_nectar_aliases(self):
        data = load()
        hades_suite.write_fields(data, {"MetaCurrency": 5000, "GiftPoints": 12})
        gs = data["_luabin"][0]["GameState"]
        self.assertEqual(gs["Resources"]["MetaCurrency"], 5000.0)
        self.assertEqual(gs["LifetimeResourcesGained"]["MetaCurrency"], 5000.0)
        self.assertTrue(gs["ResourcesViewed"]["MetaCurrency"])
        self.assertEqual(gs["Resources"]["GiftPointsCommon"], 12.0)
        self.assertIs(data["Resources"], gs["Resources"])
        hades_suite.write_fields(data, {"MetaCurrency": 10})
        self.assertEqual(gs["LifetimeResourcesGained"]["MetaCurrency"], 5000.0)   # lifetime never goes down

    def test_aspect_rank_round_trips_through_unlock_flags(self):
        data = load()
        hades_suite.write_fields(data, {"StaffClearCastAspect": 4})
        gs = data["_luabin"][0]["GameState"]
        self.assertTrue(gs["WeaponsUnlocked"]["StaffClearCastAspect4"])
        self.assertFalse(gs["WeaponsUnlocked"]["StaffClearCastAspect5"])
        self.assertEqual(hades_suite.read_fields(data)["StaffClearCastAspect"], 4)

    def test_saved_values_survive_a_save(self):
        data = load()
        hades_suite.write_fields(data, {"ChanneledCast": {"level": 3, "unlocked": True}, "Location": " Hub ", "EasyMode": True})
        again = hades2.PROFILE.loads(hades2.PROFILE.dumps(data))
        values = hades_suite.read_fields(again)
        self.assertEqual(values["ChanneledCast"], {"level": 3, "unlocked": True})
        self.assertEqual(values["Location"], "Hub")
        self.assertTrue(values["EasyMode"])

    def test_presets_stop_at_each_fields_maximum(self):
        values = hades_suite.read_fields(load())
        values["OreFSilver"] = 995
        out = hades_suite.apply_preset(values, "materials")
        self.assertEqual(out["OreFSilver"], 999)
        self.assertEqual(out["MetaCurrency"], values["MetaCurrency"])     # currencies aren't materials
        self.assertEqual(hades_suite.apply_preset(values, "currencies")["MetaCurrency"], 1664)
        self.assertTrue(all(v == {"level": 3, "unlocked": True}
                            for k, v in hades_suite.apply_preset(values, "arcana").items()
                            if isinstance(v, dict)))
        self.assertEqual(hades_suite.apply_preset(values, "relationships")["NPC_Hecate_01"], 10)


if __name__ == "__main__":
    unittest.main()
