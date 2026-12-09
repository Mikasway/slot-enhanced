<p align="center"><img src=".github/resources/slot-enhanced-hero.png" alt="Les cartouches, disques et UMD de slot-enhanced : Game Boy, GBA, NES, Famicom, Super Nintendo, Mega Drive, Master System, Game Gear, PlayStation et PSP" width="100%"></p>

<h1 align="center">slot-enhanced</h1>

<p align="center">
<b>slot., avec dix consoles sur ses étagères.</b><br>
Un fork de <a href="https://github.com/slot-cfw/slot">slot.</a> pour les Anbernic H700 en 3:2 : RG34XXSP, RG35XXH, RG35XXSP…
</p>

<p align="center">
<a href="https://github.com/Mikasway/slot-enhanced/releases/latest"><img src="https://img.shields.io/github/v/release/Mikasway/slot-enhanced?style=for-the-badge&label=version&color=7a5fd0" alt="Dernière version"></a>
<a href="https://github.com/Mikasway/slot-enhanced/releases"><img src="https://img.shields.io/github/downloads/Mikasway/slot-enhanced/total?style=for-the-badge&color=3f8f62" alt="Téléchargements"></a>
<img src="https://img.shields.io/badge/H700-RG34XXSP%20·%20RG35XXH%20·%20RG35XXSP-555?style=for-the-badge" alt="Consoles">
<a href="LICENSE"><img src="https://img.shields.io/badge/licence-GPL--3.0-c0392b?style=for-the-badge" alt="GPL-3.0"></a>
</p>

<p align="center">
<a href="https://github.com/Mikasway/slot-enhanced/releases/latest"><b>⬇ Télécharger</b></a> ·
<a href="#installation"><b>Installer</b></a> ·
<a href="#consoles"><b>Consoles</b></a> ·
<a href="#sources-et-crédits"><b>Crédits</b></a>
</p>

---

Dans slot., chaque jeu est une **cartouche sur une étagère** : on la choisit, on l'insère, on joue.
slot-enhanced garde tout ce que slot fait pour le Game Boy, le Game Boy Color et la GBA, et range
à côté **la NES, la Super Nintendo, la Mega Drive, la Master System, la Game Gear, la PlayStation et
la PSP**, chacune avec sa vraie cartouche, son vrai disque ou son vrai UMD.

## Points forts

- 🎮 **Dix consoles, une seule étagère.** Game Boy, GBC, GBA, NES, SNES, Mega Drive, Master System,
  Game Gear, PS1 et PSP, avec les bons émulateurs déjà installés.
- 🧩 **De vraies cartouches.** Chaque jeu prend la forme et la couleur de sa cartouche d'origine,
  d'après sa région et son éditeur : NES ou Famicom (Namco, Konami…), SNES US ou Super Famicom,
  Mega Drive européenne, japonaise, EA, Accolade, Codemasters, Virtua Racing, Sonic & Knuckles,
  Master System ou Mark III… et Zelda en or.
- 🏷️ **De vraies étiquettes.** *Récupérer les images* découpe l'étiquette dans une photo de la vraie
  cartouche, la sérigraphie dans une photo du vrai disque PS1, et pose la photo du vrai UMD sur les
  jeux PSP.
- 🚀 **La PSP à pleine vitesse.** Les jeux PSP passent par le PPSSPP de l'OS Anbernic, qui utilise
  le GPU ; slot revient tout seul quand on quitte le jeu.
- ⚡ **Rapide.** Processeur à fond pendant les jeux console, Snes9x 2005 par défaut sur SNES, rendu
  PS1 sur un second cœur, avance rapide réelle.
- 🖼️ **Filtres d'image** : Net, Brut, Lisse, Lignes, CRT, LCD 1x et LCD PSP, plein écran ou format
  d'origine.
- 🇫🇷 **En français**, ou en anglais au choix.
- 🔄 **Mises à jour depuis la console**, directement depuis ce dépôt.

## Installation

