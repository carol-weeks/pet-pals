#!/usr/bin/env python3
"""Pet Pals - an accessible pet simulator for blind and sighted players.

GTK3 app. Every control has a screen-reader name, everything works from the
keyboard, and messages can be spoken aloud with espeak-ng.
Copyright (C) 2026 carol. Licensed under the GNU AGPL v3 or later.
"""
import json
import os
import random
import shutil
import subprocess
import datetime
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

import app_voices  # noqa: E402

APP_NAME = "Pet Pals"
SAVE_DIR = os.path.join(GLib.get_user_data_dir(), "pet-pals")
SAVE_FILE = os.path.join(SAVE_DIR, "save.json")
TICK_SECONDS = 60          # how often needs change while the app is open
MAX_OFFLINE_TICKS = 120    # pets do not starve while you are away

# --------------------------------------------------------------------------
# Game data
# --------------------------------------------------------------------------
SPECIES = {
    "Dog": {"emoji": "🐶", "sound": "Woof woof!", "food": "Bacon Bites",
            "tricks": ["sit", "shake paws", "roll over", "play dead", "spin"],
            "about": "Loyal and playful. Loves walks and fetch."},
    "Cat": {"emoji": "🐱", "sound": "Meow!", "food": "Tuna",
            "tricks": ["high five", "jump through a hoop", "sit", "spin", "come when called"],
            "about": "Curious and cuddly. Loves naps and string toys."},
    "Bunny": {"emoji": "🐰", "sound": "Thump thump!", "food": "Carrots",
              "tricks": ["binky jump", "spin", "stand up tall", "come when called", "hop over a stick"],
              "about": "Soft and gentle. Does happy jumps called binkies."},
    "Hamster": {"emoji": "🐹", "sound": "Squeak!", "food": "Sunflower Seeds",
                "tricks": ["run the wheel", "stand up", "spin", "climb the ladder", "stuff cheeks"],
                "about": "Tiny and busy. Stuffs food in its cheeks."},
    "Parrot": {"emoji": "🦜", "sound": "Hello! Pretty bird!", "food": "Fruit Mix",
               "tricks": ["say hello", "wave", "whistle a song", "dance", "fly to your hand"],
               "about": "Bright and chatty. Can learn to talk."},
    "Turtle": {"emoji": "🐢", "sound": "...a slow, happy blink.", "food": "Leafy Greens",
               "tricks": ["peek out", "slow race", "swim a lap", "stretch neck", "nap in the sun"],
               "about": "Calm and wise. Takes life slow and steady."},
    "Goldfish": {"emoji": "🐠", "sound": "Blub blub!", "food": "Fish Flakes",
                 "tricks": ["swim through a hoop", "follow your finger", "blow bubbles", "spin", "zoom"],
                 "about": "Shiny and peaceful. Loves bubbles."},
    "Horse": {"emoji": "🐴", "sound": "Neigh!", "food": "Apples",
              "tricks": ["bow", "trot", "jump a fence", "nod yes", "shake head no"],
              "about": "Strong and kind. Loves running in fields."},
    "Hedgehog": {"emoji": "🦔", "sound": "Huff huff!", "food": "Mealworms",
                 "tricks": ["roll into a ball", "sniff around", "spin", "come when called", "wiggle nose"],
                 "about": "Small and spiky but very sweet."},
    "Pig": {"emoji": "🐷", "sound": "Oink oink!", "food": "Corn",
            "tricks": ["sit", "spin", "push a ball", "jump", "bow"],
            "about": "Very smart. Loves mud baths and belly rubs."},
    "Dragon": {"emoji": "🐉", "sound": "Rawr! A puff of warm smoke.", "food": "Spicy Peppers",
               "tricks": ["breathe a smoke ring", "fly a loop", "roar", "guard treasure", "spin"],
               "about": "A magical pet. Breathes smoke rings."},
    "Unicorn": {"emoji": "🦄", "sound": "A magical sparkly neigh!", "food": "Rainbow Oats",
                "tricks": ["make sparkles", "prance", "bow", "jump a rainbow", "glow"],
                "about": "A magical pet. Leaves sparkles everywhere."},
    # Rare pets: unlock them in the Pet Shop with coins.
    "Penguin": {"emoji": "🐧", "sound": "Squawk squawk!", "food": "Fresh Fish", "price": 60,
                "tricks": ["waddle dance", "belly slide", "flap wings", "bow", "swim a lap"],
                "about": "Rare pet. Waddles, slides on its belly and loves cold water."},
    "Fox": {"emoji": "🦊", "sound": "A happy little yip!", "food": "Berries", "price": 80,
            "tricks": ["pounce", "spin", "hide and peek", "sit", "high five"],
            "about": "Rare pet. Clever, quick and very playful."},
    "Panda": {"emoji": "🐼", "sound": "A soft happy bleat!", "food": "Bamboo", "price": 100,
              "tricks": ["somersault", "climb a tree", "wave", "roll over", "sit"],
              "about": "Rare pet. Gentle and silly, and loves to munch bamboo."},
    "Owl": {"emoji": "🦉", "sound": "Hoo hoo!", "food": "Mice Treats", "price": 120,
            "tricks": ["turn head around", "fly a circle", "blink slowly", "hoot a song", "land on your arm"],
            "about": "Rare pet. Wise and quiet. Can turn its head way around."},
}

STATS = [  # key, label shown to the player
    ("fullness", "Fullness"),
    ("thirst", "Water"),
    ("happiness", "Happiness"),
    ("energy", "Energy"),
    ("clean", "Cleanliness"),
    ("health", "Health"),
]

SHOP = [  # name, kind, price, effect
    ("Yummy Treat", "food", 5, {"fullness": 15, "happiness": 10}),
    ("Healthy Meal", "food", 8, {"fullness": 35, "health": 5}),
    ("Favorite Food", "food", 12, {"fullness": 40, "happiness": 20}),
    ("Birthday Cake", "food", 20, {"fullness": 30, "happiness": 35}),
    ("Squeaky Toy", "toy", 10, {"happiness": 20}),
    ("Bouncy Ball", "toy", 10, {"happiness": 20, "energy": -10}),
    ("Puzzle Toy", "toy", 15, {"happiness": 25}),
    ("Fruit Smoothie", "food", 10, {"fullness": 15, "thirst": 30, "happiness": 10}),
    ("Pizza Party", "food", 25, {"fullness": 50, "happiness": 30, "health": -5}),
    ("Chew Bone", "toy", 8, {"happiness": 15}),
    ("Feather Wand", "toy", 12, {"happiness": 20, "energy": -5}),
    ("Medicine", "care", 15, {"health": 40}),
    ("Bubble Shampoo", "care", 8, {"clean": 40, "happiness": 5}),
    ("Vitamins", "care", 12, {"health": 20, "energy": 10}),
    ("Energy Snack", "care", 10, {"energy": 35}),
    ("Water Bottle", "care", 6, {"thirst": 50}),
    ("Fancy Pet Bed", "care", 30, {"energy": 50, "happiness": 15}),
    ("Red Bow", "wear", 15, {}),
    ("Party Hat", "wear", 15, {}),
    ("Cool Sunglasses", "wear", 20, {}),
    ("Superhero Cape", "wear", 25, {}),
    ("Tiny Crown", "wear", 40, {}),
    ("Cozy Sweater", "wear", 20, {}),
    ("Bow Tie", "wear", 15, {}),
    ("Rain Boots", "wear", 18, {}),
    ("Wizard Hat", "wear", 30, {}),
]
SHOP_BY_NAME = {s[0]: s for s in SHOP}

