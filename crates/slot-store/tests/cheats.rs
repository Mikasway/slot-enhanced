use slot_store::{
    cheat_path, enabled_codes, find_cheats, format_cheats, parse_cheats, read_cheats,
    write_cheats, Cheat, Platform,
};

const RETROARCH: &str = "cheats = 3 \n\ncheat0_desc = \"Infinite Energy\"\ncheat0_code = \"FA0-999-4C1\"\ncheat0_enable = false \n\ncheat1_desc = \"Max \\\"Power\\\"\"\ncheat1_code = \"09C-56B-E6E+09C-74A-E6E\"\ncheat1_enable = true\n\ncheat2_desc = \"Nothing\"\ncheat2_code = \"\"\n";

#[test]
fn a_retroarch_file_reads_with_its_cheats_on_and_off() {
    let cheats = parse_cheats(RETROARCH);
    assert_eq!(
        cheats,
        vec![
            Cheat {
                desc: "Infinite Energy".into(),
                code: "FA0-999-4C1".into(),
                enabled: false
            },
            Cheat {
                desc: "Max \"Power\"".into(),
                code: "09C-56B-E6E+09C-74A-E6E".into(),
                enabled: true
            },
        ]
    );
    assert_eq!(enabled_codes(&cheats), vec!["09C-56B-E6E+09C-74A-E6E"]);
}

#[test]
fn what_is_written_reads_back_the_same() {
    let cheats = parse_cheats(RETROARCH);
    assert_eq!(parse_cheats(&format_cheats(&cheats)), cheats);
}

#[test]
fn a_cheat_without_a_name_is_numbered() {
    let cheats = parse_cheats("cheat4_code = \"7E0DBE09\"\n");
    assert_eq!(cheats[0].desc, "Cheat 5");
}

#[test]
fn the_file_is_found_whatever_its_case_and_saved_in_place() {
    let d = tempfile::tempdir().unwrap();
    assert!(find_cheats(d.path(), Platform::Snes, "ActRaiser").is_none());
    let path = cheat_path(d.path(), Platform::Snes, "actraiser");
    write_cheats(&path, &parse_cheats(RETROARCH)).unwrap();
    let found = find_cheats(d.path(), Platform::Snes, "ActRaiser").unwrap();
    assert_eq!(read_cheats(&found).unwrap().len(), 2);
}
