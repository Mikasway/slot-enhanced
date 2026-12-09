//! The faces of the home console games: a PlayStation disc, drawn per pixel, and the NES and
//! Super Nintendo carts, drawn from SVG outlines. None of them has a clear finish.

use std::sync::OnceLock;

use slot_store::Cart;

use crate::cart::{label_colour, label_text, CartFace};
use crate::text;

/// The disc is as tall as a GBA cart, so it rests on the shelf at the same height.
pub const DISC_W: u32 = 212;
pub const DISC_H: u32 = 212;


const MIN_PX: f32 = 10.0;

const DISC_RIM: f32 = 3.0;
const DISC_RIM_INK: [u8; 3] = [0x30, 0x32, 0x38];
const DISC_RING_NEAR: [u8; 3] = [0xea, 0xed, 0xf1];
const DISC_RING_FAR: [u8; 3] = [0xb2, 0xb7, 0xc0];

const NEUTRAL: [u8; 3] = [0x80, 0x80, 0x80];

struct Disc {
    cx: f32,
    cy: f32,
    outer: f32,
    hole: f32,
    print_from: f32,
}

fn disc() -> Disc {
    let outer = DISC_W.min(DISC_H) as f32 / 2.0 - 1.0;
    Disc {
        cx: DISC_W as f32 / 2.0,
        cy: DISC_H as f32 / 2.0,
        outer,
        hole: outer * 0.125,
        print_from: outer * 0.40,
    }
}

fn disc_cover(d: &Disc, x: u32, y: u32) -> (f32, f32, f32, f32) {
    let (dx, dy) = (x as f32 + 0.5 - d.cx, y as f32 + 0.5 - d.cy);
    let r = (dx * dx + dy * dy).sqrt();
    let cover = (d.outer - r + 0.5).clamp(0.0, 1.0) * (r - d.hole + 0.5).clamp(0.0, 1.0);
    (cover, r, dx, dy)
}

/// How much of each pixel the disc covers: a ring with a hole in the middle.
pub fn disc_mask() -> &'static [u8] {
    static MASK: OnceLock<Vec<u8>> = OnceLock::new();
    MASK.get_or_init(|| {
        let d = disc();
        let mut out = Vec::with_capacity((DISC_W * DISC_H) as usize);
        for y in 0..DISC_H {
            for x in 0..DISC_W {
                out.push((disc_cover(&d, x, y).0 * 255.0).round() as u8);
            }
        }
        out
    })
}

/// The disc with a neutral grey print, for the places that only need its shape and shading.
pub fn disc_paint() -> &'static [u8] {
    static PAINT: OnceLock<Vec<u8>> = OnceLock::new();
    PAINT.get_or_init(|| {
        let label = solid(DISC_W, DISC_H, NEUTRAL);
        disc_render(&label, NEUTRAL)
    })
}

fn lerp(a: [u8; 3], b: [u8; 3], num: u32, den: u32) -> [u8; 3] {
    let mut out = [0u8; 3];
    for c in 0..3 {
        out[c] = ((a[c] as u32 * (den - num) + b[c] as u32 * num) / den) as u8;
    }
    out
}

fn solid(w: u32, h: u32, c: [u8; 3]) -> Vec<u8> {
    let mut rgba = Vec::with_capacity((w * h * 4) as usize);
    for _ in 0..w * h {
        rgba.extend_from_slice(&[c[0], c[1], c[2], 255]);
    }
    rgba
}

fn ink(bg: [u8; 3]) -> [u8; 3] {
    let luma = 0.2126 * bg[0] as f32 + 0.7152 * bg[1] as f32 + 0.0722 * bg[2] as f32;
    if luma > 140.0 {
        [0x1a, 0x18, 0x16]
    } else {
        [0xf4, 0xf1, 0xea]
    }
}

