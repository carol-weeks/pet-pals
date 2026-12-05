#!/usr/bin/env python3
"""Copy the game data from the desktop app (pet_pals.py) into mobile/www/data.js,
so the phone apps have the same pets, trivia, shop and quotes.
Run from the project folder: nix-shell shell.nix --run "python3 mobile/tools/export_data.py"
"""
import json
import os
import sys

root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, root)
import pet_pals as pp  # noqa: E402

data = {name: getattr(pp, name) for name in
        ["SPECIES", "STATS", "SHOP", "TRIVIA", "SCRAMBLE_WORDS", "HIDE_PLACES",
         "TALK_REPLIES", "WALK_EVENTS", "DAILY_QUOTES"]}
out = os.path.join(root, "mobile", "www", "data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("// Made by mobile/tools/export_data.py from pet_pals.py. Do not edit by hand.\n")
    f.write("window.PET_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
print("wrote", out)