TRIVIA = [
    ("How many legs does a spider have?", ["6", "8", "10", "4"], 1),
    ("What is a baby dog called?", ["Kitten", "Cub", "Puppy", "Foal"], 2),
    ("What is a baby cat called?", ["Kitten", "Kid", "Calf", "Chick"], 0),
    ("What is a baby horse called?", ["Lamb", "Foal", "Joey", "Piglet"], 1),
    ("What is a baby kangaroo called?", ["Cub", "Pup", "Joey", "Kit"], 2),
    ("Which animal is known for changing its skin color?", ["Chameleon", "Rabbit", "Horse", "Goldfish"], 0),
    ("What do bees make?", ["Milk", "Honey", "Silk", "Wax paper"], 1),
    ("What is the largest animal on Earth?", ["Elephant", "Blue whale", "Giraffe", "Shark"], 1),
    ("What is the tallest animal?", ["Giraffe", "Elephant", "Horse", "Camel"], 0),
    ("Which bird is famous for copying human words?", ["Owl", "Penguin", "Parrot", "Eagle"], 2),
    ("How do fish breathe underwater?", ["With lungs", "With gills", "Through their tail", "They hold their breath"], 1),
    ("What does a cat do when it is happy and relaxed?", ["Hiss", "Purr", "Bark", "Quack"], 1),
    ("Which animal has a shell it carries on its back?", ["Turtle", "Hamster", "Dog", "Parrot"], 0),
    ("What is the fastest land animal?", ["Lion", "Horse", "Cheetah", "Rabbit"], 2),
    ("A group of wolves is called a what?", ["Herd", "Pack", "School", "Flock"], 1),
    ("A group of fish is called a what?", ["School", "Pack", "Gaggle", "Troop"], 0),
    ("Which animal sleeps hanging upside down?", ["Bat", "Cat", "Pig", "Duck"], 0),
    ("What do caterpillars turn into?", ["Bees", "Butterflies or moths", "Spiders", "Worms"], 1),
    ("How many hearts does an octopus have?", ["1", "2", "3", "8"], 2),
    ("Which pet stores food in its cheeks?", ["Hamster", "Goldfish", "Turtle", "Parrot"], 0),
    ("What do you call a rabbit's happy jump and twist in the air?", ["A binky", "A flop", "A zoomie", "A hop-hop"], 0),
    ("Which animal is the symbol of slow and steady in a famous fable?", ["Rabbit", "Tortoise", "Fox", "Crow"], 1),
    ("What do pandas mostly eat?", ["Fish", "Bamboo", "Bananas", "Grass seeds"], 1),
    ("Which animal has black and white stripes?", ["Zebra", "Leopard", "Giraffe", "Lion"], 0),
    ("What is a male chicken called?", ["Hen", "Rooster", "Duckling", "Gander"], 1),
    ("Which sense do dogs use most to explore the world?", ["Taste", "Sight", "Smell", "Touch"], 2),
    ("How many legs does an insect have?", ["4", "6", "8", "10"], 1),
    ("Which animal can live in the hot desert and has a hump?", ["Camel", "Penguin", "Polar bear", "Seal"], 0),
    ("What animal is known as the king of the jungle?", ["Tiger", "Lion", "Elephant", "Gorilla"], 1),
    ("Which of these animals is a mammal?", ["Shark", "Dolphin", "Salmon", "Frog"], 1),
    ("Which of these is a reptile?", ["Frog", "Lizard", "Whale", "Rabbit"], 1),
    ("What do you call an animal that eats only plants?", ["Carnivore", "Herbivore", "Omnivore", "Predator"], 1),
    ("How should you help a pet stay healthy?", ["Never feed it", "Regular vet checkups", "Keep it in the dark", "Only give candy"], 1),
    ("Why should pets always have fresh water?", ["To stay hydrated and healthy", "To make bubbles", "To wash the floor", "It does not matter"], 0),
    ("Which animal says 'moo'?", ["Sheep", "Cow", "Goat", "Pig"], 1),
    ("What do penguins use their wings for?", ["Flying high", "Swimming", "Digging", "Climbing trees"], 1),
    ("Which animal has a long trunk?", ["Rhino", "Elephant", "Hippo", "Giraffe"], 1),
    ("Where does a bird lay its eggs?", ["In a burrow only", "In a nest", "In the ocean", "In a hive"], 1),
    ("What is a group of cows called?", ["Herd", "Swarm", "Pride", "Pod"], 0),
    ("Which animal is famous for building dams?", ["Otter", "Beaver", "Squirrel", "Raccoon"], 1),
    ("Which sea animal has eight arms?", ["Starfish", "Octopus", "Crab", "Jellyfish"], 1),
    ("A frog starts life as a what?", ["Caterpillar", "Tadpole", "Chick", "Larva bee"], 1),
    ("Which animal is the largest type of cat?", ["Lion", "Tiger", "Cheetah", "Jaguar"], 1),
    ("How do cats usually clean themselves?", ["They take baths", "They lick their fur", "They roll in sand", "They swim"], 1),
    ("What is a dog's wet nose good for?", ["Catching scents", "Drinking water", "Keeping warm", "Hearing"], 0),
]

SCRAMBLE_WORDS = ["puppy", "kitten", "rabbit", "hamster", "parrot", "turtle", "goldfish", "horse",
                  "pony", "dragon", "unicorn", "hedgehog", "piglet", "leash", "collar", "treat",
                  "bone", "whisker", "feather", "paws", "carrot", "brush", "blanket", "bubble"]

HIDE_PLACES = ["under the bed", "behind the couch", "in the closet", "inside a box",
               "under the table", "behind the curtain", "in the laundry basket", "under a blanket"]

TALK_REPLIES = [
    "{name} tilts {their} head and listens to every word.",
    "{name} says: {sound}",
    "{name} snuggles closer while you talk.",
    "{name} seems to understand you completely.",
    "{name} answers with a happy wiggle.",
    "{name} blinks slowly. That means I love you.",
]

WALK_EVENTS = [
    "You found a shiny coin on the path! You get 3 coins.",
    "{name} made a new friend at the park.",
    "{name} sniffed every flower along the way.",
    "A gentle breeze blew by. {name} loved it.",
    "You both listened to the birds singing.",
    "{name} splashed in a little puddle.",
]


# One quote a day, picked by the date. Unsigned sayings are Pet Pals originals.
DAILY_QUOTES = [
    ("Dogs are not our whole life, but they make our lives whole.", "Roger Caras"),
    ("The dog is the only thing on earth that loves you more than you love yourself.", "Josh Billings"),
    ("Until one has loved an animal, a part of one's soul remains unawakened.", "Anatole France"),
    ("A happy pet starts with a kind friend. That friend is you!", None),
    ("A wagging tail says more than a thousand words.", None),
    ("Purrs are a cat's way of saying thank you.", None),
    ("Slow and steady, like a turtle, still gets you there.", None),
    ("Be as curious as a kitten and as brave as a lion.", None),
    ("Every pet is a teacher. They teach us patience, kindness and love.", None),
    ("A bunny's happy jump is called a binky. Do a happy jump today!", None),
    ("Fresh water, good food, and lots of love: the three best gifts for a pet.", None),
    ("Even the smallest hamster has the biggest heart.", None),
    ("Parrots remind us that kind words are worth repeating.", None),
    ("Like a goldfish, take time to just float and relax.", None),
    ("A horse runs free; let your imagination run free too.", None),
    ("Hedgehogs are spiky outside and soft inside. So are many people!", None),
    ("Pigs are some of the smartest animals. Keep learning every day!", None),
    ("Dragons and unicorns live in stories, and stories live in you.", None),
    ("A walk with a friend is never too long.", None),
    ("Animals don't care what you look like, only how you treat them.", None),
    ("Take care of your pet, and your pet will take care of your heart.", None),
    ("Be the person your pet thinks you are.", None),
    ("A good nap fixes almost everything. Just ask a cat.", None),
    ("Owls teach us to stop and listen before we speak.", None),
    ("Ants work together to do big things. Teamwork wins!", None),
    ("An elephant never forgets a friend. Be a friend worth remembering.", None),
    ("Butterflies were caterpillars first. Growing takes time.", None),
    ("Dolphins play every day. Make time for fun!", None),
    ("Penguins huddle together to stay warm. Stick together with the ones you love.", None),
    ("Bees visit one flower at a time. Big jobs get done one step at a time.", None),
    ("Every day with a pet is a good day.", None),
]


def quote_of_the_day(day=None):
    day = day or datetime.date.today()
    text, who = DAILY_QUOTES[day.toordinal() % len(DAILY_QUOTES)]
    return f"“{text}”" + (f" — {who}" if who else "")


def clamp(v):
    return max(0, min(100, int(round(v))))


def level_word(v):
    if v >= 80:
        return "great"
    if v >= 60:
        return "good"
    if v >= 40:
        return "okay"
    if v >= 20:
        return "low"
    return "very low"


def pronouns(pet):
    """he/she words for the pet, so messages match the gender the owner chose."""
    if pet and pet.get("gender") == "girl":
        w = {"they": "she", "them": "her", "their": "her", "are": "is"}
    elif pet and pet.get("gender") == "boy":
        w = {"they": "he", "them": "him", "their": "his", "are": "is"}
    else:
        w = {"they": "they", "them": "them", "their": "their", "are": "are"}
    w.update({k.capitalize(): v.capitalize() for k, v in list(w.items())})
    return w


def new_pet(name, species, gender="girl"):
    return {
        "name": name, "species": species, "gender": gender, "born": time.time(),
        "fullness": 80, "thirst": 80, "happiness": 80, "energy": 80, "clean": 80, "health": 100,
        "xp": 0, "level": 1, "tricks": [], "wearing": None, "asleep": False,
    }


# --------------------------------------------------------------------------
# Speech and accessibility helpers
# --------------------------------------------------------------------------
class Speaker:
    def __init__(self):
        self.exe = shutil.which("espeak-ng") or shutil.which("espeak")
        self.proc = None
        self.rate = 165

    def say(self, text):
        if not self.exe:
            return
        self.stop()
        try:
            self.proc = app_voices.start(text, self.rate)
        except OSError:
            self.proc = None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
        self.proc = None


