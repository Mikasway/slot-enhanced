# slot-enhanced

Fork de [slot.](https://github.com/slot-cfw/slot) v1.16.0 pour les consoles Anbernic H700 en 3:2
(RG34XXSP, RG35XXH, RG35XXSP…), qui ajoute à côté des étagères Game Boy :

- **NES** (FCEUmm) et **Super Nintendo** (Snes9x 2005 Plus par défaut, Snes9x au choix), sur de
  vraies cartouches US ou PAL/Super Famicom, avec leurs vraies étiquettes ;
- **PlayStation** (PCSX ReARMed) : disques avec leur vraie sérigraphie, changement de disque,
  sticks DualShock, rendu sur un second cœur du processeur ;
- **PSP** : les jeux sont confiés au PPSSPP d'Anbernic (accéléré par le GPU) quand il est sur la
  carte, sinon au cœur PPSSPP intégré ;
- les filtres Net, Brut, Lisse, Lignes, CRT, LCD 1x et LCD PSP, l'avance rapide sur les consoles,
  le processeur à fond pendant les jeux, et l'interface en français (ou en anglais).

**Télécharger :** [dernière release](https://github.com/Mikasway/slot-enhanced/releases/latest).
Copie le contenu du zip à la racine de la carte SD (voir `LISEZMOI.txt`). Les releases suivantes
s'installent depuis la console : Réglages > Système > Mises à jour.

**Publier une release :** `tools/make-enhanced-release.sh` (voir l'en-tête du script).

Crédits : PlayStation et Super Nintendo d'après gmaster1998/slot.ps1 ; dessins des cartouches
NES/SNES, cœurs précompilés, listes d'étiquettes et découpage des étiquettes d'après
[Slot. for the TrimUI Brick](https://github.com/LordNordyx/slot-brick) ; filtres LCD 1x de
jdgleaver et psp_color de hunterk et Pokefan531. Le reste de ce README est celui de slot.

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
