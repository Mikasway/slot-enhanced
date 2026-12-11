use slot::bootlogo;
use slot::bootlogo::{
    chosen, compose, decode, encode, install, pending, size, Bmp, Logo, Outcome, CARD_LOGO,
    USER_LOGO,
};

const BG: [u8; 3] = [11, 14, 17];
const INK: [u8; 3] = [240, 240, 240];

fn mark() -> Bmp {
    let (width, height) = (5, 3);
    let mut rgb = vec![BG; width * height];
    rgb[width + 1] = INK;
    rgb[width + 3] = [200, 0, 0];
    Bmp { width, height, rgb }
}

fn word() -> Logo {
    Logo::Wordmark(encode(&mark()))
}

fn screen(w: usize, h: usize, fill: u8) -> Vec<u8> {
    encode(&Bmp {
        width: w,
        height: h,
        rgb: vec![[fill; 3]; w * h],
    })
}

fn at(b: &Bmp, x: usize, y: usize) -> [u8; 3] {
    b.rgb[y * b.width + x]
}

#[test]
fn a_bmp_survives_encode_and_decode_with_padded_rows() {
    let m = mark();
    let back = decode(&encode(&m)).unwrap();
    assert_eq!((back.width, back.height), (5, 3));
    assert_eq!(back.rgb, m.rgb);
}

#[test]
fn the_wordmark_is_centred_on_a_panel_of_its_background() {
    let logo = compose(&mark(), (11, 7)).unwrap();
    assert_eq!((logo.width, logo.height), (11, 7));
    assert_eq!(at(&logo, 0, 0), BG);
    assert_eq!(at(&logo, 4, 3), INK);
    assert_eq!(at(&logo, 6, 3), [200, 0, 0]);
}

#[test]
fn a_portrait_panel_gets_the_wordmark_turned_a_quarter_counter_clockwise() {
    let logo = compose(&mark(), (7, 11)).unwrap();
    assert_eq!((logo.width, logo.height), (7, 11));
    assert_eq!(at(&logo, 3, 6), INK);
    assert_eq!(at(&logo, 3, 4), [200, 0, 0]);
}

#[test]
fn a_wordmark_bigger_than_the_panel_is_refused() {
    assert!(compose(&mark(), (4, 3)).is_none());
}

#[test]
fn only_a_logo_that_differs_asks_for_the_partition_to_be_written() {
    let d = tempfile::tempdir().unwrap();
    std::fs::write(d.path().join("bootlogo.bmp"), screen(64, 48, 1)).unwrap();
    assert_eq!(pending(&word(), d.path()), None);
    install(&word(), d.path()).unwrap();
    assert_eq!(pending(&word(), d.path()), Some(Outcome::Same));
    assert_eq!(
        pending(&Logo::Wordmark(b"not a bmp".to_vec()), d.path()),
        Some(Outcome::Invalid)
    );
}

#[test]
fn the_logo_takes_the_size_of_the_one_already_on_the_panel() {
    let d = tempfile::tempdir().unwrap();
    std::fs::write(d.path().join("bootlogo.bmp"), screen(64, 48, 1)).unwrap();
    assert_eq!(install(&word(), d.path()).unwrap(), Outcome::Installed);
    let logo = std::fs::read(d.path().join("bootlogo.bmp")).unwrap();
    assert_eq!(size(&logo), Some((64, 48)));
    assert_eq!(logo.len(), screen(64, 48, 1).len());
    assert_eq!(
        std::fs::read(d.path().join("bootlogo.baseos.bmp")).unwrap(),
        screen(64, 48, 1)
    );
    assert!(!d.path().join("bootlogo.tmp").exists());
    assert_eq!(install(&word(), d.path()).unwrap(), Outcome::Same);
}

