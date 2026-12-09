//! The faces of the home console games: a PlayStation disc and a Super Nintendo cartridge.
//! Both are drawn per pixel, so they need no shell asset, and neither has a clear finish.

use std::sync::OnceLock;

use slot_store::Cart;

use crate::cart::{label_colour, label_text, CartFace};
use crate::text;

/// The disc is as tall as a GBA cart, so it rests on the shelf at the same height.
pub const DISC_W: u32 = 212;
pub const DISC_H: u32 = 212;

pub const SNES_W: u32 = 360;
pub const SNES_H: u32 = 246;
pub const SNES_LABEL_X: u32 = 32;
pub const SNES_LABEL_Y: u32 = 12;
pub const SNES_LABEL_W: u32 = 296;
pub const SNES_LABEL_H: u32 = 100;

const MAX_LINES: usize = 3;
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

fn generated_disc_label(title: &str, w: u32, h: u32) -> Vec<u8> {
    let bg = label_colour(title);
    let mut rgba = solid(w, h, bg);
    if let Some(font) = text::label_font() {
        let layout = text::fit_box(
            font,
            title,
            w as f32 * 0.56,
            h as f32 * 0.30,
            MAX_LINES,
            26.0,
            MIN_PX,
        );
        text::draw_centred(&mut rgba, w, h, &layout, ink(bg));
    }
    rgba
}

const SNES_BODY: [u8; 3] = [0xac, 0xb8, 0xbb];
const SNES_BRASS: [u8; 3] = [0xa6, 0x8e, 0x46];
const SNES_GROOVES: [f32; 2] = [58.0, 302.0];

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

/// The cartridge of the European and Japanese Super Nintendo seen from the front: one rounded
/// rectangle with a small notch at the top where each side column meets the middle.
fn snes_inside(x: f32, y: f32) -> bool {
    let notch = y < 3.0 && SNES_GROOVES.iter().any(|g| (x - g).abs() < 1.2);
    !notch && rounded(x, y, (0.0, 0.0, SNES_W as f32, SNES_H as f32), (9.0, 12.0))
}

fn snes_slot(x: f32, y: f32) -> bool {
    rounded(x, y, (69.0, 147.0, 291.0, 171.0), (12.0, 12.0))
}

fn snes_sticker(x: f32, y: f32) -> bool {
    let (x0, y0) = (SNES_LABEL_X as f32, SNES_LABEL_Y as f32);
    let rect = (x0, y0, x0 + SNES_LABEL_W as f32, y0 + SNES_LABEL_H as f32);
    rounded(x, y, rect, (3.0, 3.0))
}

fn shade(c: [u8; 3], k: f32) -> [u8; 3] {
    c.map(|v| (v as f32 * k).clamp(0.0, 255.0) as u8)
}

fn snes_hits(x: u32, y: u32) -> u32 {
    let (fx, fy) = (x as f32, y as f32);
    [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)]
        .into_iter()
        .filter(|(ox, oy)| snes_inside(fx + ox, fy + oy))
        .count() as u32
}

/// How much of each pixel the Super Nintendo cartridge covers.
pub fn snes_mask() -> &'static [u8] {
    static MASK: OnceLock<Vec<u8>> = OnceLock::new();
    MASK.get_or_init(|| {
        let mut out = Vec::with_capacity((SNES_W * SNES_H) as usize);
        for y in 0..SNES_H {
            for x in 0..SNES_W {
                out.push((snes_hits(x, y) * 255 / 4) as u8);
            }
        }
        out
    })
}

/// The cartridge with a neutral grey sticker, for the places that only need its shape.
pub fn snes_paint() -> &'static [u8] {
    static PAINT: OnceLock<Vec<u8>> = OnceLock::new();
    PAINT.get_or_init(|| {
        let label = solid(SNES_LABEL_W, SNES_LABEL_H, NEUTRAL);
        snes_render(&label, NEUTRAL)
    })
}

