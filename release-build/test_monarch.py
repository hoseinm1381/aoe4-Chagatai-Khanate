import importlib.util
import json
import unittest

import build
import monarch


class MonarchTests(unittest.TestCase):
    def test_revision(self):
        with self.assertRaisesRegex(ValueError, "Wrong dispatcher revision"):
            monarch.patch_script(b"unrecognized dispatcher")

    def test_declaration(self):
        pin = monarch.PATCH["dispatcher"]
        doc = dict(schema="garrison.civilizations/v1", owner=build.RECIPE["owner"], scripts=[pin])
        result = json.loads(monarch.patch_declaration(json.dumps(doc).encode()))
        doc["scripts"] = [dict(pin, sha256=monarch.PATCH["members"][pin["member"]])]
        self.assertEqual(result, doc)
        with self.assertRaisesRegex(ValueError, "Wrong script binding"):
            monarch.patch_declaration(json.dumps(result).encode())

    @unittest.skipUnless(importlib.util.find_spec("lupa"), "Install lupa for the Lua 5.3 test")
    def test_dominion_lookup(self):
        from lupa.lua53 import LuaRuntime

        lua = LuaRuntime()
        source = (build.HERE / "dominion.scar").read_text(encoding="utf-8")
        install = lua.execute("return function(resourceRace, squads)\n" + source + "\nend")
        race = build.RECIPE["owner"] + ":" + build.RECIPE["id"]
        squads = lua.table()
        install(race, squads)
        self.assertIsNone(lua.globals().Regicide_GetSquad)
        self.assertEqual(len(squads), 0)
        lua.execute("""
            function Regicide_GetSquad(race, kind) return race, kind end
            function BP_GetSquadBlueprint(name) return name end
        """)
        install(race, squads)
        lookup = lua.globals().Regicide_GetSquad
        monarch = "unit_king_1_mon"
        self.assertEqual(lookup(race, "king"), monarch)
        self.assertEqual(list(squads.values()), [monarch])
        for other in ("english", "other:" + build.RECIPE["id"], build.RECIPE["id"]):
            self.assertEqual(lookup(other, "king"), (other, "king"))
        self.assertEqual(lookup(race, "scout"), (race, "scout"))


if __name__ == "__main__":
    unittest.main()
