# PPSSPP for slot-enhanced

`ppsspp_libretro.so` is built from PPSSPP v1.20.4 (`build.sh`) with one fix,
`slot-enhanced.patch`: `retro_unload_game` and `retro_reset` wait for PPSSPP's boot thread
before freeing the PSP's memory, so ejecting or resetting a game in its first seconds no longer
crashes the frontend.

slot hands cores no GPU context, so PPSSPP renders in software at 480x272. slot-retro also keeps
the PPSSPP library mapped once loaded (`keep_mapped` in `libretro.rs`), as PPSSPP leaves
thread-exit hooks pointing into it.

PPSSPP's `assets` folder goes in `BIOS/PPSSPP/` on the card.
