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

## Running on NixOS

```sh
nix-build            # builds ./result/bin/pet-pals
./result/bin/pet-pals
```

For development: `nix-shell --run "python3 pet_pals.py"`

## License

Copyright (C) 2026 carol. Pet Pals is free software under the **GNU Affero General Public License v3.0** (AGPL-3.0). See [LICENSE](LICENSE).
