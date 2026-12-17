# Pet Pals 🐶🐱🐰

An accessible pet simulator game for **blind and sighted players**, made with Python and GTK3 for NixOS.

## Features

- **16 pets:** Dog, Cat, Bunny, Hamster, Parrot, Turtle, Goldfish, Horse, Hedgehog, Pig, Dragon and Unicorn, plus rare Penguin, Fox, Panda and Owl from the Pet Shop.
- **You choose:** what kind of pet, whether it's a **girl or a boy**, and its **name**. You can rename it or change girl/boy later on the Pets page. The game says "she" or "he" to match.
- **Care:** feed (kibble, treats, meals, cake), water, bath, brush, nap, clean the house, medicine and vet visits.
- **Six needs:** fullness, water, happiness, energy, cleanliness and health. They go down slowly over time, and the game tells you when your pet needs help.
- **Things to do together:** cuddle, fetch, walks, teaching tricks, showing off tricks, talking, dance parties, toys, dress-up and photos.
- **7 games that earn coins:** Pet Trivia (45 animal questions), Treat Hunt, Hide and Seek, Pet Says (a memory game), Rock Paper Scissors, Word Scramble and Math Snacks.
- **Pet Shop:** spend coins on food, toys, care items (medicine, vitamins, a fancy bed and more) and clothes, and unlock **rare pets**: Penguin, Fox, Panda and Owl. Use items from your bag with "Use an item".
- **Daily streak:** come back every day to grow your streak and earn bonus coins (up to 35 a day).
- **Animal quote of the day:** a new quote on the Home page each day (F7 reads it).
- **Multiple pets:** adopt as many as you like. Use "Switch pet" on Home, and the game tells you when another pet needs help.
- **Levels:** your pet earns XP and levels up.
- Your progress saves automatically to `~/.local/share/pet-pals/save.json`.

## Accessibility

- Works with the **Orca** screen reader. Every button, bar and picture has a spoken name.
- Built-in voice (espeak-ng) reads every message aloud. It turns off by itself when Orca is running, so you won't hear two voices. You can change this in Settings.
- Everything works from the keyboard:
  - **F1** help, **F2** voice on or off, **F5** hear your pet's status, **F6** repeat the last message, **F7** daily quote and streak, **Escape** stop talking
  - **Control+Page Down / Page Up** go to the next or previous section
  - **Alt + underlined letter** presses that button
  - **Keys 1 to 4** pick answers in games
- Settings for **large text**, **high-contrast yellow-on-black colors** and **speech speed**.
- The pet list keeps your place: it only changes the lines that change, so the screen reader is not interrupted after every action or by the one-minute timer (1.1.1).

## Running on NixOS

```sh
nix-build            # builds ./result/bin/pet-pals
./result/bin/pet-pals
```

For development: `nix-shell --run "python3 pet_pals.py"`

## Phone apps (Android and iPhone)

The `mobile/` folder has Pet Pals for phones: the same game, rebuilt in HTML and JavaScript.

- **Works with TalkBack (Android) and VoiceOver (iPhone):** every message is announced, all controls are real buttons with clear names, decorative emoji are hidden from screen readers, and focus moves into and out of pop-ups.
- **Extras:** sound effects, a different **sound of the day** for each day of the week, the daily streak, the animal quote of the day, large text and high contrast.
- `mobile/www`: the game. `mobile/tools/export_data.py` copies pets, trivia, shop items and quotes from `pet_pals.py`.
- `mobile/android`: the Android app. Build it with `cd mobile/android && nix-shell sdk.nix --run ./build.sh` to get `build/PetPals.apk`. Keep `release.keystore` and `release.keystore.password` safe, because updates must be signed with the same key. They are not stored in git.
- `mobile/ios`: the iPhone and iPad app (Swift). iPhone apps can only be built on a Mac, so GitHub builds it automatically (see `.github/workflows/mobile.yml`), and the unsigned `.ipa` is in each run's Artifacts. To put it on an iPhone, sign it with your Apple ID using a sideloading tool such as AltStore or Sideloadly, or on a Mac run `brew install xcodegen && cd mobile/ios && xcodegen generate`, open `PetPals.xcodeproj` in Xcode, choose your team, and press Run.
- Ready-made APK and iPhone builds are attached to the GitHub **Releases** page.

## License

Copyright (C) 2026 carol. Pet Pals is free software under the **GNU Affero General Public License v3.0** (AGPL-3.0). See [LICENSE](LICENSE).

## Voices

The desktop app can speak with any English voice in Speech Dispatcher (such as OpenEVV and RHVoice) or
with classic eSpeak. Choose one in the "Voice for all my apps" list. Your choice works in all the apps.
