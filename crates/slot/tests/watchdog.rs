#![cfg(target_os = "linux")]

#[test]
fn a_loop_that_stops_passing_gets_its_threads_dumped() {
    slot::watchdog::start();
    slot::watchdog::beat(1, false);
    let busy = std::thread::Builder::new()
        .name("stuck-worker".into())
        .spawn(|| {
            let m = std::sync::Mutex::new(());
            let _held = m.lock().unwrap();
            std::thread::sleep(std::time::Duration::from_secs(7));
        })
        .unwrap();
    std::thread::sleep(std::time::Duration::from_millis(6500));
    busy.join().unwrap();
}