/// The cover art (or `label`) printed on a round face with a silver hub and a hole in the middle.
fn disc_render(label: &[u8], backing: [u8; 3]) -> Vec<u8> {
    let (w, h) = (DISC_W, DISC_H);
    let d = disc();
    let mut rgba = vec![0u8; (w * h * 4) as usize];
    for y in 0..h {
        for x in 0..w {
            let (cover, r, dx, dy) = disc_cover(&d, x, y);
            if cover <= 0.0 {
                continue;
            }
            let i = ((y * w + x) * 4) as usize;
            let mut c = if r >= d.print_from {
                let a = label[i + 3] as u32;
                let mut c = [0u8; 3];
                for k in 0..3 {
                    c[k] = ((label[i + k] as u32 * a + backing[k] as u32 * (255 - a) + 127) / 255)
                        as u8;
                }
                c
            } else {
                let t = ((r - d.hole) / (d.print_from - d.hole)).clamp(0.0, 1.0);
                lerp(DISC_RING_NEAR, DISC_RING_FAR, (t * 255.0) as u32, 255)
            };
            let sheen = (-((dx - dy) / d.outer * 2.6).powi(2)).exp() * 0.14;
            c = c.map(|v| v + ((255 - v) as f32 * sheen) as u8);
            if (r - d.print_from).abs() < 0.9 {
                c = c.map(|v| (v as f32 * 0.72) as u8);
            }
            if r > d.outer - DISC_RIM {
                c = lerp(c, DISC_RIM_INK, 100, 255);
            }
            rgba[i..i + 3].copy_from_slice(&c);
            rgba[i + 3] = (cover * 255.0).round() as u8;
        }
    }
    rgba
}

/// A PlayStation disc with the game's cover art, or its title when it has none.
pub fn disc_face(cart: &Cart, art: Option<Vec<u8>>) -> CartFace {
    let (w, h) = (DISC_W, DISC_H);
    let title = label_text(cart);
    let label = match art {
        Some(rgba) if rgba.len() == (w * h * 4) as usize => rgba,
        _ => generated_disc_label(&title, w, h),
    };
    CartFace {
        rgba: disc_render(&label, label_colour(&title)),
        w,
        h,
    }
}

/// The title printed in a band under the hub, where the disc's print is widest.
fn generated_disc_label(title: &str, w: u32, h: u32) -> Vec<u8> {
    let bg = label_colour(title);
    let mut rgba = solid(w, h, bg);
    if let Some(font) = text::label_font() {
        let (bw, bh) = (w * 62 / 100, h * 22 / 100);
        let layout = text::fit_box(font, title, bw as f32, bh as f32, 2, 22.0, MIN_PX);
        let mut band = solid(bw, bh, bg);
        text::draw_centred(&mut band, bw, bh, &layout, ink(bg));
        let (x0, y0) = ((w - bw) / 2, h * 66 / 100);
        for y in 0..bh {
            let (src, dst) = ((y * bw * 4) as usize, (((y0 + y) * w + x0) * 4) as usize);
            rgba[dst..dst + (bw * 4) as usize].copy_from_slice(&band[src..src + (bw * 4) as usize]);
        }
    }
    rgba
}

// The NES and Super Nintendo carts are drawn from the outlines and moulded details of
// Slot. for the TrimUI Brick (github.com/LordNordyx/slot-brick, GPL-3.0): `assets/*_cart.svg` is
// the silhouette and `assets/*_cart_detail.svg` the grooves and recesses, white lit and black in
// shadow. Here they make a neutral 50% grey shell that the game's colour is blended onto, the same
// way the Game Boy carts are made.

const NES_CART_SVG: &str = include_str!("../assets/nes_cart.svg");
const NES_DETAIL_SVG: &str = include_str!("../assets/nes_cart_detail.svg");
const SNES_CART_SVG: &str = include_str!("../assets/snes_cart.svg");
const SNES_DETAIL_SVG: &str = include_str!("../assets/snes_cart_detail.svg");
const SNES_PAL_CART_SVG: &str = include_str!("../assets/snes_pal_cart.svg");
const SNES_PAL_DETAIL_SVG: &str = include_str!("../assets/snes_pal_cart_detail.svg");

