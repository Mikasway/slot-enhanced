//! Finds out where slot is stuck when it stops moving.
//!
//! The device loop calls `beat` every pass. A thread of its own watches those beats: when the
//! loop has not passed for `STALL`, it writes every thread's name, kernel state and call stack to stderr (the card's
//! Logs/slot.log), then syncs the card so the trace survives the power button.
//!
//! The stacks are module+offset addresses, read by walking frame pointers with
//! `process_vm_readv`, so a bad pointer is refused instead of faulting.

use std::ffi::c_void;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::time::{Duration, Instant};

const STALL: Duration = Duration::from_secs(4);
const FRAMES: usize = 28;

static LOOP_BEATS: AtomicU64 = AtomicU64::new(0);
static PUBLISHED: AtomicU64 = AtomicU64::new(0);
static PLAYING: AtomicBool = AtomicBool::new(false);
static STARTED: AtomicBool = AtomicBool::new(false);

/// Called by the device loop each pass with the emulator's published frame count.
pub fn beat(published: u64, playing: bool) {
    LOOP_BEATS.fetch_add(1, Ordering::Relaxed);
    PUBLISHED.store(published, Ordering::Relaxed);
    PLAYING.store(playing, Ordering::Relaxed);
}

pub fn start() {
    if STARTED.swap(true, Ordering::SeqCst) {
        return;
    }
    unsafe {
        let mut action: libc::sigaction = std::mem::zeroed();
        action.sa_sigaction = on_dump as *const () as usize;
        action.sa_flags = libc::SA_SIGINFO | libc::SA_RESTART;
        libc::sigemptyset(&mut action.sa_mask);
        libc::sigaction(libc::SIGUSR2, &action, std::ptr::null_mut());
    }
    let _ = std::thread::Builder::new()
        .name("slot-watchdog".into())
        .spawn(watch);
}

fn watch() {
    let (mut beats, mut published) = (0u64, 0u64);
    let (mut loop_at, mut emu_at) = (Instant::now(), Instant::now());
    let mut dumped = (false, false);
    loop {
        std::thread::sleep(Duration::from_millis(500));
        let now = Instant::now();
        let b = LOOP_BEATS.load(Ordering::Relaxed);
        if b != beats {
            beats = b;
            loop_at = now;
            dumped.0 = false;
        }
        let p = PUBLISHED.load(Ordering::Relaxed);
        if p != published || !PLAYING.load(Ordering::Relaxed) {
            published = p;
            emu_at = now;
            dumped.1 = false;
        }
        if !dumped.0 && now - loop_at >= STALL {
            dumped.0 = true;
            dump("the device loop has not passed");
        }
        // The emulator legitimately stops while the in-game menu or a pause holds it: only
        // note it, once, without signalling every thread.
        if !dumped.1 && now - emu_at >= STALL * 4 && now - loop_at < STALL {
            dumped.1 = true;
            eprintln!("slot: watchdog: a game is playing but no frame for 16s (paused?)");
        }
    }
}

fn dump(why: &str) {
    eprintln!("slot: watchdog: {why} for {}s, dumping threads", STALL.as_secs());
    let me = unsafe { libc::syscall(libc::SYS_gettid) } as i32;
    let pid = std::process::id() as i32;
    let Ok(tasks) = std::fs::read_dir("/proc/self/task") else {
        return;
    };
    for task in tasks.flatten() {
        let Some(tid) = task.file_name().to_str().and_then(|t| t.parse::<i32>().ok()) else {
            continue;
        };
        let read = |f: &str| {
            std::fs::read_to_string(task.path().join(f))
                .unwrap_or_default()
                .trim()
                .to_string()
        };
        let stat = read("stat");
        let state = stat
            .rsplit_once(')')
            .and_then(|(_, rest)| rest.split_whitespace().next().map(str::to_string))
            .unwrap_or_default();
        eprintln!(
            "slot: watchdog: thread {tid} {:?} state {state} wchan {:?}",
            read("comm"),
            read("wchan")
        );
        if tid == me {
            continue;
        }
        unsafe {
            libc::syscall(libc::SYS_tgkill, pid, tid, libc::SIGUSR2);
        }
        std::thread::sleep(Duration::from_millis(150));
    }
    eprintln!("slot: watchdog: dump done");
    unsafe { libc::sync() };
}

