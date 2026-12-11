use slot_store::{read_slot_state, write_slot_state, Platform, SlotState};

#[test]
fn a_game_marked_finished_stays_marked_after_a_restart() {
    let d = tempfile::tempdir().unwrap();
    std::fs::create_dir_all(d.path().join("Config")).unwrap();
    let mut s = SlotState::default();
    assert!(s.toggle_finished(Platform::Snes, "Chrono Trigger"));
    assert!(s.toggle_finished(Platform::Gba, "Chrono Trigger"));
    write_slot_state(d.path(), &s).unwrap();
    let text = std::fs::read_to_string(d.path().join("Config/finished.txt")).unwrap();
    assert_eq!(text, "snes/Chrono Trigger\ngba/Chrono Trigger\n");
    let back = read_slot_state(d.path());
    assert!(back.is_finished(Platform::Snes, "Chrono Trigger"));
    assert!(back.is_finished(Platform::Gba, "Chrono Trigger"));
    assert!(!back.is_finished(Platform::Nes, "Chrono Trigger"));
}

#[test]
fn marking_a_finished_game_again_takes_the_mark_off() {
    let mut s = SlotState::default();
    assert!(s.toggle_finished(Platform::Md, "Sonic"));
    assert!(!s.toggle_finished(Platform::Md, "Sonic"));
    assert!(!s.is_finished(Platform::Md, "Sonic"));
}

#[test]
fn no_game_finished_writes_no_file() {
    let d = tempfile::tempdir().unwrap();
    std::fs::create_dir_all(d.path().join("Config")).unwrap();
    write_slot_state(d.path(), &SlotState::default()).unwrap();
    assert!(!d.path().join("Config/finished.txt").exists());
}