1. Télécharge `slot-enhanced-vX.Y.Z-h700.zip` dans les
   [releases](https://github.com/Mikasway/slot-enhanced/releases/latest).
2. Copie le contenu du zip à la racine de la carte SD de slot (par-dessus slot v1.16.0) : tes jeux,
   sauvegardes et réglages sont gardés.
3. Range tes jeux dans `Games/<CONSOLE>` (voir le tableau), puis lance la console.

Les versions suivantes s'installent depuis la console : *Réglages > Système > Mises à jour*.
Tout le détail est dans `LISEZMOI.txt`, à la racine du zip.

## Consoles

| Console | Dossier | Émulateur | Sur l'étagère |
|---|---|---|---|
| **Game Boy / Color** | `GB` `GBC` | mGBA, Gambatte | cartouche Game Boy |
| **Game Boy Advance** | `GBA` | mGBA, gpSP | cartouche GBA |
| **NES / Famicom** | `NES` | FCEUmm | cartouche NES ou Famicom, avec sa vraie étiquette |
| **Super Nintendo** | `SNES` | Snes9x 2005 Plus (rapide) ou Snes9x (précis) | cartouche US ou Super Famicom / PAL |
| **Mega Drive / Genesis** | `MD` | Genesis Plus GX | cartouche de la région et de l'éditeur |
| **Master System** | `SMS` | Genesis Plus GX | cartouche Master System ou Mark III |
| **Game Gear** | `GG` | Genesis Plus GX | cartouche Game Gear |
| **PlayStation** | `PS1` | PCSX ReARMed | disque avec sa vraie sérigraphie |
| **PSP** | `PSP` | PPSSPP d'Anbernic (GPU), cœur PPSSPP en secours | UMD |

- **PlayStation** : changement de disque (`.m3u`, menu en jeu > Disque), sticks analogiques
  (manette DualShock), L2/R2, avance rapide (SELECT + R2).
- **Mega Drive** : manette 6 boutons (L1/X/R1 = X/Y/Z, SELECT = Mode).
- **Super Nintendo** : un jeu commencé sous Snes9x y reste, pour garder sa sauvegarde de reprise.
- **PSP** : slot se met en retrait et lance le PPSSPP de l'OS Anbernic (livré dans `System/PPSSPP`).
  S'il ne peut pas démarrer, slot repasse les jeux PSP sur son cœur intégré.

## Images des jeux

*Réglages > Réseau > Récupérer les images* (Wi-Fi) habille chaque jeu qui n'a pas encore d'image :

| Console | Image |
|---|---|
| NES, Famicom, SNES, Mega Drive, Master System, Game Gear | la vraie étiquette, découpée dans une photo de la cartouche de la bonne région |
| PlayStation | la vraie sérigraphie du disque (sinon la jaquette) |
| PSP | la photo du vrai UMD (sinon l'écran titre) |

*Remplacer les images*, juste en dessous, refait tout, images existantes comprises. On peut aussi
poser ses propres images dans `Labels/<CONSOLE>/<nom du jeu>.png`.

## Commandes en jeu

| Touches | Action |
|---|---|
| **SELECT + A / B** | filtre d'image précédent / suivant |
| **SELECT + Y** | plein écran ⇄ format d'origine |
| **SELECT + R2** | avance rapide (PS1) |
| **Menu en jeu** | écran, filtres, disque (PS1), cœur SNES, retour arrière… |

## Sources et crédits

slot-enhanced réunit le travail de beaucoup de monde :

- **[slot.](https://github.com/slot-cfw/slot)** (Brandon Kowalski, slot-cfw) : le frontend sur lequel
  tout repose, son art par [Markus](https://github.com/MarkusMaribu), et **BaseOS**, le système qui
  le fait tourner.
- **[slot. for Android](https://github.com/Baggio94/slot-for-android)** (Baggio94) : les moules des
  cartouches NES / Famicom, Super Nintendo, Mega Drive, Master System et Game Gear, dessinés par
  Siham d'après les captures *support-2D* de [ScreenScraper](https://www.screenscraper.fr), et le
  choix de la forme et de la couleur de chaque cartouche (`home.rs`, `famicom.tsv`,
  `home_shells.tsv`).
- **[slot.ps1](https://github.com/gmaster1998/slot.ps1)** (gmaster1998) : le point de départ de la
  prise en charge de la PlayStation et de la Super Nintendo.
- **[Slot. for the TrimUI Brick](https://github.com/LordNordyx/Slot-Brick)** (LordNordyx) : les cœurs
  FCEUmm, Snes9x et PCSX ReARMed précompilés, les listes de photos NES, Famicom, SNES et PS1, la
  méthode de découpage des étiquettes et son générateur de listes (adapté ici dans
  `tools/make-cart-labels.py` pour la PSP et les consoles Sega), la recherche des noms de jeux
  (`thumbs.rs`).
- **[Anbernic H700 StockOS Modification](https://github.com/cbepx-me/Anbernic-H700-RG-xx-StockOS-Modification)**
  (cbepx-me) : la référence qui a montré comment l'OS Anbernic lance son PPSSPP.
- **L'OS d'origine Anbernic** : le PPSSPP autonome, sa SDL avec le pilote « mali » et sa
  configuration. Le pilote GPU Mali, propriétaire, n'est pas publié ici.
- Émulateurs : [mGBA](https://github.com/mgba-emu/mgba), [gpSP](https://github.com/libretro/gpsp),
  [Gambatte](https://github.com/libretro/gambatte-libretro),
  [FCEUmm](https://github.com/libretro/libretro-fceumm), [Snes9x](https://github.com/libretro/snes9x),
  [Snes9x 2005](https://github.com/libretro/snes9x2005) (compilé pour le H700),
  [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) (Eke-Eke, Charles MacDonald ;
  compilé pour le H700, licence non commerciale),
  [PCSX ReARMed](https://github.com/libretro/pcsx_rearmed),
  [PPSSPP](https://github.com/hrydgard/ppsspp) v1.20.4 (compilé pour le H700, avec le correctif de
  `cores/ppsspp`).
- Images : la [LaunchBox Games Database](https://gamesdb.launchbox-app.com) (photos de cartouches,
  de disques et d'UMD) et [libretro-thumbnails](https://github.com/libretro-thumbnails/libretro-thumbnails)
  (jaquettes et écrans titres). Les photos sont téléchargées par la console et restent la propriété
  de leurs auteurs.
- Filtres : lcd1x de jdgleaver (d'après lcd3x de Gigaherz) et psp_color de hunterk et Pokefan531.

Le détail des licences est dans `System/licenses/` de chaque release, avec le patch complet de
slot-enhanced par rapport à slot v1.16.0. slot-enhanced est un projet non officiel, sans lien avec
les auteurs de slot. ni avec Anbernic.

## Développement

- Construire et publier une release : `tools/make-enhanced-release.sh VERSION` produit le zip et
  `versions.json` ; une branche `release-vVERSION` qui les contient est publiée par le workflow
  *Publish release*, puis supprimée.
- Refaire les listes de photos d'étiquettes : pousser une branche `cart-labels-*` ; le workflow
  *Cart label lists* lance `tools/make-cart-labels.py` et y ajoute les listes et des photos
  d'exemple pour vérifier les découpes.
- Le cœur PPSSPP libretro se construit avec `cores/ppsspp/build.sh`.

La suite de cette page est le README d'origine de slot.

---

<div align="center">

<img align="top" src=".github/resources/hero.webp" width="100%" alt="slot. A bespoke, Game Boy-centric frontend for the Anbernic RG SP."><br><a href="https://github.com/slot-cfw/slot/releases/latest"><img align="top" src="https://badges.slot-cfw.fyi/release.svg" width="20.7142%" alt="Download"></a><a href="https://slot-cfw.fyi"><img align="top" src=".github/resources/badges/guide.svg" width="19.5238%" alt="Guide"></a><a href="https://discord.gg/NYRWsSuPUu"><img align="top" src=".github/resources/badges/discord.svg" width="19.5238%" alt="Discord"></a><a href="https://github.com/slot-cfw/slot/stargazers"><img align="top" src="https://badges.slot-cfw.fyi/stars.svg" width="19.5238%" alt="Stars"></a><a href="https://github.com/slot-cfw/slot/releases"><img align="top" src="https://badges.slot-cfw.fyi/downloads.svg" width="20.7142%" alt="Downloads"></a>

</div>

---

# What is slot?

A bespoke, Game Boy-centric frontend for the Anbernic RG SP.

Has support for GBA, GBC, and GB titles only.

---

# What does it look like?

<p align="center">
<img src=".github/resources/screenshots/carousel.gif" width="48%" alt="Scrolling the cart carousel across the Game Boy Advance, Game Boy and Game Boy Color shelves">
<img src=".github/resources/screenshots/core-picker.gif" width="48%" alt="Flipping a cart to its circuit board to choose mGBA or gpSP">
</p>

<p align="center">
<img src=".github/resources/screenshots/link.gif" width="96.5%" alt="Two SPs racing in Mario Kart over the emulated link">
</p>

---

# Supported Devices

| Device                | Since Version |
|-----------------------|---------------|
| Anbernic RG SP        | Always        |
| Anbernic RG 34XX      | 1.4.0         |
| Anbernic RG 34XXSP    | 1.4.0         |

## Devices I never wanted to support that slot works on

| Device                | Since Version |
|-----------------------|---------------|
| Anbernic RG 35XXSP    | 1.5.0         |
| Anbernic RG 35XX Plus | 1.5.0         |
| Anbernic RG 35XX-H    | 1.7.0         |
| Anbernic RG 35XX Pro  | 1.15.0        |
| Anbernic RG 28XX      | 1.6.0         |

---

# AI Disclosure

The Rust frontend, and the SVGs on [slot-cfw.fyi](https://slot-cfw.fyi), were put together by Claude.
I reviewed everything that was produced. All documentation is 100% free-range, meatbag prose.

My goal with this project was to recreate the feeling of playing my GBA SP in the back seat as a kid,
but with a few modern creature comforts.

Nothing about this project is exciting or groundbreaking from a technological perspective, and as a
result, I delegated the glue code. mGBA, gpSP and Gambatte have been around forever and are the true stars of
this show. The incredible skeuomorphic art is the work of [Markus](https://github.com/MarkusMaribu), an
artist who saw the bare-bones version and offered to dress it up.

I understand if my use of AI is a dealbreaker for you. Just know it's the least interesting part of
what's here.

Figured I should share the end result of all the wasted water. ✌🏻

---

# Spread Joy!

I've spent a lot of time building slot.

If you enjoy using it and feel inclined to pay it forward, go do something nice for someone! ❤️
