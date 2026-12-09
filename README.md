# slot-enhanced

**slot-enhanced** est un fork de [slot.](https://github.com/slot-cfw/slot) v1.16.0 pour les
consoles Anbernic H700 en 3:2 (**RG34XXSP, RG35XXH, RG35XXSP**…). Il garde tout ce que fait slot
pour le Game Boy, le Game Boy Color et la GBA, et ajoute quatre consoles de salon et portables,
rangées sur les mêmes étagères.

**[Télécharger la dernière version](https://github.com/Mikasway/slot-enhanced/releases/latest)**
— copie le contenu du zip à la racine de la carte SD et lis `LISEZMOI.txt`. Les versions suivantes
s'installent depuis la console : *Réglages > Système > Mises à jour*.

## Ce que slot-enhanced ajoute à slot

### Nouvelles consoles

| Console | Émulateur | Sur l'étagère |
|---|---|---|
| **NES** | FCEUmm | vraie cartouche NES, avec sa vraie étiquette |
| **Super Nintendo** | Snes9x 2005 Plus (rapide, par défaut) ou Snes9x (précis) | vraie cartouche US ou PAL / Super Famicom selon la région du jeu |
| **PlayStation** | PCSX ReARMed | disque avec sa vraie sérigraphie |
| **PSP** | PPSSPP autonome d'Anbernic (GPU), ou cœur PPSSPP intégré en secours | UMD avec l'écran titre du jeu |

- **PlayStation** : changement de disque pour les jeux multi-disques (`.m3u`, menu en jeu > Disque),
  sticks analogiques transmis comme une manette DualShock, rendu graphique sur un second cœur du
  processeur, L2/R2, avance rapide (SELECT + R2).
- **PSP** : slot se met en retrait et lance le PPSSPP de l'OS Anbernic, livré dans `System/PPSSPP`
  avec les bibliothèques dont il a besoin ; il revient quand on quitte PPSSPP. S'il ne peut pas
  démarrer, slot repasse les jeux PSP sur son cœur intégré.
- **Super Nintendo** : un jeu déjà commencé sous Snes9x y reste, pour garder sa sauvegarde de reprise.

### Image et confort de jeu

- Filtres pour les consoles : **Net, Brut, Lisse, Lignes, CRT, LCD 1x, LCD PSP**
  (SELECT + A/B, ou menu en jeu > Écran), image plein écran ou format d'origine (SELECT + Y).
- **Avance rapide réelle** sur les consoles : les images non affichées ne sont ni recopiées ni
  dessinées.
- **Processeur à pleine vitesse** pendant les jeux console, rendu à son réglage habituel ensuite.
- Retour arrière désactivé par défaut sur NES et SNES (leurs sauvegardes d'état sont lourdes),
  activable dans le menu en jeu ; absent sur PS1 et PSP.

### Images des jeux

- *Réglages > Réseau > Récupérer les images* trouve, pour chaque jeu sans image : la **vraie
  étiquette** des cartouches NES et SNES (découpée dans une photo de la vraie cartouche), la
  **vraie sérigraphie** des disques PS1, l'**écran titre** des jeux PSP.
- *Réglages > Réseau > Remplacer les images* refait toutes les images, celles déjà présentes
  comprises.

### Interface et système

- Interface **en français** par défaut, en anglais au choix (*Réglages > Système > Langue*).
- **Mises à jour depuis ce dépôt** : la console lit les releases de slot-enhanced ; BaseOS reste
  sur le canal officiel. Les mises à jour du slot officiel ne sont plus proposées, car elles
  remplaceraient slot-enhanced et effaceraient les cœurs ajoutés.
- Corrections propres au fork, dont le gel à la sortie d'un jeu SNES (une boucle dans le menu)
  et un chien de garde qui note dans `Logs/slot.log` ce que faisait slot s'il se fige.

## Sources et crédits

slot-enhanced réunit le travail de beaucoup de monde :

- **[slot.](https://github.com/slot-cfw/slot)** (slot-cfw), le frontend Game Boy sur lequel tout
  repose, et **BaseOS**, le système qui le fait tourner.
- **[slot.ps1](https://github.com/gmaster1998/slot.ps1)** (gmaster1998) : le point de départ de la
  prise en charge de la PlayStation et de la Super Nintendo.
- **[Slot. for the TrimUI Brick](https://github.com/LordNordyx/Slot-Brick)** (LordNordyx) : les
  dessins des cartouches NES et SNES, les cœurs FCEUmm, Snes9x et PCSX ReARMed précompilés, les
  listes de photos de cartouches et la méthode de découpage des étiquettes, la recherche des noms
  de jeux (`thumbs.rs`).
- **[Anbernic H700 StockOS Modification](https://github.com/cbepx-me/Anbernic-H700-RG-xx-StockOS-Modification)**
  (cbepx-me) : la référence qui a montré comment l'OS Anbernic lance son PPSSPP.
- **L'OS d'origine Anbernic** : le PPSSPP autonome, sa SDL avec le pilote « mali » et sa
  configuration. Le pilote GPU Mali, propriétaire, n'est pas publié ici.
- Émulateurs libretro : [FCEUmm](https://github.com/libretro/libretro-fceumm),
  [Snes9x](https://github.com/libretro/snes9x),
  [Snes9x 2005](https://github.com/libretro/snes9x2005) (compilé pour le H700),
  [PCSX ReARMed](https://github.com/libretro/pcsx_rearmed),
  [PPSSPP](https://github.com/hrydgard/ppsspp) v1.20.4 (compilé pour le H700, avec le correctif de
  `cores/ppsspp`).
- Images : la [LaunchBox Games Database](https://gamesdb.launchbox-app.com) (photos de cartouches
  et de disques) et [libretro-thumbnails](https://github.com/libretro-thumbnails/libretro-thumbnails)
  (jaquettes et écrans titres).
- Filtres : lcd1x de jdgleaver (d'après lcd3x de Gigaherz) et psp_color de hunterk et Pokefan531.

Le détail des licences est dans `System/licenses/` de chaque release, avec le patch complet de
slot-enhanced par rapport à slot v1.16.0.

## Développement

- Construire et publier une release : `tools/make-enhanced-release.sh VERSION` produit le zip et
  `versions.json` ; une branche `release-vVERSION` qui les contient est publiée par le workflow
  *Publish release* puis supprimée.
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