struct Line {
    buf: [u8; 2048],
    len: usize,
}

impl std::fmt::Write for Line {
    fn write_str(&mut self, s: &str) -> std::fmt::Result {
        let n = s.len().min(self.buf.len() - self.len);
        self.buf[self.len..self.len + n].copy_from_slice(&s.as_bytes()[..n]);
        self.len += n;
        Ok(())
    }
}

fn read_word(addr: usize) -> Option<usize> {
    if addr == 0 || !addr.is_multiple_of(8) {
        return None;
    }
    let mut out = 0usize;
    let local = libc::iovec {
        iov_base: &mut out as *mut usize as *mut c_void,
        iov_len: 8,
    };
    let remote = libc::iovec {
        iov_base: addr as *mut c_void,
        iov_len: 8,
    };
    let n = unsafe { libc::process_vm_readv(libc::getpid(), &local, 1, &remote, 1, 0) };
    (n == 8).then_some(out)
}

fn locate(line: &mut Line, addr: usize) {
    use std::fmt::Write;
    let mut info: libc::Dl_info = unsafe { std::mem::zeroed() };
    if addr == 0 || unsafe { libc::dladdr(addr as *const c_void, &mut info) } == 0 {
        let _ = write!(line, " {addr:#x}");
        return;
    }
    let file = if info.dli_fname.is_null() {
        "?".to_string()
    } else {
        let full = unsafe { std::ffi::CStr::from_ptr(info.dli_fname) }.to_string_lossy();
        full.rsplit('/').next().unwrap_or("?").to_string()
    };
    let _ = write!(
        line,
        " {file}+{:#x}",
        addr.wrapping_sub(info.dli_fbase as usize)
    );
}

extern "C" fn on_dump(_sig: i32, _info: *mut libc::siginfo_t, ctx: *mut c_void) {
    use std::fmt::Write;
    let mut line = Line {
        buf: [0; 2048],
        len: 0,
    };
    let tid = unsafe { libc::syscall(libc::SYS_gettid) };
    let _ = write!(line, "slot: watchdog: stack {tid}:");
    let (pc, lr, mut fp) = unsafe { registers(ctx) };
    locate(&mut line, pc);
    if lr != 0 {
        locate(&mut line, lr);
    }
    for _ in 0..FRAMES {
        let (Some(next), Some(ret)) = (read_word(fp), read_word(fp.wrapping_add(8))) else {
            break;
        };
        if ret == 0 {
            break;
        }
        locate(&mut line, ret);
        if next <= fp {
            break;
        }
        fp = next;
    }
    let _ = writeln!(line);
    unsafe {
        libc::write(2, line.buf.as_ptr() as *const c_void, line.len);
    }
}

#[cfg(all(target_os = "linux", target_arch = "aarch64"))]
unsafe fn registers(ctx: *mut c_void) -> (usize, usize, usize) {
    let mc = &(*(ctx as *mut libc::ucontext_t)).uc_mcontext;
    (mc.pc as usize, mc.regs[30] as usize, mc.regs[29] as usize)
}

#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
unsafe fn registers(ctx: *mut c_void) -> (usize, usize, usize) {
    let mc = &(*(ctx as *mut libc::ucontext_t)).uc_mcontext;
    (
        mc.gregs[libc::REG_RIP as usize] as usize,
        0,
        mc.gregs[libc::REG_RBP as usize] as usize,
    )
}

#[cfg(not(target_os = "linux"))]
unsafe fn registers(_ctx: *mut c_void) -> (usize, usize, usize) {
    (0, 0, 0)
}
