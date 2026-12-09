//! The CPU held at its top speed while a home console game plays.
//!
//! The kernel's governor lowers the clock when the load looks light, and a SNES or PlayStation
//! frame that starts on a lowered clock misses its 16.7 ms: the picture stutters and the sound
//! starves. While such a game plays slot asks for the `performance` governor, and puts the one
//! it found back when the game ends. The one it found is kept in the run directory too, so a
//! slot that stopped mid-game hands it back on its next start.

use std::fs;
use std::path::{Path, PathBuf};

const PERFORMANCE: &str = "performance";

pub struct CpuBoost {
    policy: PathBuf,
    keep: Option<PathBuf>,
    saved: Option<String>,
    on: bool,
}

impl CpuBoost {
    pub fn new() -> CpuBoost {
        let policy = std::env::var_os("SLOT_CPUFREQ")
            .map(PathBuf::from)
            .unwrap_or_else(|| PathBuf::from("/sys/devices/system/cpu/cpufreq/policy0"));
        let keep = std::env::var_os("SLOT_RUN").map(|r| Path::new(&r).join("slot-cpu-governor"));
        CpuBoost::at(policy, keep)
    }

    pub fn at(policy: PathBuf, keep: Option<PathBuf>) -> CpuBoost {
        let boost = CpuBoost {
            policy,
            keep,
            saved: None,
            on: false,
        };
        // A slot that stopped while boosted left the governor at performance: give back the one
        // it had found.
        if let Some(left) = boost.keep.as_ref().and_then(|k| fs::read_to_string(k).ok()) {
            boost.write(left.trim());
            boost.forget();
        }
        boost
    }

    pub fn is_on(&self) -> bool {
        self.on
    }

    pub fn set(&mut self, on: bool) {
        if on == self.on {
            return;
        }
        self.on = on;
        if on {
            let Some(now) = self.read("scaling_governor") else {
                return;
            };
            let offered = self.read("scaling_available_governors").unwrap_or_default();
            if now == PERFORMANCE || !offered.split_whitespace().any(|g| g == PERFORMANCE) {
                return;
            }
            if self.write(PERFORMANCE) {
                eprintln!("slot: cpu: {now} -> {PERFORMANCE} while the game plays");
                if let Some(k) = &self.keep {
                    let _ = fs::write(k, &now);
                }
                self.saved = Some(now);
            }
        } else if let Some(was) = self.saved.take() {
            if self.write(&was) {
                eprintln!("slot: cpu: back to {was}");
            }
            self.forget();
        }
    }

    fn read(&self, name: &str) -> Option<String> {
        fs::read_to_string(self.policy.join(name))
            .ok()
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty())
    }

    fn write(&self, governor: &str) -> bool {
        fs::write(self.policy.join("scaling_governor"), governor).is_ok()
    }

    fn forget(&self) {
        if let Some(k) = &self.keep {
            let _ = fs::remove_file(k);
        }
    }
}

impl Default for CpuBoost {
    fn default() -> CpuBoost {
        CpuBoost::new()
    }
}

impl Drop for CpuBoost {
    fn drop(&mut self) {
        self.set(false);
    }
}