/// About a Game Boy pak's size on the shelf; the NES cart is the taller shape (240x288).
pub const NES_CART_W: u32 = 276;
pub const NES_CART_H: u32 = (NES_CART_W * 288 + 120) / 240;
/// A GBA cart's width: both are wide, low carts (240x157).
pub const SNES_CART_W: u32 = 360;
pub const SNES_CART_H: u32 = (SNES_CART_W * 157 + 120) / 240;

const fn at(v: u32, of: u32, to: u32) -> u32 {
    (v * to + of / 2) / of
}

/// The portrait recess right of the grip, open to the top edge (93.2..207.8 of 240,
/// 1..193.8 of 288 in nes_cart_detail.svg).
pub const NES_LABEL_X: u32 = at(388, 1000, NES_CART_W);
pub const NES_LABEL_Y: u32 = at(4, 1000, NES_CART_H);
pub const NES_LABEL_W: u32 = at(866, 1000, NES_CART_W) - NES_LABEL_X;
pub const NES_LABEL_H: u32 = at(673, 1000, NES_CART_H) - NES_LABEL_Y;

/// The US cart's landscape recess across the top of the raised middle (47..191.3 of 240,
/// 0.5..66.7 of 157 in snes_cart_detail.svg).
pub const SNES_LABEL_X: u32 = at(196, 1000, SNES_CART_W);
pub const SNES_LABEL_Y: u32 = at(3, 1000, SNES_CART_H);
pub const SNES_LABEL_W: u32 = at(797, 1000, SNES_CART_W) - SNES_LABEL_X;
pub const SNES_LABEL_H: u32 = at(425, 1000, SNES_CART_H) - SNES_LABEL_Y;

/// The PAL and Super Famicom cart's wider, lower recess (29.5..210.8 of 240, 10.5..72.5 of 157).
pub const SNES_PAL_LABEL_X: u32 = at(123, 1000, SNES_CART_W);
pub const SNES_PAL_LABEL_Y: u32 = at(67, 1000, SNES_CART_H);
pub const SNES_PAL_LABEL_W: u32 = at(878, 1000, SNES_CART_W) - SNES_PAL_LABEL_X;
pub const SNES_PAL_LABEL_H: u32 = at(462, 1000, SNES_CART_H) - SNES_PAL_LABEL_Y;

/// Which of the two Super Nintendo carts a game came in.
#[derive(Copy, Clone, PartialEq, Eq, Debug)]
pub enum SnesShell {
    Us,
    Pal,
}

/// A ROM named as a release outside North America (No-Intro "(Europe)", "(France)",
/// "(Japan)", GoodTools "(E)", "(F)", "(J)") came in the rounder PAL / Super Famicom cart;
/// one that names the USA, Canada or Brazil (or the world) in the US one.
pub fn snes_shell(stem: &str) -> SnesShell {
    const PAL: &[&str] = &[
        "Japan", "Europe", "Germany", "France", "Spain", "Italy", "UK", "Australia",
        "Netherlands", "Sweden", "Scandinavia", "J", "E", "G", "F", "S", "I", "A",
    ];
    let mut pal = false;
    for region in stem
        .split(['(', '['])
        .skip(1)
        .filter_map(|t| t.split([')', ']']).next())
        .flat_map(|tag| tag.split(',').map(str::trim))
    {
        if PAL.contains(&region) {
            pal = true;
        } else if matches!(region, "USA" | "Canada" | "Brazil" | "World")
            || region.len() <= 3
                && region.contains('U')
                && region.bytes().all(|b| b.is_ascii_uppercase())
        {
            return SnesShell::Us;
        }
    }
    match pal {
        true => SnesShell::Pal,
        false => SnesShell::Us,
    }
}

fn render(svg: &str, w: u32, h: u32) -> Option<resvg::tiny_skia::Pixmap> {
    let tree = usvg::Tree::from_str(svg, &usvg::Options::default()).ok()?;
    let mut pixmap = resvg::tiny_skia::Pixmap::new(w, h)?;
    let size = tree.size();
    let scale =
        resvg::tiny_skia::Transform::from_scale(w as f32 / size.width(), h as f32 / size.height());
    resvg::render(&tree, scale, &mut pixmap.as_mut());
    Some(pixmap)
}