#[test]
fn a_wrong_sized_logo_is_rebuilt_at_the_size_of_the_original() {
    let d = tempfile::tempdir().unwrap();
    std::fs::write(d.path().join("bootlogo.baseos.bmp"), screen(64, 48, 1)).unwrap();
    std::fs::write(d.path().join("bootlogo.bmp"), screen(72, 48, 2)).unwrap();
    assert_eq!(install(&word(), d.path()).unwrap(), Outcome::Installed);
    let logo = std::fs::read(d.path().join("bootlogo.bmp")).unwrap();
    assert_eq!(size(&logo), Some((64, 48)));
    assert_eq!(
        std::fs::read(d.path().join("bootlogo.baseos.bmp")).unwrap(),
        screen(64, 48, 1),
        "the original was overwritten"
    );
}

#[test]
fn a_bad_wordmark_or_no_logo_to_measure_never_touches_the_partition() {
    let d = tempfile::tempdir().unwrap();
    std::fs::write(d.path().join("bootlogo.bmp"), screen(64, 48, 1)).unwrap();
    assert_eq!(
        install(&Logo::Wordmark(encode(&mark())[..20].to_vec()), d.path()).unwrap(),
        Outcome::Invalid
    );
    assert_eq!(
        std::fs::read(d.path().join("bootlogo.bmp")).unwrap(),
        screen(64, 48, 1)
    );
    assert!(!d.path().join("bootlogo.baseos.bmp").exists());

    let empty = tempfile::tempdir().unwrap();
    assert_eq!(install(&word(), empty.path()).unwrap(), Outcome::Invalid);
    assert!(!empty.path().join("bootlogo.bmp").exists());
}

#[test]
fn the_shipped_wordmark_fits_every_panel_baseos_supports() {
    let card = std::fs::read(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../card/System/bootlogo.bmp"
    ))
    .unwrap();
    let m = decode(&card).unwrap();
    for panel in [(720, 480), (640, 480), (720, 720), (480, 640)] {
        assert!(compose(&m, panel).is_some(), "{panel:?}");
    }
}

fn card_with(logos: &[(&str, &[u8])]) -> tempfile::TempDir {
    let d = tempfile::tempdir().unwrap();
    for (name, bytes) in logos {
        let path = d.path().join(name);
        std::fs::create_dir_all(path.parent().unwrap()).unwrap();
        std::fs::write(path, bytes).unwrap();
    }
    d
}

#[test]
fn a_logo_in_config_wins_over_the_shipped_one() {
    let user = screen(640, 480, 9);
    let card = card_with(&[(CARD_LOGO, &encode(&mark())), (USER_LOGO, &user)]);
    assert_eq!(chosen(card.path()), Some(Logo::Exact(user)));
}

#[test]
fn the_shipped_logo_is_used_without_one_in_config() {
    let shipped = encode(&mark());
    let card = card_with(&[(CARD_LOGO, &shipped)]);
    assert_eq!(chosen(card.path()), Some(Logo::Wordmark(shipped)));
}

#[test]
fn a_config_logo_is_chosen_whatever_it_holds() {
    let user = b"BM a 32-bit bitmap the bootloader can draw".to_vec();
    let card = card_with(&[(CARD_LOGO, &encode(&mark())), (USER_LOGO, &user)]);
    assert_eq!(chosen(card.path()), Some(Logo::Exact(user)));
}

#[test]
fn a_config_logo_is_installed_byte_for_byte() {
    let d = tempfile::tempdir().unwrap();
    std::fs::write(d.path().join("bootlogo.bmp"), screen(64, 48, 1)).unwrap();
    let user = b"BM a 32-bit bitmap the bootloader can draw".to_vec();
    assert_eq!(
        install(&Logo::Exact(user.clone()), d.path()).unwrap(),
        Outcome::Installed
    );
    assert_eq!(std::fs::read(d.path().join("bootlogo.bmp")).unwrap(), user);
    assert_eq!(
        std::fs::read(d.path().join("bootlogo.baseos.bmp")).unwrap(),
        screen(64, 48, 1)
    );
    assert_eq!(pending(&Logo::Exact(user), d.path()), Some(Outcome::Same));
}

