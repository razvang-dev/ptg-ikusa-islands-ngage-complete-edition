# Pathway to Glory: Ikusa Islands (N-Gage): v1.05 Complete Edition

**Developed by RazvanG** · [github.com/razvang-dev](https://github.com/razvang-dev)

A build script for the N-Gage version of Pathway to Glory: Ikusa Islands. It joins two versions of the game into one:

- the full retail game, v1.05
- the mission from the E3 2005 trade show demo, "Operation Pacific", on an island map that did not make it into the retail game

The mission gets its own button in the main menu, **Start E3 Trailer**.

**This repository does not contain the game.** The script builds the Complete Edition from your own dumps of both versions. See [Building](#building).

## Contents

1. [Quick start](#quick-start)
2. [About the game](#about-the-game)
3. [What the Complete Edition adds](#what-the-complete-edition-adds)
4. [The main menu](#the-main-menu)
5. [Building](#building)
6. [Installing](#installing)
7. [Saved games and progress](#saved-games-and-progress)
8. [Known limits](#known-limits)
9. [How it works](#how-it-works)
10. [What was changed](#what-was-changed)
11. [Technical reference](#technical-reference)
12. [Credits](#credits)

## Quick start

1. Put `build_complete_edition.py` and both dumps in the same folder.
2. Run `python build_complete_edition.py`
3. Extract the finished zip and mount the game folder in the emulator.
4. Choose **Start E3 Trailer** in the main menu.

## About the game

Pathway to Glory: Ikusa Islands is a turn-based World War II tactics game, and the sequel to Pathway to Glory (2004). The fight moves to the Pacific, where you lead a small squad of soldiers with different specialities: snipers, medics, mortarmen, radio operators and heavy weapons.

| | |
|---|---|
| **Platform** | Nokia N-Gage / N-Gage QD |
| **Developer** | RedLynx |
| **Publisher** | Nokia |
| **Released** | November 2005 |
| **Genre** | Turn-based tactics |
| **Solo** | 10-mission campaign |
| **Multiplayer** | Up to 6 players: Hot Seat, Bluetooth, N-Gage Arena |

## What the Complete Edition adds

**The E3 2005 mission.** You create a player and pick a squad, as in a normal solo game. When the mission ends, you can replay it or go back to the main menu.

**The demo's own presentation.** The intro, briefing and victory films with their audio, the maps, the briefing text and the 3 airstrikes all come from the demo.

**A menu that changes with your choice.** Move to the E3 option and the demo's background, grey buttons and E3 badge appear. Move away and the retail look is back.

**The right wording for each version.** Texts such as "Loading E3 Trailer..." appear in the demo mission only. The retail game keeps its own.

**A version text.** The first splash screen says "v1.05 Complete Edition".

## The main menu

| Option | What it does |
|---|---|
| **Start game** | The normal retail game |
| **Start E3 Trailer** | The E3 2005 demo mission |
| **Options** | Settings |
| **N-Gage Arena** | Nokia's online service, no longer running |
| **Quit** | Leaves the game |

## Building

You need:

- [Python](https://www.python.org/downloads/) 3.8 or newer. There is nothing else to install.
- Your own dumps, each as a `.zip` or a folder:
  - **Retail**, v1.05
  - **E3 2005 demo**, v05115 RC11

1. Put `build_complete_edition.py` and both dumps in the same folder.
2. Open a terminal in that folder and run:

   ```
   python build_complete_edition.py
   ```

   On macOS and Linux the command may be `python3`.

3. You get `Pathway_to_Glory_Ikusa_Islands_v1.05_Complete_Edition.zip`, with the game and a readme inside.

You can also name the dumps yourself, in any order:

```
python build_complete_edition.py RETAIL_DUMP E3_DUMP -o OUTPUT.zip
```

The script checks the SHA-256 of the program and data files in both dumps, and stops if one is another version or has been modified. Your dumps are only read, never changed.

The finished zip contains the full game. If you want to share the project, share the script instead.

## Installing

**In EKA2L1:** you need an N-Gage device already set up ([official guide](https://eka2l1.github.io/quickstart/ngage)).

1. Back up your saves if you have played another version.
2. Extract the finished zip.
3. Mount the game folder, the one that has `system` in it:
   - **Android:** upper-right menu > **Mount MMC/SD card**
   - **Desktop:** **File > Mount game card dump > Folder**
4. Start Pathway to Glory from the app list.

**Keep the game folder's name.** If your retail dump has an MMC ID in its name, the script puts it in the folder's name, and the emulator can read it from there.

**Game does not start?** Check that you picked the folder that *contains* `system`, not `system` itself. If it still fails, enter your card's MMC ID in the emulator's settings.

## Saved games and progress

- **Exit E3 Trailer** saves your game. It shares the Continue slot with the retail solo campaign, so it can replace a retail Continue save.
- Finishing the E3 mission does not unlock the retail difficulty levels.
- The E3 mission does not overwrite the retail autosave.

## Known limits

- Weapons and soldiers use the balance of retail v1.05, so the mission may feel a little different from the 2005 demo.
- The E3 texts are in English in every language, because the demo was only in English. They are kept as written in 2005, typos included.
- Resuming a saved E3 mission may briefly show the retail "Loading..." text.

## How it works

**The mission runs on the retail engine.** The demo's program is not used. Its level, films, pictures and texts are copied into the retail data, and new code in the retail program starts them.

**An E3 session is marked from the start.** The fifth menu button starts a normal solo game, but sets a marker on it first. When the game asks for the first level, the marker decides between `sp1_pantelleria.tee` and `sp_e3_pacific.tee`.

**The level's name decides the rest.** When a campaign is created, the new code looks for `e3_` in the level's name. If it is there, the game loads its own campaign file with only the demo's content, and the campaign is marked as E3. That mark is what keeps the autosave and the difficulty levels out of it, and what chooses the text and menu at the end. Because it comes from the level's name, it does not depend on the menu button.

**One text table holds two wordings.** Where the demo's wording differs, the entry in the language file contains both, with a byte of value 1 between them: retail first, then E3. Whenever the game fetches a text, the new code picks the half that fits. The choice goes back to retail when a session ends and when the main menu opens. All six language files are treated this way.

**Two pictures per item make the menu change.** The game's menu format already knows a normal and an active picture. The background and the E3 badge use this. When the highlight moves, the new code switches both, and redraws the five buttons with the matching plates.

**The E3 badge comes out of the demo's logo.** The logo is a compressed picture with the badge drawn into it. The script unpacks it line by line, keeps only the part with the badge and packs it again.

**Both versions use the same file names.** The demo's level has the name of the first retail mission, and some film pictures share their names with different retail pictures. The script gives the demo's files new names and changes the references to them. Film pictures that are the same in both versions are not copied twice.

## What was changed

Two retail files are changed, both in `system/apps/6r82`. All other files are copied as they are.

| File | Change |
|---|---|
| `6r82.app` | 18 instructions changed, 1,076 bytes of new code and text added |
| `data.pak` | 48 files added and 13 edited. The other 7,057 are unchanged |

**The 13 edited files:**

| Files | Change |
|---|---|
| 6 language files | E3 texts added, second wording where it differs |
| `data/level/sp_level_info.txt` | Films, briefing and map of the E3 level |
| `data/level/sp_end_animations.txt` | Victory film |
| `data/level/level_time.txt` | Name of the place and time |
| `data/level/ingame_levelmaps.txt` | Map during play |
| `data/level/reserves.txt` | The demo's reserves for the level |
| `menus/mainmenu.menu` | Fifth button, second background, E3 badge |
| `build.dat` | Text on the splash screen |

**The added files:**

| Files | Content |
|---|---|
| `levels/sp_e3_pacific.tee` | The level |
| `images/level_maps/e3_briefing.tc`, `images/level_maps/ingame/E3-Pacific.tc` | Maps |
| `data/anim/`: `01-Intro`, `02-SP_briefing`, `03-SP_before`, `04-SP_won` | Films, with their sound files |
| `data/anim/ie3/` | Film pictures that differ from retail |
| `data/level/sp_campaign/e3_campaign.txt` | Campaign file |
| `data/textfile/briefing/e3_level_textscreen.txt` | Briefing |
| `data/textfile/campaign_completed_e3.txt`, `menus/save_game_e3_completed.menu` | Text and menu after the mission |
| `images/menu/Bg-e3.tc`, `e3-badge.tc`, `e3line-badge-01.tc` | Background, badge and buttons |

## Technical reference

The program is an uncompressed EPOC E32 image with ARM code, linked at `0x10000000`. File offset = address - `0x10000000` + `0x7C`.

### Expected input files

| Dump | File | SHA-256 |
|---|---|---|
| Retail v1.05 | `6r82.app` | `0dd190981ef9030097c1bf345ca4c56dead3a7a23bcd6c6e9b1650c83fb9041b` |
| Retail v1.05 | `data.pak` | `4f2a935b7431918afc2629d589c60a96ae4c685ea9a455f966a7696eb2d5051e` |
| E3 2005 demo | `6r82.app` | `0dcd1709440a0e4a4b69deca8473e20a13f424db6bc8b607d407da216e627ed5` |
| E3 2005 demo | `data.pak` | `843550f51fe49c1cf71a76919b79a22955690b3dbc5369d662e6a070b8e16830` |

### Changed instructions

Bytes are in file order.

| Address | File offset | Before | After | Purpose |
|---|---|---|---|---|
| `0x10020DB8` | `0x020E34` | `5830c4e5` | `583084e5` | Menu button: also clear the E3 plate marker |
| `0x10021350` | `0x0213CC` | `7c109fe5` | `2d4c06eb` | Menu button: choose retail or E3 plates |
| `0x10073A44` | `0x073AC0` | `1c40c5e5` | `1c4085e5` | Solo session: also clear the E3 marker |
| `0x10073AB4` | `0x073B30` | `f0412de9` | `cc0105ea` | Session ends: back to retail wording |
| `0x10075534` | `0x0755B0` | `c8129fe5` | `1efb04eb` | New solo game: choose the first level |
| `0x10075CE8` | `0x075D64` | `010055e3` | `77f904eb` | E3 mission does not write the autosave |
| `0x10075DA8` | `0x075E24` | `ff4004e2` | `4cf904eb` | Mark a finished campaign as E3 |
| `0x100C2614` | `0x0C2690` | `04009de5` | `fac603eb` | Main menu opens: back to retail wording |
| `0x100C26B0` | `0x0C272C` | `030050e3` | `9ac603ea` | Main menu: handle the E3 button |
| `0x100C2728` | `0x0C27A4` | `0230a0e3` | `0330a0e3` | Main menu: Options is now number 3 |
| `0x100C27CC` | `0x0C2848` | `0330a0e3` | `0430a0e3` | Main menu: N-Gage Arena is now number 4 |
| `0x10110F94` | `0x111010` | `143095e5` | `d78c02eb` | Text after the mission |
| `0x10111028` | `0x1110A4` | `04109fe5` | `b98c02eb` | Menu after the mission |
| `0x1011A2FC` | `0x11A378` | `244086e5` | `096802eb` | Highlight moved: switch the look |
| `0x1013E0B0` | `0x13E12C` | `7c119fe5` | `6dd801eb` | New campaign: choose the campaign file |
| `0x1013F7E8` | `0x13F864` | `3900001b` | `b3d2011b` | E3 mission does not unlock difficulties |
| `0x101501F0` | `0x15026C` | `2800a0e3` | `2c00a0e3` | Language object: room for the wording |
| `0x1015BB5C` | `0x15BBD8` | `9ce8fbeb` | `ae6101eb` | Fetch a text: pick the wording |

Two of these only make a store wider. `strb` clears one byte, `str` clears four. That way, the unused bytes behind the original field start at zero and can hold a new marker.

### Changed header fields

| Offset | Field | Change |
|---|---|---|
| `0x18` | Code checksum, the sum of all 32-bit words | Calculated again |
| `0x30` | Code size | `0x1B4120` to `0x1B4554` |
| `0x6C` | Offset of the imports | + `0x434` |
| `0x70` | Offset of the relocations | + `0x434` |

The new code is placed at the end of the code section. It finds its texts relative to its own position, so it needs no new relocations.

### New code: `0x101B4120` to `0x101B4554`

192 instructions, followed by 9 file names or beginnings of names. The ARM source is at the end of the script, and it assembles to exactly the bytes the script inserts.

| Address | Name in the source | Purpose |
|---|---|---|
| `0x101B4120` | `disp` | Main menu choice, starts the E3 session |
| `0x101B41B4` | `level` | First level |
| `0x101B41C8` | `mode` | Set the wording |
| `0x101B41EC` | `dtor` | Session ends |
| `0x101B4204` | `top` | Main menu opens |
| `0x101B421C` | `pick` | Pick the half of a text |
| `0x101B426C` | `camp` | Recognize the E3 level, choose the campaign file |
| `0x101B42BC` | `unlock` | Skip the difficulty unlock |
| `0x101B42CC` | `autosave` | Skip the autosave |
| `0x101B42E0` | `finish` | Mark the result |
| `0x101B42F8` | `text` | Text after the mission |
| `0x101B4314` | `menu` | Menu after the mission |
| `0x101B4328` | `focus` | Switch the menu's look |
| `0x101B440C` | `skin` | Choose the button plates |
| `0x101B4420` | - | File names |

### New fields

| Object | Offset | Content |
|---|---|---|
| Solo game session | `0x1D` | 1 for an E3 session |
| Campaign | `0x07` | 1 for the E3 campaign |
| Finished campaign's result | bit 1 | Set for E3 |
| Language object | `0x28` | Wording: 0 retail, `0xE3` E3. The object grows from 40 to 44 bytes |
| Menu button | `0x59` | 1 for the E3 plates |

### Format of `data.pak`

The file starts with two 32-bit numbers: the offset of the first file's data and the number of files. After them comes one record of 17 bytes per file:

| Offset | Size | Content |
|---|---|---|
| `0x00` | 4 | Hash of the file name |
| `0x04` | 4 | Packed size |
| `0x08` | 4 | Real size |
| `0x0C` | 1 | 1 if packed with zlib |
| `0x0D` | 4 | Offset of the data |

All numbers are little-endian. File names are not stored, only their hashes. The hash works on the name in capitals, with `/` between folders:

```python
def name_hash(name):
    a, b = 0, len(name)
    for c in name.upper().replace('\\', '/').encode('latin1'):
        a = (a + b * c) & 0xffffffff
        signed = b - (1 << 32) if b >> 31 else b
        b = ((signed >> 16) + 18000 * (b & 0xffff)) & 0xffffffff
    return a & 0x7fffffff
```

The script checks that no added file has the same hash as a retail file. Unchanged files are copied in their packed form and keep their order. New files go to the end.

### Menu items

| Item | Number in the menu file |
|---|---|
| Background | `-I77,0` |
| E3 badge | `-I78,0` |
| Start game, E3, Options, N-Gage Arena, Quit | `-I0,1` to `-I0,5` |

The first two numbers exist only in the main menu. The new code looks for them first and does nothing in any other menu.

## Credits

**RazvanG**: research, development and the Complete Edition · [github.com/razvang-dev](https://github.com/razvang-dev)

**Original game:** RedLynx (developer), Nokia (publisher)

This is an unofficial, non-commercial fan project. It is not made, approved or supported by Nokia or RedLynx. Pathway to Glory, N-Gage and Nokia are trademarks of their respective owners, and all original game content belongs to them.