fn svg_mask(svg: &str, w: u32, h: u32) -> Vec<u8> {
    render(svg, w, h)
        .map(|px| px.data().iter().skip(3).step_by(4).copied().collect())
        .unwrap_or_else(|| vec![255; (w * h) as usize])
}

/// A neutral grey shell: 50% grey plastic, its edge lit along the top and left and shaded along
/// the bottom and right, with the moulded detail pressed in.
fn svg_paint(cart: &str, detail: &str, w: u32, h: u32) -> Vec<u8> {
    let mask = svg_mask(cart, w, h);
    let lines = render(detail, w, h);
    let inside = |x: i64, y: i64| {
        x >= 0 && y >= 0 && x < w as i64 && y < h as i64 && mask[(y * w as i64 + x) as usize] > 127
    };
    let mut rgba = vec![0u8; (w * h * 4) as usize];
    for y in 0..h as i64 {
        for x in 0..w as i64 {
            let i = (y * w as i64 + x) as usize;
            let mut grey = 128.0 + 6.0 - 12.0 * y as f32 / h as f32;
            if (1..=3).any(|d| !inside(x, y - d) || !inside(x - d, y)) {
                grey += 22.0;
            } else if (1..=3).any(|d| !inside(x, y + d) || !inside(x + d, y)) {
                grey -= 30.0;
            }
            if let Some(px) = &lines {
                let p = &px.data()[i * 4..i * 4 + 4];
                let lit = ((p[0] as u32 * 54 + p[1] as u32 * 183 + p[2] as u32 * 19) / 256).min(
                    p[3] as u32,
                ) as f32;
                let dark = p[3] as f32 - lit;
                grey += lit * 40.0 / 255.0 - dark * 60.0 / 255.0;
            }
            let g = grey.clamp(0.0, 255.0) as u8;
            rgba[i * 4..i * 4 + 4].copy_from_slice(&[g, g, g, mask[i]]);
        }
    }
    rgba
}

pub fn nes_mask() -> &'static [u8] {
    static MASK: OnceLock<Vec<u8>> = OnceLock::new();
    MASK.get_or_init(|| svg_mask(NES_CART_SVG, NES_CART_W, NES_CART_H))
}

pub fn nes_paint() -> &'static [u8] {
    static PAINT: OnceLock<Vec<u8>> = OnceLock::new();
    PAINT.get_or_init(|| svg_paint(NES_CART_SVG, NES_DETAIL_SVG, NES_CART_W, NES_CART_H))
}

pub fn snes_mask(shell: SnesShell) -> &'static [u8] {
    static US: OnceLock<Vec<u8>> = OnceLock::new();
    static PAL: OnceLock<Vec<u8>> = OnceLock::new();
    match shell {
        SnesShell::Us => US.get_or_init(|| svg_mask(SNES_CART_SVG, SNES_CART_W, SNES_CART_H)),
        SnesShell::Pal => {
            PAL.get_or_init(|| svg_mask(SNES_PAL_CART_SVG, SNES_CART_W, SNES_CART_H))
        }
    }
}

pub fn snes_paint(shell: SnesShell) -> &'static [u8] {
    static US: OnceLock<Vec<u8>> = OnceLock::new();
    static PAL: OnceLock<Vec<u8>> = OnceLock::new();
    match shell {
        SnesShell::Us => US.get_or_init(|| {
            svg_paint(SNES_CART_SVG, SNES_DETAIL_SVG, SNES_CART_W, SNES_CART_H)
        }),
        SnesShell::Pal => PAL.get_or_init(|| {
            svg_paint(SNES_PAL_CART_SVG, SNES_PAL_DETAIL_SVG, SNES_CART_W, SNES_CART_H)
        }),
    }
}