#[test]
fn the_installed_copy_follows_the_logo_in_config() {
    let d = card_with(&[(USER_LOGO, b"mine"), (CARD_LOGO, b"shipped")]);
    bootlogo::remember(d.path());
    assert_eq!(
        std::fs::read(d.path().join(bootlogo::INSTALLED_COPY)).unwrap(),
        b"mine"
    );
}

#[test]
fn the_installed_copy_falls_back_to_the_shipped_logo() {
    let d = card_with(&[(CARD_LOGO, b"shipped")]);
    bootlogo::remember(d.path());
    assert_eq!(
        std::fs::read(d.path().join(bootlogo::INSTALLED_COPY)).unwrap(),
        b"shipped"
    );
}

#[test]
fn no_logo_on_the_card_leaves_no_installed_copy() {
    let d = tempfile::tempdir().unwrap();
    bootlogo::remember(d.path());
    assert!(!d.path().join(bootlogo::INSTALLED_COPY).exists());
}

fn pick(card: &std::path::Path, screen: &str) {
    std::fs::create_dir_all(card.join("Config")).unwrap();
    let state = slot_store::SlotState {
        boot_screen: screen.into(),
        ..Default::default()
    };
    slot_store::write_slot_state(card, &state).unwrap();
}

fn picture() -> Bmp {
    // Two by one: red then blue.
    Bmp {
        width: 2,
        height: 1,
        rgb: vec![[200, 0, 0], [0, 0, 200]],
    }
}

#[test]
fn a_boot_screen_is_scaled_by_whole_pixels_to_cover_the_panel() {
    let b = bootlogo::cover(&picture(), (6, 3)).unwrap();
    assert_eq!((b.width, b.height), (6, 3));
    for y in 0..3 {
        for x in 0..3 {
            assert_eq!(at(&b, x, y), [200, 0, 0]);
            assert_eq!(at(&b, x + 3, y), [0, 0, 200]);
        }
    }
}

#[test]
fn a_boot_screen_too_wide_for_the_panel_is_cropped_from_the_centre() {
    let wide = Bmp {
        width: 4,
        height: 1,
        rgb: vec![[1; 3], [2; 3], [3; 3], [4; 3]],
    };
    let b = bootlogo::cover(&wide, (2, 1)).unwrap();
    assert_eq!(b.rgb, vec![[2; 3], [3; 3]]);
}

#[test]
fn a_portrait_panel_gets_the_boot_screen_turned_like_the_wordmark() {
    let b = bootlogo::cover(&picture(), (1, 2)).unwrap();
    assert_eq!((b.width, b.height), (1, 2));
    let turned = compose(&picture(), (1, 2)).unwrap();
    assert_eq!(b.rgb, turned.rgb);
}

#[test]
fn a_boot_screen_is_installed_at_the_size_of_the_panel() {
    let d = tempfile::tempdir().unwrap();
    std::fs::write(d.path().join("bootlogo.bmp"), screen(64, 48, 1)).unwrap();
    let logo = Logo::Picture(encode(&picture()));
    assert_eq!(install(&logo, d.path()).unwrap(), Outcome::Installed);
    let b = decode(&std::fs::read(d.path().join("bootlogo.bmp")).unwrap()).unwrap();
    assert_eq!((b.width, b.height), (64, 48));
    assert_eq!(at(&b, 0, 0), [200, 0, 0]);
    assert_eq!(at(&b, 63, 47), [0, 0, 200]);
    assert_eq!(install(&logo, d.path()).unwrap(), Outcome::Same);
}