def screen_reader_running():
    try:
        return subprocess.run(["pgrep", "-x", "orca"], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False


def name_widget(widget, name, description=None):
    acc = widget.get_accessible()
    if acc is not None:
        acc.set_name(name)
        if description:
            acc.set_description(description)
    if not isinstance(widget, Gtk.Notebook):
        widget.set_tooltip_text(description or name)
    return widget


def big_button(label, tip, callback, *args):
    btn = Gtk.Button.new_with_mnemonic(label)
    btn.get_style_context().add_class("big")
    name_widget(btn, label.replace("_", ""), tip)
    btn.connect("clicked", lambda _b: callback(*args))
    return btn


CSS = b"""
window, dialog { background-color: #fff8ec; }
label { color: #1d1d1d; }
.title { font-size: 26px; font-weight: bold; color: #4a2a00; }
.petface { font-size: 110px; }
.status { font-size: 20px; font-weight: bold; color: #003d73; padding: 8px; }
.big { font-size: 18px; padding: 10px 14px; }
.question { font-size: 22px; font-weight: bold; }
.quote { font-size: 18px; font-style: italic; color: #5a3d00; }
tooltip, tooltip * { color: #ffffff; }
.contrast .quote { color: #ffffff; }
button:focus { outline: 4px solid #ff7a00; outline-offset: 2px; }
levelbar block.filled, levelbar block.high { background-color: #2e8b57; }
levelbar block.low { background-color: #d32f2f; }
levelbar trough { min-height: 20px; }
.contrast window, .contrast dialog { background-color: #000000; }
.contrast label, .contrast button label { color: #ffff00; }
.contrast button { background-image: none; background-color: #000000; border: 3px solid #ffff00; }
.contrast .status { color: #00ffff; }
"""


# --------------------------------------------------------------------------
# Main window
# --------------------------------------------------------------------------
class PetPals(Gtk.Window):
    def __init__(self):
        super().__init__(title=APP_NAME)
        self.set_default_size(980, 760)
        self.set_icon_name("face-smile")
        self.speaker = Speaker()
        self.data = self.load()
        self.connect("delete-event", self.on_quit)
        self.connect("key-press-event", self.on_key)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.apply_text_settings()

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, border_width=10)
        self.add(outer)

        self.status = Gtk.Label(label="Welcome to Pet Pals!", xalign=0, wrap=True, selectable=True)
        self.status.get_style_context().add_class("status")
        name_widget(self.status, "Latest message")
        acc = self.status.get_accessible()
        try:
            from gi.repository import Atk
            acc.set_role(Atk.Role.NOTIFICATION)
        except Exception:
            pass

        self.notebook = Gtk.Notebook()
        name_widget(self.notebook, "Pet Pals sections",
                    "Use Control Page Down and Control Page Up to change sections")
        outer.pack_start(self.notebook, True, True, 0)
        outer.pack_start(self.status, False, False, 0)

        self.build_home_tab()
        self.build_care_tab()
        self.build_play_tab()
        self.build_games_tab()
        self.build_shop_tab()
        self.build_pets_tab()
        self.build_settings_tab()

        self.show_all()
        GLib.timeout_add_seconds(TICK_SECONDS, self.on_tick)
        GLib.idle_add(self.startup)

    # ---------------- save and load ----------------
    def load(self):
        data = {"pets": [], "active": 0, "coins": 30,
                "inventory": {"Yummy Treat": 2, "Squeaky Toy": 1}, "owned_wear": [],
                "speech": None, "large_text": False, "unlocked": [], "contrast": False,
                "last_tick": time.time(), "trivia_best": 0,
                "streak": 0, "best_streak": 0, "last_visit": None}
        try:
            with open(SAVE_FILE, encoding="utf-8") as f:
                data.update(json.load(f))
        except (OSError, ValueError):
            pass
        if data["speech"] is None:
            data["speech"] = not screen_reader_running()
        # Needs change a little while you are away (but never too much).
        ticks = int((time.time() - data.get("last_tick", time.time())) // TICK_SECONDS)
        for _ in range(min(max(ticks, 0), MAX_OFFLINE_TICKS) // 3):
            for pet in data["pets"]:
                self.decay(pet)
        data["last_tick"] = time.time()
        return data

    def save(self):
        self.data["last_tick"] = time.time()
        os.makedirs(SAVE_DIR, exist_ok=True)
        tmp = SAVE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, SAVE_FILE)

    # ---------------- helpers ----------------
    @property
    def pet(self):
        pets = self.data["pets"]
        if not pets:
            return None
        self.data["active"] = min(self.data["active"], len(pets) - 1)
        return pets[self.data["active"]]

    def say(self, text, speak=True):
        """Show a message, tell the screen reader, and speak it if speech is on."""
        self.status.set_text(text)
        acc = self.status.get_accessible()
        if acc is not None:
            acc.set_description(text)
            announce = getattr(acc, "announce", None)
            if announce:
                try:
                    announce(text)
                except Exception:
                    pass
        if speak and self.data.get("speech"):
            self.speaker.say(text)

    def need_pet(self):
        if self.pet is None:
            self.say("You do not have a pet yet. Go to the Pets section to adopt one.")
            self.notebook.set_current_page(5)
            return False
        if self.pet.get("asleep"):
            self.say(f"{self.pet['name']} is sleeping. Press Wake Up on the Care page first.")
            return False
        return True

    def change(self, effects, xp=0):
        pet = self.pet
        for k, v in effects.items():
            pet[k] = clamp(pet[k] + v)
        if xp:
            self.add_xp(xp)
        self.refresh()
        self.save()

    def add_xp(self, amount):
        pet = self.pet
        pet["xp"] += amount
        while pet["xp"] >= pet["level"] * 50:
            pet["xp"] -= pet["level"] * 50
            pet["level"] += 1
            self.data["coins"] += 10
            GLib.timeout_add(2500, lambda lv=pet["level"], n=pet["name"]:
                             self.say(f"Level up! {n} is now level {lv}. You earned 10 bonus coins.") and False)

    def add_coins(self, n):
        self.data["coins"] += n
        self.refresh()
        self.save()

    def age_text(self, pet):
        days = int((time.time() - pet["born"]) // 86400)
        return "born today" if days == 0 else f"{days} day{'s' if days != 1 else ''} old"

    def mood(self, pet):
        if pet.get("asleep"):
            return "sleeping peacefully 💤"
        low = [label for key, label in STATS if pet[key] < 25]
        if pet["health"] < 30:
            return "feeling sick 🤒"
        if low:
            return "in need of help with " + ", ".join(low).lower()
        avg = sum(pet[k] for k, _ in STATS) / len(STATS)
        if avg >= 80:
            return "super happy 😄"
        if avg >= 60:
            return "happy 🙂"
        return "doing okay 😐"

    def summary(self):
        pet = self.pet
        if pet is None:
            return "You have no pet yet. Open the Pets section to adopt one."
        g = f"a {pet['gender']} " if pet.get("gender") else ""
        parts = [f"{pet['name']}, {g}{pet['species']}, level {pet['level']}, {self.age_text(pet)}, "
                 f"is {self.mood(pet)}."]
        parts += [f"{label} {pet[key]} percent, {level_word(pet[key])}." for key, label in STATS]
        if pet.get("wearing"):
            parts.append(f"Wearing a {pet['wearing']}.")
        others = [p["name"] for p in self.data["pets"] if p is not pet
                  and not p.get("asleep") and any(p[k] < 25 for k, _ in STATS)]
        if others:
            parts.append("Your other pets needing help: " + ", ".join(others) + ".")
        parts.append(f"You have {self.data['coins']} coins.")
        return " ".join(parts)

    # ---------------- Home tab ----------------
    def build_home_tab(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=12)
        self.title = Gtk.Label(xalign=0.5)
        self.title.get_style_context().add_class("title")
        self.face = Gtk.Label(xalign=0.5)
        self.face.get_style_context().add_class("petface")
        self.mood_label = Gtk.Label(xalign=0.5, wrap=True)
        self.mood_label.get_style_context().add_class("question")
        box.pack_start(self.title, False, False, 0)
        box.pack_start(self.face, False, False, 0)
        box.pack_start(self.mood_label, False, False, 0)

        grid = Gtk.Grid(column_spacing=12, row_spacing=8, margin_start=40, margin_end=40)
        self.bars = {}
        for row, (key, label) in enumerate(STATS):
            lab = Gtk.Label(label=label, xalign=0)
            bar = Gtk.LevelBar(hexpand=True)
            bar.set_min_value(0)
            bar.set_max_value(100)
            for mark in ("low", "high", "full"):
                bar.remove_offset_value(mark)
            bar.add_offset_value("low", 25)
            bar.add_offset_value("high", 100)
            val = Gtk.Label(xalign=1, width_chars=5)
            lab.set_mnemonic_widget(bar)
            grid.attach(lab, 0, row, 1, 1)
            grid.attach(bar, 1, row, 1, 1)
            grid.attach(val, 2, row, 1, 1)
            self.bars[key] = (bar, val, label)
        box.pack_start(grid, False, False, 6)

        self.coins_label = Gtk.Label(xalign=0.5)
        self.coins_label.get_style_context().add_class("question")
        box.pack_start(self.coins_label, False, False, 0)
        self.streak_label = Gtk.Label(xalign=0.5)
        self.streak_label.get_style_context().add_class("question")
        box.pack_start(self.streak_label, False, False, 0)
        self.quote_label = Gtk.Label(xalign=0.5, wrap=True, justify=Gtk.Justification.CENTER,
                                     selectable=True, max_width_chars=70)
        self.quote_label.get_style_context().add_class("quote")
        box.pack_start(self.quote_label, False, False, 4)

        row = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        row.pack_start(big_button("_Read status aloud", "Hear how your pet is doing. Shortcut F5",
                                  lambda: self.say(self.summary())), False, False, 0)
        row.pack_start(big_button("Daily _quote and streak", "Hear today's animal quote and your streak. Shortcut F7",
                                  self.read_daily), False, False, 0)
        row.pack_start(big_button("S_witch pet", "Choose which of your pets to play with", self.switch_pet),
                       False, False, 0)
        row.pack_start(big_button("He_lp", "How to play. Shortcut F1", self.show_help), False, False, 0)
        box.pack_start(row, False, False, 6)
        self.add_page(box, "_Home")

    def add_page(self, widget, title):
        lab = Gtk.Label.new_with_mnemonic(title)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(widget)
        self.notebook.append_page(scroll, lab)

    def button_page(self, title, heading, buttons):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=14)
        h = Gtk.Label(label=heading, xalign=0, wrap=True)
        h.get_style_context().add_class("title")
        box.pack_start(h, False, False, 0)
        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3,
                           column_spacing=10, row_spacing=10, homogeneous=True)
        for b in buttons:
            flow.add(b)
        # Let Tab move straight between buttons instead of FlowBox cells.
        for child in flow.get_children():
            child.set_can_focus(False)
        box.pack_start(flow, False, False, 0)
        self.add_page(box, title)
        return box

    # ---------------- Care tab ----------------
    def build_care_tab(self):
        b = big_button
        self.sleep_btn = b("_Nap time / Wake up", "Put your pet to bed or wake it up", self.toggle_sleep)
        self.button_page("_Care", "Take care of your pet", [
            b("_Feed", "Choose food for your pet", self.feed),
            b("Give _water", "Fill the water bowl", self.water),
            b("_Bath time", "Give your pet a bath", self.bath),
            b("B_rush fur", "Brush and groom your pet", self.brush),
            self.sleep_btn,
            b("Clean the h_ouse", "Clean your pet's bed and bowls", self.clean_home),
            b("Give _medicine", "Use medicine from your bag", self.medicine),
            b("_Visit the vet", "Checkup at the vet. Costs 15 coins", self.vet),
            b("Chec_k-up report", "Hear every need of your pet", lambda: self.say(self.summary())),
        ])

    def feed(self):
        if not self.need_pet():
            return
        pet = self.pet
        foods = [("Basic Kibble (free)", None)]
        for item, count in self.data["inventory"].items():
            if count > 0 and SHOP_BY_NAME.get(item, (0, ""))[1] == "food":
                foods.append((f"{item} (you have {count})", item))
        choice = self.choose("Feed " + pet["name"], f"What should {pet['name']} eat?", [f[0] for f in foods])
        if choice is None:
            return
        item = foods[choice][1]
        if pet["fullness"] >= 95:
            self.say(f"{pet['name']} is too full to eat right now.")
            return
        if item is None:
            self.change({"fullness": 20}, xp=2)
            self.say(f"Crunch crunch. {pet['name']} ate some kibble.")
        else:
            self.data["inventory"][item] -= 1
            effects = dict(SHOP_BY_NAME[item][3])
            self.change(effects, xp=5)
            fav = SPECIES[pet["species"]]["food"]
            extra = f" {pet['name']} pretends it is {fav}, {pronouns(pet)['their']} favorite!" if item == "Favorite Food" else ""
            self.say(f"Yum! {pet['name']} loved the {item}.{extra}")

    def water(self):
        if not self.need_pet():
            return
        self.change({"thirst": 40}, xp=2)
        self.say(f"Slurp slurp. {self.pet['name']} drank fresh water.")

    def bath(self):
        if not self.need_pet():
            return
        pet = self.pet
        if self.data["inventory"].get("Bubble Shampoo", 0) > 0:
            self.data["inventory"]["Bubble Shampoo"] -= 1
            self.change({"clean": 60, "happiness": 10}, xp=4)
            self.say(f"Bubbles everywhere! {pet['name']} is sparkling clean and smells great.")
        else:
            happy = -5 if pet["species"] in ("Cat", "Hamster") else 5
            self.change({"clean": 40, "happiness": happy}, xp=3)
            note = f" {pronouns(pet)['They']} {'was' if pet.get('gender') else 'were'} not a fan of the water." if happy < 0 else ""
            self.say(f"Splash! {pet['name']} is clean now.{note}")

    def brush(self):
        if not self.need_pet():
            return
        self.change({"clean": 15, "happiness": 10}, xp=2)
        w = pronouns(self.pet)
        self.say(f"You gently brush {self.pet['name']}. {w['They']} {'leans' if self.pet.get('gender') else 'lean'} into it happily.")

    def toggle_sleep(self):
        pet = self.pet
        if pet is None:
            self.need_pet()
            return
        pet["asleep"] = not pet["asleep"]
        if pet["asleep"]:
            self.say(f"Goodnight {pet['name']}. Sweet dreams. Energy will come back while {pronouns(pet)['they']} {'sleeps' if pet.get('gender') else 'sleep'}.")
        else:
            self.say(f"{pet['name']} wakes up with a big stretch and a yawn.")
        self.refresh()
        self.save()

    def clean_home(self):
        if not self.need_pet():
            return
        self.change({"clean": 20, "health": 5}, xp=2)
        self.say(f"You cleaned {self.pet['name']}'s home. Fresh and tidy!")

    def medicine(self):
        if not self.need_pet():
            return
        if self.data["inventory"].get("Medicine", 0) <= 0:
            self.say("You have no medicine. You can buy some in the Shop.")
            return
        self.data["inventory"]["Medicine"] -= 1
        self.change({"health": 40}, xp=3)
        self.say(f"{self.pet['name']} took {pronouns(self.pet)['their']} medicine and feels better.")

    def vet(self):
        if not self.need_pet():
            return
        if self.data["coins"] < 15:
            self.say("The vet costs 15 coins. Play games to earn more coins.")
            return
        self.data["coins"] -= 15
        self.change({"health": 100, "happiness": -5}, xp=5)
        self.say(f"The vet says {self.pet['name']} is healthy and strong! Health is full.")

    # ---------------- Play tab ----------------
    def build_play_tab(self):
        b = big_button
        self.button_page("_Play", "Things to do with your pet", [
            b("Pet and cudd_le", "Show your pet some love", self.cuddle),
            b("Play _fetch", "Throw a ball", self.fetch),
            b("Go for a _walk", "Take a walk outside", self.walk),
            b("Te_ach a trick", "Try to teach a new trick", self.teach),
            b("Show off t_ricks", "Your pet does a trick it knows", self.perform),
            b("Tal_k to your pet", "Have a chat", self.talk),
            b("_Dance party", "Dance together", self.dance),
            b("Play with a to_y", "Use a toy from your bag", self.toy),
            b("Dress _up", "Put on clothes you bought", self.dress),
            b("Take a ph_oto", "Describe your pet right now", self.photo),
        ])

    def tired(self, need=15):
        if self.pet["energy"] < need:
            self.say(f"{self.pet['name']} is too tired. Let {pronouns(self.pet)['them']} take a nap first.")
            return True
        return False

    def cuddle(self):
        if not self.need_pet():
            return
        self.change({"happiness": 15}, xp=2)
        self.say(f"You cuddle {self.pet['name']}. {SPECIES[self.pet['species']]['sound']}")

    def fetch(self):
        if not self.need_pet() or self.tired():
            return
        pet = self.pet
        if pet["species"] in ("Goldfish", "Turtle"):
            msg = f"You float a little ball. {pet['name']} nudges it back to you!"
        else:
            msg = random.choice([f"You throw the ball far! {pet['name']} races after it and brings it back.",
                                 f"{pet['name']} catches the ball in mid air! Amazing!",
                                 f"{pet['name']} runs off with the ball and wants you to chase {pronouns(pet)['them']}."])
        self.change({"happiness": 20, "energy": -15, "fullness": -5, "thirst": -10}, xp=6)
        self.say(msg)

    def walk(self):
        if not self.need_pet() or self.tired(20):
            return
        pet = self.pet
        event = random.choice(WALK_EVENTS).format(name=pet["name"])
        if "coin" in event:
            self.data["coins"] += 3
        self.change({"happiness": 20, "energy": -20, "health": 5, "clean": -10, "thirst": -10}, xp=8)
        self.say(f"You and {pet['name']} go for a walk. {event}")

    def teach(self):
        if not self.need_pet() or self.tired(10):
            return
        pet = self.pet
        left = [t for t in SPECIES[pet["species"]]["tricks"] if t not in pet["tricks"]]
        if not left:
            self.say(f"{pet['name']} already knows every trick! What a genius.")
            return
        trick = left[0]
        chance = 0.35 + 0.05 * pet["level"] + pet["happiness"] / 400
        if random.random() < chance:
            pet["tricks"].append(trick)
            self.change({"energy": -10, "happiness": 10}, xp=15)
            self.say(f"Great job! {pet['name']} learned to {trick}!")
        else:
            self.change({"energy": -10}, xp=4)
            self.say(f"You practice '{trick}' with {pet['name']}. Almost! Try again.")

    def perform(self):
        if not self.need_pet():
            return
        pet = self.pet
        if not pet["tricks"]:
            self.say(f"{pet['name']} does not know any tricks yet. Use Teach a trick.")
            return
        trick = random.choice(pet["tricks"])
        self.change({"happiness": 10, "energy": -5}, xp=3)
        self.say(f"{pet['name']} does a perfect {trick}! Tricks known: {', '.join(pet['tricks'])}.")

    def talk(self):
        if not self.need_pet():
            return
        pet = self.pet
        self.change({"happiness": 5}, xp=1)
        self.say(random.choice(TALK_REPLIES).format(name=pet["name"], sound=SPECIES[pet["species"]]["sound"],
                                                **pronouns(pet)))

    def dance(self):
        if not self.need_pet() or self.tired():
            return
        moves = ["spins in a circle", f"wiggles {pronouns(self.pet)['their']} tail", "hops up and down", "sways side to side"]
        self.change({"happiness": 15, "energy": -10, "thirst": -5}, xp=4)
        self.say(f"Dance party! {self.pet['name']} {random.choice(moves)}. You are both grooving!")

    def toy(self):
        if not self.need_pet():
            return
        toys = [t for t, c in self.data["inventory"].items()
                if c > 0 and SHOP_BY_NAME.get(t, (0, ""))[1] == "toy"]
        if not toys:
            self.say("You have no toys. Buy one in the Shop.")
            return
        choice = self.choose("Pick a toy", "Which toy?", toys)
        if choice is None:
            return
        t = toys[choice]
        self.change(dict(SHOP_BY_NAME[t][3]), xp=4)  # toys are not used up
        self.say(f"{self.pet['name']} plays with the {t} and has a blast!")

    def dress(self):
        if not self.need_pet():
            return
        owned = self.data["owned_wear"]
        if not owned:
            self.say("You have no clothes yet. Buy some in the Shop.")
            return
        opts = owned + ["Take it off"]
        choice = self.choose("Dress up", f"What should {self.pet['name']} wear?", opts)
        if choice is None:
            return
        if choice == len(owned):
            self.pet["wearing"] = None
            self.say(f"{self.pet['name']} is back to {pronouns(self.pet)['their']} natural look.")
        else:
            self.pet["wearing"] = owned[choice]
            self.change({"happiness": 10}, xp=2)
            self.say(f"{self.pet['name']} looks adorable in the {owned[choice]}!")
        self.refresh()
        self.save()

    def photo(self):
        if not self.need_pet():
            return
        pet = self.pet
        look = f" wearing a {pet['wearing']}" if pet.get("wearing") else ""
        self.say(f"Snap! A photo of {pet['name']} the {pet['species']}{look}. "
                 f"{pronouns(pet)['They']} {'looks' if pet.get('gender') else 'look'} {self.mood(pet)}. {SPECIES[pet['species']]['about']}")

    # ---------------- Games tab ----------------
    def build_games_tab(self):
        b = big_button
        self.button_page("_Games", "Mini games. Win coins to spend in the Shop!", [
            b("Pet T_rivia", "Answer animal questions. 5 coins each", self.game_trivia),
            b("Treat H_unt", "Guess the number where the treat is hidden", self.game_number),
            b("Hide and See_k", "Find where your pet is hiding", self.game_hide),
            b("Pet Sa_ys", "Remember and repeat the trick order", self.game_simon),
            b("Rock Paper Sc_issors", "Best of five against your pet", self.game_rps),
            b("_Word Scramble", "Unscramble pet words", self.game_scramble),
            b("_Math Snacks", "Solve math problems for snacks", self.game_math),
        ])

    def game_dialog(self, title):
        d = Gtk.Dialog(title=title, transient_for=self, modal=True)
        d.set_default_size(620, 420)
        name_widget(d, title)
        area = d.get_content_area()
        area.set_spacing(10)
        area.set_border_width(14)
        q = Gtk.Label(xalign=0, wrap=True, selectable=False)
        q.get_style_context().add_class("question")
        area.pack_start(q, False, False, 0)
        fb = Gtk.Label(xalign=0, wrap=True)
        fb.get_style_context().add_class("status")
        name_widget(fb, "Game message")
        return d, area, q, fb

    def game_over(self, dialog, coins, text):
        if coins:
            self.data["coins"] += coins
        if self.pet:
            self.add_xp(5)
            self.pet["happiness"] = clamp(self.pet["happiness"] + 10)
        self.refresh()
        self.save()
        dialog.destroy()
        self.say(text + (f" You earned {coins} coins." if coins else ""))

    def answer_buttons(self, area, options, on_pick):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        btns = []
        for i, opt in enumerate(options):
            btn = Gtk.Button(label=f"{i + 1}. {opt}")
            btn.get_style_context().add_class("big")
            name_widget(btn, f"Answer {i + 1}: {opt}")
            btn.connect("clicked", lambda _b, i=i: on_pick(i))
            box.pack_start(btn, False, False, 0)
            btns.append(btn)
        area.pack_start(box, False, False, 0)
        return box, btns

    def game_trivia(self):
        questions = random.sample(TRIVIA, 10)
        d, area, q, fb = self.game_dialog("Pet Trivia")
        state = {"i": 0, "score": 0, "box": None, "locked": False}

        def show():
            if state["box"]:
                state["box"].destroy()
            if state["i"] >= len(questions):
                best = max(self.data["trivia_best"], state["score"])
                self.data["trivia_best"] = best
                self.game_over(d, state["score"] * 5,
                               f"Trivia finished! You got {state['score']} out of 10. Your best is {best}.")
                return False
            text, opts, _ = questions[state["i"]]
            q.set_text(f"Question {state['i'] + 1} of 10: {text}")
            state["box"], btns = self.answer_buttons(area, opts, pick)
            area.reorder_child(fb, -1)
            area.show_all()
            btns[0].grab_focus()
            state["locked"] = False
            self.say(f"Question {state['i'] + 1}. {text} " +
                     " ".join(f"{n + 1}: {o}." for n, o in enumerate(opts)))
            return False

        def pick(i):
            if state["locked"]:
                return
            state["locked"] = True
            _, opts, ans = questions[state["i"]]
            if i == ans:
                state["score"] += 1
                msg = f"Correct! {opts[ans]}."
            else:
                msg = f"Not quite. The answer is {opts[ans]}."
            fb.set_text(msg)
            self.say(msg)
            state["i"] += 1
            GLib.timeout_add(1800, show)

        area.pack_start(fb, False, False, 0)
        d.connect("key-press-event", lambda _w, e: self.number_key(e, state, pick))
        d.show_all()
        show()

    def number_key(self, event, state, pick):
        name = Gdk.keyval_name(event.keyval) or ""
        if name.startswith("KP_"):
            name = name[3:]
        if name in ("1", "2", "3", "4") and state.get("box"):
            pick(int(name) - 1)
            return True
        return False

    def entry_game(self, title, on_submit, intro):
        d, area, q, fb = self.game_dialog(title)
        entry = Gtk.Entry(activates_default=False)
        entry.get_style_context().add_class("big")
        name_widget(entry, "Your answer", "Type your answer and press Enter")
        submit = Gtk.Button.new_with_mnemonic("_Submit answer")
        submit.get_style_context().add_class("big")
        row = Gtk.Box(spacing=8)
        row.pack_start(entry, True, True, 0)
        row.pack_start(submit, False, False, 0)
        area.pack_start(row, False, False, 0)
        area.pack_start(fb, False, False, 0)

        def go(*_a):
            text = entry.get_text().strip()
            entry.set_text("")
            if text:
                on_submit(text)
            entry.grab_focus()

        entry.connect("activate", go)
        submit.connect("clicked", go)
        q.set_text(intro)
        d.show_all()
        entry.grab_focus()
        self.say(intro)
        return d, q, fb, area

    def game_number(self):
        secret = random.randint(1, 20)
        state = {"tries": 0}
        name = self.pet["name"] if self.pet else "Your pet"

        def submit(text):
            if not text.isdigit() or not 1 <= int(text) <= 20:
                msg = "Please type a number from 1 to 20."
            else:
                n = int(text)
                state["tries"] += 1
                left = 6 - state["tries"]
                if n == secret:
                    self.game_over(d, 12 - state["tries"],
                                   f"You found the treat in box {secret} in {state['tries']} tries! {name} is thrilled.")
                    return
                if left == 0:
                    self.game_over(d, 1, f"Out of guesses. The treat was in box {secret}. Here is a coin for trying.")
                    return
                hint = "higher" if secret > n else "lower"
                msg = f"Not in box {n}. Try {hint}. {left} guesses left."
            fb.set_text(msg)
            self.say(msg)

        d, q, fb, _ = self.entry_game(
            "Treat Hunt", submit,
            f"{name} hid a treat in one of 20 boxes, numbered 1 to 20. You have 6 guesses. Type a number.")

    def game_hide(self):
        if not self.need_pet():
            return
        pet = self.pet
        places = random.sample(HIDE_PLACES, 6)
        spot = random.randrange(6)
        d, area, q, fb = self.game_dialog("Hide and Seek")
        state = {"tries": 0}
        intro = f"{pet['name']} is hiding! You have 3 tries. Where could {pronouns(pet)['they']} be?"
        q.set_text(intro)

        def pick(i):
            state["tries"] += 1
            if i == spot:
                self.game_over(d, 12 - 3 * state["tries"],
                               f"Found {pet['name']} {places[spot]}! {SPECIES[pet['species']]['sound']}")
                return
            btns[i].set_sensitive(False)
            if state["tries"] >= 3:
                self.game_over(d, 1, f"{pet['name']} pops out from {places[spot]}. Surprise!")
                return
            near = abs(i - spot) == 1
            msg = f"Not {places[i]}. " + ("You hear a giggle nearby!" if near else "It is very quiet here.")
            fb.set_text(msg)
            self.say(msg)

        box, btns = self.answer_buttons(area, [f"Look {p}" for p in places], pick)
        area.pack_start(fb, False, False, 0)
        d.connect("key-press-event", lambda _w, e: self.number_key(e, {"box": True},
                                                                    lambda i: btns[i].get_sensitive() and pick(i)))
        d.show_all()
        btns[0].grab_focus()
        self.say(intro + " Choices: " + ", ".join(f"{n + 1}, {p}" for n, p in enumerate(places)))

    def game_simon(self):
        moves = ["Sit", "Spin", "Jump", "Roll"]
        name = self.pet["name"] if self.pet else "Your pet"
        d, area, q, fb = self.game_dialog("Pet Says")
        state = {"seq": [random.randrange(4)], "pos": 0, "input": False}
        ready = Gtk.Button.new_with_mnemonic("_I'm ready, hide the moves")
        ready.get_style_context().add_class("big")
        area.pack_start(ready, False, False, 0)
        box, btns = self.answer_buttons(area, moves, lambda i: press(i))
        area.pack_start(fb, False, False, 0)

        def show_round():
            seq = ", ".join(moves[i] for i in state["seq"])
            text = f"Round {len(state['seq'])}. {name} says: {seq}. Remember the order!"
            q.set_text(text)
            fb.set_text("")
            state["pos"] = 0
            state["input"] = False
            box.set_sensitive(False)
            ready.show()
            ready.grab_focus()
            self.say(text)

        def start_input(*_a):
            state["input"] = True
            q.set_text(f"Now repeat the {len(state['seq'])} moves in order. Press the buttons or keys 1 to 4.")
            self.say(q.get_text())
            ready.hide()
            box.set_sensitive(True)
            btns[0].grab_focus()

        def press(i):
            if not state["input"]:
                return
            if i != state["seq"][state["pos"]]:
                rounds = len(state["seq"]) - 1
                self.game_over(d, rounds * 3,
                               f"Oops! That was {moves[i]}, but it should be {moves[state['seq'][state['pos']]]}. "
                               f"You remembered {rounds} rounds.")
                return
            state["pos"] += 1
            if state["pos"] == len(state["seq"]):
                if len(state["seq"]) >= 10:
                    self.game_over(d, 35, "Incredible memory! You beat all 10 rounds!")
                    return
                state["seq"].append(random.randrange(4))
                state["input"] = False
                self.say("Perfect!")
                GLib.timeout_add(900, lambda: show_round() and False)
            else:
                self.say(moves[i])

        ready.connect("clicked", start_input)
        d.connect("key-press-event", lambda _w, e: self.number_key(e, {"box": True}, press))
        d.show_all()
        show_round()

    def game_rps(self):
        name = self.pet["name"] if self.pet else "Your pet"
        opts = ["Rock", "Paper", "Scissors"]
        d, area, q, fb = self.game_dialog("Rock Paper Scissors")
        state = {"you": 0, "pet": 0}
        intro = f"Best of five against {name}! First to 3 wins. Pick 1 Rock, 2 Paper, or 3 Scissors."
        q.set_text(intro)

        def pick(i):
            if i > 2:
                return
            p = random.randrange(3)
            if i == p:
                res = "It's a tie!"
            elif (i - p) % 3 == 1:
                state["you"] += 1
                res = "You win this round!"
            else:
                state["pet"] += 1
                res = f"{name} wins this round!"
            msg = f"You chose {opts[i]}. {name} chose {opts[p]}. {res} Score: you {state['you']}, {name} {state['pet']}."
            if state["you"] == 3:
                self.game_over(d, 15, f"{msg} You win the match!")
                return
            if state["pet"] == 3:
                self.game_over(d, 3, f"{msg} {name} wins the match! Good game.")
                return
            fb.set_text(msg)
            self.say(msg)

        box, btns = self.answer_buttons(area, opts, pick)
        area.pack_start(fb, False, False, 0)
        d.connect("key-press-event", lambda _w, e: self.number_key(e, {"box": True}, pick))
        d.show_all()
        btns[0].grab_focus()
        self.say(intro)

    def game_scramble(self):
        words = random.sample(SCRAMBLE_WORDS, 5)
        state = {"i": 0, "score": 0, "hint": False}

        def scramble(w):
            letters = list(w)
            while "".join(letters) == w:
                random.shuffle(letters)
            return "".join(letters)

        def prompt():
            w = words[state["i"]]
            s = scramble(w)
            text = (f"Word {state['i'] + 1} of 5. Unscramble: {s.upper()}. "
                    f"Letters: {', '.join(s.upper())}. Type hint for a clue.")
            q.set_text(text)
            self.say(text)

        def submit(text):
            w = words[state["i"]]
            if text.lower() == "hint":
                state["hint"] = True
                msg = f"The word starts with {w[0].upper()} and has {len(w)} letters."
                fb.set_text(msg)
                self.say(msg)
                return
            if text.lower() == w:
                state["score"] += 1 if state["hint"] else 2
                msg = f"Yes! The word was {w}."
            else:
                msg = f"Good try. The word was {w}."
            state["i"] += 1
            state["hint"] = False
            if state["i"] >= len(words):
                self.game_over(d, state["score"] * 2, f"{msg} Word Scramble done! Points: {state['score']}.")
                return
            fb.set_text(msg)
            self.say(msg)
            GLib.timeout_add(1500, lambda: prompt() and False)

        d, q, fb, _ = self.entry_game("Word Scramble", submit, "Unscramble pet words!")
        GLib.timeout_add(1200, lambda: prompt() and False)

    def game_math(self):
        state = {"i": 0, "score": 0, "ans": 0}

        def prompt():
            a, b = random.randint(1, 12), random.randint(1, 12)
            kind = random.choice(["+", "-", "×"])
            if kind == "-" and b > a:
                a, b = b, a
            state["ans"] = a + b if kind == "+" else a - b if kind == "-" else a * b
            spoken = {"+": "plus", "-": "minus", "×": "times"}[kind]
            q.set_text(f"Snack {state['i'] + 1} of 10: What is {a} {kind} {b}?")
            self.say(f"Snack {state['i'] + 1}. What is {a} {spoken} {b}?")

        def submit(text):
            try:
                n = int(text)
            except ValueError:
                fb.set_text("Please type a number.")
                self.say("Please type a number.")
                return
            if n == state["ans"]:
                state["score"] += 1
                msg = "Correct! Crunch, a snack for your pet."
            else:
                msg = f"Not quite, it was {state['ans']}."
            state["i"] += 1
            if state["i"] >= 10:
                if self.pet:
                    self.pet["fullness"] = clamp(self.pet["fullness"] + state["score"] * 2)
                self.game_over(d, state["score"] * 2, f"{msg} Math Snacks done! {state['score']} out of 10.")
                return
            fb.set_text(msg)
            self.say(msg)
            GLib.timeout_add(1300, lambda: prompt() and False)

        d, q, fb, _ = self.entry_game("Math Snacks", submit, "Solve math problems to earn snacks!")
        GLib.timeout_add(1200, lambda: prompt() and False)

    # ---------------- Shop tab ----------------
    def build_shop_tab(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, border_width=14)
        h = Gtk.Label(label="🏪 Pet Shop", xalign=0)
        h.get_style_context().add_class("title")
        box.pack_start(h, False, False, 0)
        self.shop_coins = Gtk.Label(xalign=0)
        self.shop_coins.get_style_context().add_class("question")
        box.pack_start(self.shop_coins, False, False, 0)
        row = Gtk.Box(spacing=8)
        row.pack_start(big_button("What is in my _bag?", "List what you own", self.show_bag), False, False, 0)
        row.pack_start(big_button("_Use an item", "Give your pet food or a care item from your bag",
                                  self.use_item), False, False, 0)
        box.pack_start(row, False, False, 4)

        def heading(text):
            lab = Gtk.Label(label=text, xalign=0)
            lab.get_style_context().add_class("question")
            box.pack_start(lab, False, False, 8)

        def add(text, cb):
            btn = Gtk.Button(label=text)
            btn.get_child().set_xalign(0)
            btn.get_child().set_line_wrap(True)
            btn.get_style_context().add_class("big")
            name_widget(btn, text)
            btn.connect("clicked", lambda _b: cb())
            box.pack_start(btn, False, False, 0)

        heading("Rare pets to adopt")
        for sp, info in SPECIES.items():
            if "price" in info:
                add(f"{info['emoji']} Unlock {sp}: {info['price']} coins. {info['about']}",
                    lambda sp=sp: self.buy_pet(sp))
        sections = [("food", "Food"), ("toy", "Toys (never run out)"), ("care", "Care items"),
                    ("wear", "Clothes for dress up")]
        for kind, title in sections:
            heading(title)
            for name, k, price, eff in SHOP:
                if k != kind:
                    continue
                desc = ", ".join(f"{dict(STATS)[s]} {'+' if v > 0 else ''}{v}" for s, v in eff.items())
                add(f"Buy {name}: {price} coins." + (f" {desc}." if desc else ""),
                    lambda n=name: self.buy(n))
        self.add_page(box, "Pet _Shop")

    def buy_pet(self, species):
        price = SPECIES[species]["price"]
        if species in self.data["unlocked"]:
            self.say(f"You already unlocked the {species}. Adopt one on the Pets page.")
            return
        if self.data["coins"] < price:
            self.say(f"The {species} costs {price} coins. You have {self.data['coins']}. "
                     "Play games and keep your daily streak to earn more!")
            return
        self.data["coins"] -= price
        self.data["unlocked"].append(species)
        self.refresh()
        self.save()
        self.say(f"You unlocked the {species}! Now you can adopt one. Let's choose a name.")
        self.adopt(species)

    def use_item(self):
        if not self.need_pet():
            return
        items = [n for n, c in self.data["inventory"].items()
                 if c > 0 and SHOP_BY_NAME.get(n, (0, ""))[1] in ("food", "care")]
        if not items:
            self.say("You have no food or care items. Buy some in the Pet Shop.")
            return
        opts = [f"{n} (you have {self.data['inventory'][n]})" for n in items]
        i = self.choose("Use an item", f"What do you want to give {self.pet['name']}?", opts)
        if i is None:
            return
        n = items[i]
        self.data["inventory"][n] -= 1
        self.change(dict(SHOP_BY_NAME[n][3]), xp=4)
        self.say(f"{self.pet['name']} enjoyed the {n}! " +
                 ", ".join(f"{dict(STATS)[k]} {'up' if v > 0 else 'down'}" for k, v in SHOP_BY_NAME[n][3].items()) + ".")

    def buy(self, name):
        _, kind, price, _ = SHOP_BY_NAME[name]
        if kind == "wear" and name in self.data["owned_wear"]:
            self.say(f"You already own the {name}. Use Dress up on the Play page.")
            return
        if self.data["coins"] < price:
            self.say(f"The {name} costs {price} coins. You have {self.data['coins']}. Play games to earn more!")
            return
        self.data["coins"] -= price
        if kind == "wear":
            self.data["owned_wear"].append(name)
        else:
            self.data["inventory"][name] = self.data["inventory"].get(name, 0) + 1
        self.refresh()
        self.save()
        self.say(f"You bought the {name}. You have {self.data['coins']} coins left.")

    def show_bag(self):
        items = [f"{c} {n}" for n, c in self.data["inventory"].items() if c > 0]
        items += self.data["owned_wear"]
        self.say("Your bag has: " + (", ".join(items) if items else "nothing yet") +
                 f". Coins: {self.data['coins']}.")

    # ---------------- Pets tab ----------------
    def build_pets_tab(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=14)
        h = Gtk.Label(label="Your pets", xalign=0)
        h.get_style_context().add_class("title")
        box.pack_start(h, False, False, 0)

        self.pet_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        name_widget(self.pet_list, "Your pets", "Choose a pet and press Enter to switch to it")
        self.pet_list.connect("row-activated", self.on_pet_row)
        box.pack_start(self.pet_list, False, False, 0)

        row = Gtk.Box(spacing=8)
        row.pack_start(big_button("_Adopt a new pet", "Choose a new pet to adopt. You can have many pets", lambda: self.adopt()), False, False, 0)
        row.pack_start(big_button("Re_name pet", "Give your current pet a new name", self.rename), False, False, 0)
        row.pack_start(big_button("Girl or _boy", "Choose if your current pet is a girl or a boy",
                                  self.set_gender), False, False, 0)
        row.pack_start(big_button("Say goo_dbye", "Send current pet to a loving farm", self.release),
                       False, False, 0)
        box.pack_start(row, False, False, 0)
        self.add_page(box, "P_ets")

    def fill_pet_list(self):
        """Show every pet in the list.

        The list is filled after every action and once a minute. Rebuilding it each time took
        the keyboard focus away from the screen reader user. Now an unchanged list is left
        alone, and with the same number of pets only the changed lines are updated in place."""
        texts = []
        for i, pet in enumerate(self.data["pets"]):
            mark = " (playing now)" if i == self.data["active"] else ""
            g = f"{pet['gender']} " if pet.get("gender") else ""
            texts.append(f"{SPECIES[pet['species']]['emoji']} {pet['name']}, {g}{pet['species']}, level {pet['level']}{mark}")
        rows = self.pet_list.get_children()
        old = getattr(self, "_pet_texts", None)
        if rows and old is not None and len(old) == len(texts) == len(rows):
            for r, was, text in zip(rows, old, texts):
                if was != text:
                    r.get_child().set_text(text)
                    name_widget(r, text.split(" ", 1)[1])
            self._pet_texts = texts
            return
        self._pet_texts = texts
        for child in rows:
            child.destroy()
        for text in texts:
            lab = Gtk.Label(label=text, xalign=0)
            lab.get_style_context().add_class("big")
            r = Gtk.ListBoxRow()
            r.add(lab)
            name_widget(r, text.split(" ", 1)[1])
            self.pet_list.add(r)
        self.pet_list.show_all()

    def on_pet_row(self, _lb, row):
        self.data["active"] = row.get_index()
        self.refresh()
        self.save()
        self.say(f"You are now playing with {self.pet['name']}.")

    def ask_text(self, title, prompt, default=""):
        d = Gtk.Dialog(title=title, transient_for=self, modal=True)
        d.add_buttons("_Cancel", Gtk.ResponseType.CANCEL, "_OK", Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.OK)
        area = d.get_content_area()
        area.set_border_width(14)
        area.set_spacing(8)
        lab = Gtk.Label(label=prompt, xalign=0, wrap=True)
        lab.get_style_context().add_class("question")
        entry = Gtk.Entry(text=default, activates_default=True)
        lab.set_mnemonic_widget(entry)
        name_widget(entry, prompt)
        area.pack_start(lab, False, False, 0)
        area.pack_start(entry, False, False, 0)
        d.show_all()
        entry.grab_focus()
        self.say(prompt)
        resp = d.run()
        text = entry.get_text().strip()
        d.destroy()
        return text if resp == Gtk.ResponseType.OK and text else None

    def choose(self, title, prompt, options):
        """A list dialog. Returns the chosen index, or None."""
        d = Gtk.Dialog(title=title, transient_for=self, modal=True)
        d.add_buttons("_Cancel", Gtk.ResponseType.CANCEL, "_Choose", Gtk.ResponseType.OK)
        d.set_default_size(520, 480)
        area = d.get_content_area()
        area.set_border_width(14)
        area.set_spacing(8)
        lab = Gtk.Label(label=prompt, xalign=0, wrap=True)
        lab.get_style_context().add_class("question")
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        name_widget(lb, prompt)
        for opt in options:
            r = Gtk.ListBoxRow()
            l = Gtk.Label(label=opt, xalign=0)
            l.get_style_context().add_class("big")
            r.add(l)
            name_widget(r, opt)
            lb.add(r)
        lb.connect("row-activated", lambda *_a: d.response(Gtk.ResponseType.OK))
        sc = Gtk.ScrolledWindow(vexpand=True)
        sc.add(lb)
        area.pack_start(lab, False, False, 0)
        area.pack_start(sc, True, True, 0)
        d.show_all()
        first = lb.get_row_at_index(0)
        if first:
            lb.select_row(first)
            first.grab_focus()
        self.say(prompt + " Use the arrow keys, then press Enter.")
        resp = d.run()
        row = lb.get_selected_row()
        d.destroy()
        if resp == Gtk.ResponseType.OK and row is not None:
            return row.get_index()
        return None

    def adopt(self, species=None):
        if species is None:
            names = [s for s in SPECIES if "price" not in SPECIES[s] or s in self.data["unlocked"]]
            opts = [f"{SPECIES[s]['emoji']} {s}: {SPECIES[s]['about']}" for s in names]
            locked = len(SPECIES) - len(names)
            more = f" {locked} rare pets can be unlocked in the Pet Shop." if locked else ""
            i = self.choose("Adopt a pet", "Which kind of pet would you like to adopt?" + more, opts)
            if i is None:
                return
            species = names[i]
        g = self.choose("Girl or boy", f"Is your new {species} a girl or a boy?",
                        ["♀ Girl", "♂ Boy"])
        if g is None:
            return
        gender = "girl" if g == 0 else "boy"
        name = self.ask_text("Name your pet",
                             f"You get to pick the name! What will you name your new {gender} {species}?")
        if not name:
            return
        self.data["pets"].append(new_pet(name[:30], species, gender))
        self.data["active"] = len(self.data["pets"]) - 1
        self.refresh()
        self.save()
        self.notebook.set_current_page(0)
        self.say(f"Welcome home, {name}, your {gender} {species}! {SPECIES[species]['sound']} "
                 f"Take good care of {pronouns(self.pet)['them']}. {pronouns(self.pet)['Their']} favorite food is {SPECIES[species]['food']}.")

    def switch_pet(self):
        pets = self.data["pets"]
        if len(pets) < 2:
            self.say("You have " + ("one pet" if pets else "no pets") +
                     ". Adopt more pets on the Pets page with Adopt a new pet. You can have as many as you like!")
            return
        opts = [f"{SPECIES[p['species']]['emoji']} {p['name']}, {p.get('gender', '')} {p['species']}, "
                f"{self.mood(p)}" for p in pets]
        i = self.choose("Switch pet", "Which pet do you want to play with?", opts)
        if i is None:
            return
        self.data["active"] = i
        self.refresh()
        self.save()
        self.say(f"You are now playing with {self.pet['name']}.")

    def rename(self):
        if self.pet is None:
            self.need_pet()
            return
        name = self.ask_text("Rename", f"New name for {self.pet['name']}?", self.pet["name"])
        if name:
            self.pet["name"] = name[:30]
            self.refresh()
            self.save()
            self.say(f"Your pet is now called {name}.")

    def set_gender(self):
        if self.pet is None:
            self.need_pet()
            return
        g = self.choose("Girl or boy", f"Is {self.pet['name']} a girl or a boy?", ["♀ Girl", "♂ Boy"])
        if g is None:
            return
        self.pet["gender"] = "girl" if g == 0 else "boy"
        self.refresh()
        self.save()
        self.say(f"{self.pet['name']} is a {self.pet['gender']}.")

    def release(self):
        pet = self.pet
        if pet is None:
            self.need_pet()
            return
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                              buttons=Gtk.ButtonsType.YES_NO,
                              text=f"Send {pet['name']} to live on a happy farm? This cannot be undone.")
        self.say(d.get_property("text"))
        resp = d.run()
        d.destroy()
        if resp != Gtk.ResponseType.YES:
            self.say(f"Okay, {pronouns(pet)['they']} {pronouns(pet)['are']} staying with you.")
            return
        self.data["pets"].pop(self.data["active"])
        self.data["active"] = 0
        self.refresh()
        self.save()
        self.say(f"{pet['name']} waved goodbye and ran off to a big happy farm.")

    # ---------------- Settings tab ----------------
    def build_settings_tab(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=14)
        h = Gtk.Label(label="Settings", xalign=0)
        h.get_style_context().add_class("title")
        box.pack_start(h, False, False, 0)

        def toggle(label, key, tip, after=None):
            c = Gtk.CheckButton.new_with_mnemonic(label)
            c.set_active(bool(self.data.get(key)))
            c.get_style_context().add_class("big")
            name_widget(c, label.replace("_", ""), tip)

            def on(cb):
                self.data[key] = cb.get_active()
                self.save()
                if after:
                    after()
                self.say(f"{label.replace('_', '')} {'on' if cb.get_active() else 'off'}.")
            c.connect("toggled", on)
            box.pack_start(c, False, False, 0)
            return c

        self.speech_check = toggle("Spea_k messages aloud", "speech",
                                   "Pet Pals reads messages with its own voice. Turn off if your screen reader "
                                   "already reads them. Shortcut F2")
        toggle("_Large text", "large_text", "Make all text bigger", self.apply_text_settings)
        toggle("High c_ontrast colors", "contrast", "Yellow on black colors", self.apply_text_settings)

        rate_lab = Gtk.Label.new_with_mnemonic("Speech spee_d")
        rate_lab.set_xalign(0)
        rate = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 90, 300, 10)
        rate.set_value(self.data.get("rate", 165))
        self.speaker.rate = int(rate.get_value())
        rate_lab.set_mnemonic_widget(rate)
        name_widget(rate, "Speech speed, words per minute")

        def on_rate(s):
            self.data["rate"] = int(s.get_value())
            self.speaker.rate = self.data["rate"]
            self.save()
        rate.connect("value-changed", on_rate)
        box.pack_start(rate_lab, False, False, 0)
        box.pack_start(rate, False, False, 0)
        box.pack_start(app_voices.voice_row(before=self.speaker.stop, get_rate=lambda: self.speaker.rate),
                       False, False, 0)

        keys = Gtk.Label(xalign=0, wrap=True, selectable=True, label=(
            "Keyboard shortcuts:\n"
            "F1 – help.  F2 – speech on or off.  F5 – read pet status.  F6 – repeat the last message.  "
            "F7 – daily quote and streak.\n"
            "Escape – stop talking or close a game.  Control+Page Down / Page Up – next or previous section.\n"
            "Alt + the underlined letter – press that button.  In games, keys 1 to 4 pick an answer."))
        box.pack_start(keys, False, False, 10)
        if not self.speaker.exe:
            box.pack_start(Gtk.Label(label="Note: espeak-ng was not found, so the built-in voice is off. "
                                     "Your screen reader still works.", xalign=0, wrap=True), False, False, 0)
        self.add_page(box, "Se_ttings")

    def apply_text_settings(self):
        settings = Gtk.Settings.get_default()
        settings.set_property("gtk-font-name", "Sans 16" if self.data.get("large_text") else "Sans 12")
        ctx = self.get_style_context()
        if self.data.get("contrast"):
            ctx.add_class("contrast")
        else:
            ctx.remove_class("contrast")

    # ---------------- refresh and time ----------------
    def refresh(self):
        pet = self.pet
        if pet is None:
            self.title.set_text("No pet yet")
            self.face.set_text("🏠")
            name_widget(self.face, "An empty pet house")
            self.mood_label.set_text("Open the Pets section (Alt+E) and adopt a pet!")
            for bar, val, label in self.bars.values():
                bar.set_value(0)
                val.set_text("—")
                name_widget(bar, f"{label}: no pet")
        else:
            sp = SPECIES[pet["species"]]
            wear = f" wearing a {pet['wearing']}" if pet.get("wearing") else ""
            sym = {"girl": " ♀", "boy": " ♂"}.get(pet.get("gender"), "")
            self.title.set_text(f"{pet['name']}{sym} the {pet['species']}{wear}  ·  Level {pet['level']}")
            face = sp["emoji"] + ("💤" if pet.get("asleep") else "")
            self.face.set_text(face)
            name_widget(self.face, f"Picture of {pet['name']} the {pet['species']}{wear}, {self.mood(pet)}")
            self.mood_label.set_text(f"{pet['name']} is {self.mood(pet)}  ·  {self.age_text(pet)}  ·  "
                                     f"XP {pet['xp']} of {pet['level'] * 50}")
            for key, (bar, val, label) in self.bars.items():
                bar.set_value(pet[key])
                val.set_text(f"{pet[key]}%")
                name_widget(bar, f"{label}: {pet[key]} percent, {level_word(pet[key])}")
        text = f"🪙 Coins: {self.data['coins']}"
        n = len(self.data["pets"])
        if n > 1:
            text += f"   ·   🐾 You have {n} pets"
        self.coins_label.set_text(text)
        self.streak_label.set_text(self.streak_text())
        self.quote_label.set_text("Animal quote of the day: " + quote_of_the_day())
        self.shop_coins.set_text(f"You have {self.data['coins']} coins.")
        self.fill_pet_list()

    def decay(self, pet):
        if pet.get("asleep"):
            pet["energy"] = clamp(pet["energy"] + 12)
            pet["fullness"] = clamp(pet["fullness"] - 1)
            pet["thirst"] = clamp(pet["thirst"] - 1)
            if pet["energy"] >= 100:
                pet["asleep"] = False
            return
        pet["fullness"] = clamp(pet["fullness"] - 3)
        pet["thirst"] = clamp(pet["thirst"] - 4)
        pet["happiness"] = clamp(pet["happiness"] - 2)
        pet["energy"] = clamp(pet["energy"] - 2)
        pet["clean"] = clamp(pet["clean"] - 2)
        low = sum(1 for k in ("fullness", "thirst", "clean", "happiness") if pet[k] < 20)
        pet["health"] = clamp(pet["health"] - 3 * low + (1 if low == 0 else 0))

    def on_tick(self):
        msg = self.check_streak()
        if msg:
            self.say(msg + f" New animal quote: {quote_of_the_day()}")
        pet = self.pet
        was_asleep = pet.get("asleep") if pet else False
        for p in self.data["pets"]:
            self.decay(p)
        self.refresh()
        self.save()
        if pet:
            if was_asleep and not pet["asleep"]:
                self.say(f"{pet['name']} woke up full of energy!")
            else:
                needs = [label.lower() for key, label in STATS if pet[key] < 20]
                others = [p["name"] for p in self.data["pets"] if p is not pet
                          and not p.get("asleep") and any(p[k] < 20 for k, _ in STATS)]
                if needs:
                    self.say(f"{pet['name']} needs you! Low on: {', '.join(needs)}.")
                elif others:
                    self.say(f"{', '.join(others)} need{'s' if len(others) == 1 else ''} you! "
                             "Use Switch pet on the Home page.")
        return True

    def check_streak(self):
        """Count days in a row you visit. Returns a message for a new day, or None."""
        today = datetime.date.today()
        last = self.data.get("last_visit")
        last = datetime.date.fromisoformat(last) if last else None
        if last == today:
            return None
        if last == today - datetime.timedelta(days=1):
            self.data["streak"] += 1
        else:
            self.data["streak"] = 1
        self.data["best_streak"] = max(self.data["best_streak"], self.data["streak"])
        self.data["last_visit"] = today.isoformat()
        reward = 5 * min(self.data["streak"], 7)
        self.data["coins"] += reward
        self.save()
        days = self.data["streak"]
        broke = last is not None and days == 1
        start = "Your streak started over. " if broke else ""
        return (f"{start}Daily streak: {days} day{'s' if days != 1 else ''} in a row! "
                f"You get {reward} bonus coins. Come back tomorrow for more.")

    def streak_text(self):
        d = self.data["streak"]
        return f"🔥 Daily streak: {d} day{'s' if d != 1 else ''}  ·  Best: {self.data['best_streak']}"

    def read_daily(self):
        self.say(f"{self.streak_text()}. Animal quote of the day: {quote_of_the_day()}")

    def startup(self):
        streak_msg = self.check_streak()
        self.refresh()
        if self.pet is None:
            self.notebook.set_current_page(5)
            self.say("Welcome to Pet Pals! Let's adopt your first pet. Press Alt+A to adopt. "
                     + (streak_msg or "") + f" Animal quote of the day: {quote_of_the_day()}")
        else:
            self.say(f"Welcome back! {streak_msg or ''} Animal quote of the day: {quote_of_the_day()} "
                     f"{self.summary()}")
        return False

    def show_help(self):
        text = ("Pet Pals help. Adopt a pet in the Pets section: pick the kind of pet, girl or boy, and its name. Keep your pet healthy on the Care page: "
                "feed, water, bath, brush, naps and vet visits. Play together on the Play page: fetch, walks, "
                "tricks, dancing and dress up. Play games on the Games page to earn coins, then spend them "
                "in the Shop. Needs go down slowly over time, so check in often. "
                "Press F5 any time to hear how your pet is doing, F6 to repeat the last message, "
                "F7 for the daily quote and streak, and F2 to turn the voice on or off. "
                "Visit every day to grow your daily streak and earn bonus coins. "
                "You can have many pets: adopt more on the Pets page and use Switch pet on Home. Use Control Page Down to move between sections.")
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.INFO,
                              buttons=Gtk.ButtonsType.OK, text="How to play Pet Pals")
        d.format_secondary_text(text)
        self.say(text)
        d.run()
        d.destroy()

    def on_key(self, _w, event):
        k = event.keyval
        if k == Gdk.KEY_F1:
            self.show_help()
        elif k == Gdk.KEY_F2:
            self.speech_check.set_active(not self.speech_check.get_active())
        elif k == Gdk.KEY_F5:
            self.say(self.summary())
        elif k == Gdk.KEY_F6:
            self.say(self.status.get_text())
        elif k == Gdk.KEY_F7:
            self.read_daily()
        elif k == Gdk.KEY_Escape:
            self.speaker.stop()
        else:
            return False
        return True

    def on_quit(self, *_a):
        self.save()
        self.speaker.stop()
        Gtk.main_quit()
        return False


def main():
    GLib.set_prgname("pet-pals")
    GLib.set_application_name(APP_NAME)
    PetPals()
    Gtk.main()


if __name__ == "__main__":
    main()