/// A rounded rectangle with its own radius on the top and the bottom corners.
fn rounded(x: f32, y: f32, rect: (f32, f32, f32, f32), radii: (f32, f32)) -> bool {
    let (x0, y0, x1, y1) = rect;
    if x < x0 || x >= x1 || y < y0 || y >= y1 {
        return false;
    }
    let (r, cy) = if y < y0 + radii.0 {
        (radii.0, y0 + radii.0)
    } else if y > y1 - radii.1 {
        (radii.1, y1 - radii.1)
    } else {
        return true;
    };
    let dx = if x < x0 + r {
        x0 + r - x
    } else if x > x1 - r {
        x - (x1 - r)
    } else {
        return true;
    };
    dx * dx + (y - cy) * (y - cy) <= r * r
}

/// The PSP's UMD, drawn from `assets/umd.png` (224x224, its body filled in).
const UMD_PNG: &[u8] = include_bytes!("../assets/umd.png");
pub const UMD_W: u32 = 224;
pub const UMD_H: u32 = 224;
/// Where a game's cover art is stuck on: over the round window in the middle of the front.
pub const UMD_LABEL_X: u32 = 34;
pub const UMD_LABEL_Y: u32 = 46;
pub const UMD_LABEL_W: u32 = 156;
pub const UMD_LABEL_H: u32 = 104;
const UMD_LABEL_CORNER: f32 = 8.0;

pub fn umd_paint() -> &'static [u8] {
    static PAINT: OnceLock<Vec<u8>> = OnceLock::new();
    PAINT.get_or_init(|| {
        crate::art::decode_png_bytes(UMD_PNG)
            .filter(|(rgba, w, h)| (*w, *h) == (UMD_W, UMD_H) && rgba.len() == (w * h * 4) as usize)
            .map(|(rgba, _, _)| rgba)
            .unwrap_or_else(|| {
                // Without the asset, a plain rounded square keeps the shelf drawing.
                let mut rgba = Vec::with_capacity((UMD_W * UMD_H * 4) as usize);
                for y in 0..UMD_H {
                    for x in 0..UMD_W {
                        let inside = rounded(
                            x as f32 + 0.5,
                            y as f32 + 0.5,
                            (8.0, 8.0, UMD_W as f32 - 8.0, UMD_H as f32 - 8.0),
                            (40.0, 24.0),
                        );
                        rgba.extend_from_slice(&[0xf4, 0xf4, 0xf6, if inside { 255 } else { 0 }]);
                    }
                }
                rgba
            })
    })
}

pub fn umd_mask() -> &'static [u8] {
    static MASK: OnceLock<Vec<u8>> = OnceLock::new();
    MASK.get_or_init(|| umd_paint().iter().skip(3).step_by(4).copied().collect())
}

