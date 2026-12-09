use std::fs;

use slot::cpu_boost::CpuBoost;

fn policy(governor: &str) -> tempfile::TempDir {
    let dir = tempfile::tempdir().unwrap();
    fs::write(dir.path().join("scaling_governor"), governor).unwrap();
    fs::write(
        dir.path().join("scaling_available_governors"),
        "ondemand userspace powersave performance schedutil\n",
    )
    .unwrap();
    dir
}

fn governor(dir: &tempfile::TempDir) -> String {
    fs::read_to_string(dir.path().join("scaling_governor")).unwrap().trim().to_string()
}

#[test]
fn a_console_game_holds_performance_and_hands_the_old_governor_back() {
    let p = policy("schedutil\n");
    let run = tempfile::tempdir().unwrap();
    let keep = run.path().join("slot-cpu-governor");
    let mut boost = CpuBoost::at(p.path().to_path_buf(), Some(keep.clone()));
    boost.set(true);
    assert_eq!(governor(&p), "performance");
    assert_eq!(fs::read_to_string(&keep).unwrap(), "schedutil");
    boost.set(false);
    assert_eq!(governor(&p), "schedutil");
    assert!(!keep.exists(), "the kept governor outlived the game");
}

#[test]
fn a_slot_that_stopped_mid_game_gives_the_governor_back_on_its_next_start() {
    let p = policy("performance\n");
    let run = tempfile::tempdir().unwrap();
    let keep = run.path().join("slot-cpu-governor");
    fs::write(&keep, "ondemand").unwrap();
    let _boost = CpuBoost::at(p.path().to_path_buf(), Some(keep.clone()));
    assert_eq!(governor(&p), "ondemand");
    assert!(!keep.exists());
}

#[test]
fn no_cpufreq_is_no_trouble() {
    let mut boost = CpuBoost::at("/nonexistent/policy0".into(), None);
    boost.set(true);
    boost.set(false);
}