/// Drawn per pixel after a photo of the real thing: light grey shell, two side columns with
/// five grip grooves each and a screw at the foot, a middle block with a long recess in three
/// fields, and the sticker with the cover art.
fn snes_render(label: &[u8], backing: [u8; 3]) -> Vec<u8> {
    let (w, h) = (SNES_W, SNES_H);
    let (lw, lh) = (SNES_LABEL_W, SNES_LABEL_H);
    let mut rgba = vec![0u8; (w * h * 4) as usize];
    let (wf, hf) = (w as f32, h as f32);
    for y in 0..h {
        for x in 0..w {
            let hit = snes_hits(x, y);
            if hit == 0 {
                continue;
            }
            let (cx, cy) = (x as f32 + 0.5, y as f32 + 0.5);
            let mut c = shade(SNES_BODY, 1.05 - 0.10 * cy / hf);
            if cx >= SNES_GROOVES[0] && cx < SNES_GROOVES[1] {
                c = shade(c, 1.03);
            }
            for g in SNES_GROOVES {
                if (cx - g).abs() < 1.0 {
                    c = shade(c, 0.80);
                } else if (cx - g - 1.5).abs() < 0.8 || (cx - g + 1.5).abs() < 0.8 {
                    c = shade(c, 1.05);
                }
            }
            for k in 0..5 {
                let yc = 20.0 + 10.8 * k as f32;
                let in_left = (5.0..16.0).contains(&cx);
                let in_right = (344.0..355.0).contains(&cx);
                if in_left || in_right {
                    if (cy - yc).abs() < 1.4 {
                        c = shade(c, 0.60);
                    } else if (cy - yc + 2.4).abs() < 1.0 {
                        c = shade(c, 1.08);
                    }
                }
            }
            if snes_slot(cx, cy) {
                c = shade(SNES_BODY, 0.86);
                if !snes_slot(cx, cy - 3.0) {
                    c = shade(SNES_BODY, 0.42);
                } else if !snes_slot(cx, cy + 1.5) || !snes_slot(cx - 1.5, cy) {
                    c = shade(SNES_BODY, 1.10);
                }
                if (cx - 140.0).abs() < 1.0 || (cx - 217.0).abs() < 1.0 {
                    c = shade(SNES_BODY, 0.70);
                }
            }
            for sx in [20.0, wf - 20.0] {
                let d = ((cx - sx).powi(2) + (cy - 224.0).powi(2)).sqrt();
                if d < 7.5 {
                    c = shade(SNES_BODY, 0.55);
                }
                if d < 5.5 {
                    let spot = ((cx - sx + 2.0).powi(2) + (cy - 224.0 + 2.0).powi(2)).sqrt();
                    c = shade(SNES_BRASS, if spot < 2.5 { 1.35 } else { 1.0 - 0.04 * d });
                }
            }
            if snes_sticker(cx, cy) {
                if x >= SNES_LABEL_X && y >= SNES_LABEL_Y {
                    let (lx, ly) = (x - SNES_LABEL_X, y - SNES_LABEL_Y);
                    if lx < lw && ly < lh {
                        let i = ((ly * lw + lx) * 4) as usize;
                        let a = label[i + 3] as u32;
                        for k in 0..3 {
                            c[k] = ((label[i + k] as u32 * a + backing[k] as u32 * (255 - a) + 127)
                                / 255) as u8;
                        }
                    }
                }
                if !snes_sticker(cx - 1.2, cy)
                    || !snes_sticker(cx + 1.2, cy)
                    || !snes_sticker(cx, cy - 1.2)
                    || !snes_sticker(cx, cy + 1.2)
                {
                    c = shade(c, 0.86);
                }
            }
            if !snes_inside(cx, cy - 2.5) {
                c = shade(c, 1.08);
            } else if !snes_inside(cx - 2.5, cy)
                || !snes_inside(cx + 2.5, cy)
                || !snes_inside(cx, cy + 2.5)
            {
                c = shade(c, 0.80);
            }
            let i = ((y * w + x) * 4) as usize;
            rgba[i..i + 3].copy_from_slice(&c);
            rgba[i + 3] = (hit * 255 / 4) as u8;
        }
    }
    rgba
}

/// A Super Nintendo cartridge with the game's cover art on its sticker, or its title.
pub fn snes_face(cart: &Cart, art: Option<Vec<u8>>) -> CartFace {
    let (lw, lh) = (SNES_LABEL_W, SNES_LABEL_H);
    let title = label_text(cart);
    let label = match art {
        Some(rgba) if rgba.len() == (lw * lh * 4) as usize => rgba,
        _ => generated_plain_label(&title, lw, lh),
    };
    CartFace {
        rgba: snes_render(&label, label_colour(&title)),
        w: SNES_W,
        h: SNES_H,
    }
}

fn generated_plain_label(title: &str, w: u32, h: u32) -> Vec<u8> {
    let bg = label_colour(title);
    let mut rgba = solid(w, h, bg);
    if let Some(font) = text::label_font() {
        let layout = text::fit_box(
            font,
            title,
            w as f32 * 0.88,
            h as f32 * 0.70,
            MAX_LINES,
            30.0,
            MIN_PX,
        );
        text::draw_centred(&mut rgba, w, h, &layout, ink(bg));
    }
    rgba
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
    fn the_snes_paint_and_mask_are_their_size() {
        assert_eq!(snes_mask().len(), (SNES_W * SNES_H) as usize);
        assert_eq!(snes_paint().len(), (SNES_W * SNES_H * 4) as usize);
        assert_eq!(disc_paint().len(), (DISC_W * DISC_H * 4) as usize);
    }
}