#[test]
fn the_original_screen_puts_baseos_logo_back() {
    let d = tempfile::tempdir().unwrap();
    std::fs::write(d.path().join("bootlogo.bmp"), screen(64, 48, 1)).unwrap();
    assert_eq!(pending(&Logo::Original, d.path()), Some(Outcome::Same));
    install(&word(), d.path()).unwrap();
    assert_eq!(
        install(&Logo::Original, d.path()).unwrap(),
        Outcome::Installed
    );
    assert_eq!(
        std::fs::read(d.path().join("bootlogo.bmp")).unwrap(),
        screen(64, 48, 1)
    );
}

#[test]
fn the_boot_screen_picked_in_the_menu_is_chosen() {
    let pic = encode(&picture());
    let shipped = encode(&mark());
    let card = card_with(&[(CARD_LOGO, &shipped), ("System/Bootscreens/Nuit.bmp", &pic)]);
    pick(card.path(), "Nuit");
    assert_eq!(chosen(card.path()), Some(Logo::Picture(pic)));

    let original = card_with(&[(CARD_LOGO, &shipped)]);
    pick(original.path(), bootlogo::ORIGINAL_SCREEN);
    assert_eq!(chosen(original.path()), Some(Logo::Original));
}

#[test]
fn a_boot_screen_gone_from_the_card_falls_back_to_the_wordmark() {
    let shipped = encode(&mark());
    let card = card_with(&[(CARD_LOGO, &shipped)]);
    pick(card.path(), "Nuit");
    assert_eq!(chosen(card.path()), Some(Logo::Wordmark(shipped)));
}

#[test]
fn a_logo_in_config_wins_over_the_boot_screen_picked() {
    let user = screen(640, 480, 9);
    let card = card_with(&[
        (USER_LOGO, &user),
        ("System/Bootscreens/Nuit.bmp", &encode(&picture())),
    ]);
    pick(card.path(), "Nuit");
    assert_eq!(chosen(card.path()), Some(Logo::Exact(user)));
}

#[test]
fn the_boot_screens_are_the_bmps_on_the_card_by_name() {
    let pic = encode(&picture());
    let card = card_with(&[
        ("System/Bootscreens/b nuit.bmp", &pic),
        ("System/Bootscreens/A aube.BMP", &pic),
        ("System/Bootscreens/notes.txt", b"x"),
        ("System/Bootscreens/._A aube.bmp", b"x"),
    ]);
    assert_eq!(bootlogo::screens(card.path()), ["A aube", "b nuit"]);
}

#[test]
fn the_players_own_boot_screens_sit_outside_system_and_win() {
    let mine = encode(&picture());
    let shipped = screen(240, 160, 3);
    let card = card_with(&[
        (CARD_LOGO, &encode(&mark())),
        ("Bootscreens/Nuit.bmp", &mine),
        ("Bootscreens/Chat.bmp", &mine),
        ("System/Bootscreens/Nuit.bmp", &shipped),
        ("System/Bootscreens/Aube.bmp", &shipped),
    ]);
    assert_eq!(bootlogo::screens(card.path()), ["Aube", "Chat", "Nuit"]);
    pick(card.path(), "Nuit");
    assert_eq!(chosen(card.path()), Some(Logo::Picture(mine)));
    pick(card.path(), "Aube");
    assert_eq!(chosen(card.path()), Some(Logo::Picture(shipped)));
}

#[test]
fn the_shipped_boot_screens_cover_every_panel_baseos_supports() {
    let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/../..");
    let names = bootlogo::screens(std::path::Path::new(dir).join("card").as_path());
    assert!(!names.is_empty());
    for name in names {
        let path = format!("{dir}/card/{}/{name}.bmp", bootlogo::SCREENS);
        let pic = decode(&std::fs::read(&path).unwrap()).unwrap_or_else(|| panic!("{path}"));
        for panel in [(720, 480), (640, 480), (720, 720), (480, 640)] {
            assert!(bootlogo::cover(&pic, panel).is_some(), "{name} {panel:?}");
        }
    }
}