/// A UMD with the game's cover art stuck on its front, or, with none, the bare UMD with the
/// game's title printed above its window.
pub fn umd_face(cart: &Cart, art: Option<Vec<u8>>) -> CartFace {
    let (w, h) = (UMD_W, UMD_H);
    let mut rgba = umd_paint().to_vec();
    let (lx, ly, lw, lh) = (UMD_LABEL_X, UMD_LABEL_Y, UMD_LABEL_W, UMD_LABEL_H);
    let title = label_text(cart);
    match art {
        Some(label) if label.len() == (lw * lh * 4) as usize => {
            let rect = (0.0, 0.0, lw as f32, lh as f32);
            let radii = (UMD_LABEL_CORNER, UMD_LABEL_CORNER);
            for y in 0..lh {
                for x in 0..lw {
                    let (fx, fy) = (x as f32 + 0.5, y as f32 + 0.5);
                    if !rounded(fx, fy, rect, radii) {
                        continue;
                    }
                    let edge = !rounded(fx - 1.2, fy, rect, radii)
                        || !rounded(fx + 1.2, fy, rect, radii)
                        || !rounded(fx, fy - 1.2, rect, radii)
                        || !rounded(fx, fy + 1.2, rect, radii);
                    let s = ((y * lw + x) * 4) as usize;
                    let d = (((ly + y) * w + lx + x) * 4) as usize;
                    let a = label[s + 3] as u32;
                    for c in 0..3 {
                        let v = (label[s + c] as u32 * a + rgba[d + c] as u32 * (255 - a)) / 255;
                        rgba[d + c] = if edge { (v * 3 / 4) as u8 } else { v as u8 };
                    }
                }
            }
        }
        _ => {
            if let Some(font) = text::label_font() {
                let (bw, bh) = (w * 64 / 100, h * 13 / 100);
                let layout = text::fit_box(font, &title, bw as f32, bh as f32, 2, 18.0, MIN_PX);
                let cov = text::coverage(bw, bh, &layout);
                let (x0, y0) = ((w - bw) / 2, h * 9 / 100);
                let inkc = [0x4a, 0x48, 0x5c];
                for y in 0..bh {
                    for x in 0..bw {
                        let a = cov[(y * bw + x) as usize] as u32;
                        if a == 0 {
                            continue;
                        }
                        let d = (((y0 + y) * w + x0 + x) * 4) as usize;
                        for c in 0..3 {
                            rgba[d + c] =
                                ((inkc[c] as u32 * a + rgba[d + c] as u32 * (255 - a)) / 255) as u8;
                        }
                    }
                }
            }
        }
    }
    CartFace { rgba, w, h }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_disc_has_a_hole_and_a_round_edge() {
        let m = disc_mask();
        assert_eq!(m.len(), (DISC_W * DISC_H) as usize);
        let at = |x: u32, y: u32| m[(y * DISC_W + x) as usize];
        assert_eq!(at(DISC_W / 2, DISC_H / 2), 0, "the middle is a hole");
        assert_eq!(at(0, 0), 0, "the corners are empty");
        assert_eq!(at(DISC_W / 2, DISC_H / 4), 255, "the print is solid");
    }

    #[test]
    fn the_cart_paints_and_masks_are_their_size() {
        for shell in [SnesShell::Us, SnesShell::Pal] {
            assert_eq!(snes_mask(shell).len(), (SNES_CART_W * SNES_CART_H) as usize);
            assert_eq!(snes_paint(shell).len(), (SNES_CART_W * SNES_CART_H * 4) as usize);
        }
        assert_eq!(nes_mask().len(), (NES_CART_W * NES_CART_H) as usize);
        assert_eq!(nes_paint().len(), (NES_CART_W * NES_CART_H * 4) as usize);
        assert_eq!(disc_paint().len(), (DISC_W * DISC_H * 4) as usize);
    }

    #[test]
    fn the_svg_outlines_draw_a_solid_cart() {
        let m = nes_mask();
        let mid = ((NES_CART_H / 2) * NES_CART_W + NES_CART_W / 2) as usize;
        assert_eq!(m[mid], 255, "the middle of the NES cart is solid");
        let m = snes_mask(SnesShell::Pal);
        assert_eq!(m[0], 0, "the PAL cart's corner is round");
    }

    #[test]
    fn the_umd_asset_decodes_to_its_size_with_a_see_through_corner() {
        assert_eq!(umd_paint().len(), (UMD_W * UMD_H * 4) as usize);
        assert_eq!(umd_mask()[0], 0);
        assert_eq!(umd_mask()[((UMD_H / 2) * UMD_W + UMD_W / 2) as usize], 255);
    }

    #[test]
    fn a_european_or_japanese_rom_gets_the_pal_cart() {
        assert_eq!(snes_shell("Super Mario World (Europe)"), SnesShell::Pal);
        assert_eq!(snes_shell("Super Mario World (France)"), SnesShell::Pal);
        assert_eq!(snes_shell("Super Mario World (Japan)"), SnesShell::Pal);
        assert_eq!(snes_shell("Super Mario World (USA)"), SnesShell::Us);
        assert_eq!(snes_shell("Super Mario World (Japan, USA)"), SnesShell::Us);
        assert_eq!(snes_shell("Super Mario World"), SnesShell::Us);
    }
}
