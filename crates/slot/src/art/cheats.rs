//! Cheats for the games on the card, from libretro's database on GitHub (the `.cht` files
//! RetroArch uses). A game gets its file once, in `Cheats/<SYS>/`, and keeps it: what the
//! player turns on is saved in it, and a file put there by hand is never replaced.
//!
//! libretro keeps one file per kind of cheat device for many games ("(Game Genie)",
//! "(Action Replay)"...): every file of the matched game is taken, into one list.

use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime};

use slot_store::{best_match, Cart, Cheat, Platform};

use super::covers::encode;
use crate::update::UpdateFail;

const DB_API: &str = "https://api.github.com/repos/libretro/libretro-database/git/trees/";
const DB_RAW: &str = "https://raw.githubusercontent.com/libretro/libretro-database/master/cht/";
const CACHE: &str = "Cache/cheats";
const LIST_FRESH: Duration = Duration::from_secs(30 * 24 * 3600);

/// The devices libretro names its files after: the same game under each is one game.
const DEVICES: [&str; 13] = [
    "action replay",
    "pro action replay",
    "code breaker",
    "codebreaker",
    "game genie",
    "gameshark",
    "game shark",
    "game buster",
    "xploder",
    "goldfinger",
    "gold finger",
    "cheats",
    "raw",
];

pub type Fetch<'a> = &'a dyn Fn(&str) -> Result<Vec<u8>, UpdateFail>;

/// The console's folder in libretro's database.
pub fn system(platform: Platform) -> Option<&'static str> {
    match platform {
        Platform::Gb => Some("Nintendo - Game Boy"),
        Platform::Gbc => Some("Nintendo - Game Boy Color"),
        Platform::Gba | Platform::Gbav => Some("Nintendo - Game Boy Advance"),
        Platform::Snes => Some("Nintendo - Super Nintendo Entertainment System"),
        Platform::Nes => Some("Nintendo - Nintendo Entertainment System"),
        Platform::Ps1 => Some("Sony - PlayStation"),
        Platform::Md => Some("Sega - Mega Drive - Genesis"),
        Platform::Sms => Some("Sega - Master System - Mark III"),
        Platform::Gg => Some("Sega - Game Gear"),
        // PPSSPP plays the PSP's games outside slot, with cheats of its own.
        _ => None,
    }
}

/// `name` without the cheat devices it is filed under.
pub fn game_of(name: &str) -> String {
    let mut s = name.trim().to_string();
    loop {
        let Some(open) = s.rfind(" (").filter(|_| s.ends_with(')')) else {
            return s;
        };
        let tag = s[open + 2..s.len() - 1].to_lowercase();
        if !DEVICES.contains(&tag.as_str()) {
            return s;
        }
        s.truncate(open);
    }
}

fn list_path(root: &Path, platform: Platform) -> PathBuf {
    root.join(CACHE).join(format!("{}.txt", platform.dir_name()))
}

fn cached_list(root: &Path, platform: Platform) -> Option<Vec<String>> {
    let path = list_path(root, platform);
    let age = std::fs::metadata(&path)
        .and_then(|m| m.modified())
        .ok()
        .and_then(|t| SystemTime::now().duration_since(t).ok())?;
    if age > LIST_FRESH {
        return None;
    }
    let names: Vec<String> = std::fs::read_to_string(path)
        .ok()?
        .lines()
        .map(str::to_string)
        .collect();
    (!names.is_empty()).then_some(names)
}

fn tree(fetch: Fetch, sha: &str) -> Result<serde_json::Value, UpdateFail> {
    serde_json::from_slice(&fetch(&format!("{DB_API}{sha}"))?).map_err(|_| UpdateFail::Bad)
}

fn entry_sha(tree: &serde_json::Value, path: &str) -> Option<String> {
    tree["tree"]
        .as_array()?
        .iter()
        .find(|e| e["path"].as_str() == Some(path))?["sha"]
        .as_str()
        .map(str::to_string)
}

/// The cheat file names (without .cht) in a GitHub tree listing.
pub fn parse_tree(tree: &serde_json::Value) -> Vec<String> {
    let mut names: Vec<String> = tree["tree"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|e| e["path"].as_str()?.strip_suffix(".cht"))
        .map(str::to_string)
        .collect();
    names.sort();
    names.dedup();
    names
}

/// The database's folders, found once a run: the `cht` folder's tree.
pub struct Folders(Option<serde_json::Value>);

impl Folders {
    pub fn new() -> Self {
        Folders(None)
    }

    fn get(&mut self, fetch: Fetch) -> Result<&serde_json::Value, UpdateFail> {
        if self.0.is_none() {
            let root = tree(fetch, "master")?;
            let cht = entry_sha(&root, "cht").ok_or(UpdateFail::Bad)?;
            self.0 = Some(tree(fetch, &cht)?);
        }
        Ok(self.0.as_ref().expect("just set"))
    }
}

impl Default for Folders {
    fn default() -> Self {
        Self::new()
    }
}

/// The names of the console's cheat files, from the card when fresh, else from GitHub.
pub fn names(
    root: &Path,
    platform: Platform,
    folders: &mut Folders,
    fetch: Fetch,
) -> Result<Vec<String>, UpdateFail> {
    if let Some(names) = cached_list(root, platform) {
        return Ok(names);
    }
    let sys = system(platform).ok_or(UpdateFail::Bad)?;
    let sha = entry_sha(folders.get(fetch)?, sys).ok_or(UpdateFail::Bad)?;
    let names = parse_tree(&tree(fetch, &sha)?);
    if names.is_empty() {
        return Err(UpdateFail::Bad);
    }
    let path = list_path(root, platform);
    if let Some(dir) = path.parent() {
        let _ = std::fs::create_dir_all(dir);
    }
    let _ = super::make::write_replacing(&path, names.join("\n").as_bytes());
    Ok(names)
}

/// The files of the game `stem` matches: its best match and the same game under every other
/// device.
pub fn files_for<'a>(stem: &str, names: &'a [String]) -> Vec<&'a str> {
    let by_game: Vec<String> = names.iter().map(|n| game_of(n)).collect();
    let Some(best) = best_match(stem, &by_game) else {
        return Vec::new();
    };
    names
        .iter()
        .zip(&by_game)
        .filter(|(_, g)| g.as_str() == best)
        .map(|(n, _)| n.as_str())
        .collect()
}

/// The cheats of one game, all its files in one list, each code once. None when libretro
/// has none for it.
pub fn cheats_for(
    cart: &Cart,
    names: &[String],
    fetch: Fetch,
) -> Result<Option<Vec<Cheat>>, UpdateFail> {
    let Some(sys) = system(cart.platform) else {
        return Ok(None);
    };
    let mut all: Vec<Cheat> = Vec::new();
    for name in files_for(&cart.stem, names) {
        let url = format!("{DB_RAW}{}/{}.cht", encode(sys), encode(name));
        let body = match fetch(&url) {
            Ok(body) => body,
            Err(UpdateFail::Download) => continue,
            Err(e) => return Err(e),
        };
        for mut cheat in slot_store::parse_cheats(&String::from_utf8_lossy(&body)) {
            cheat.enabled = false;
            if !all.iter().any(|c| c.code == cheat.code) {
                all.push(cheat);
            }
        }
    }
    Ok((!all.is_empty()).then_some(all))
}

/// The games on the card that have no cheats yet and that libretro may have some for.
pub fn missing(root: &Path) -> Vec<Cart> {
    slot_store::scan(root)
        .unwrap_or_default()
        .into_iter()
        .filter(|c| system(c.platform).is_some())
        .filter(|c| slot_store::find_cheats(root, c.platform, &c.stem).is_none())
        .collect()
}

/// Fetches the cheats of every game on the card without any. How many games got theirs.
pub fn fetch_missing(
    root: &Path,
    fetch: Fetch,
    cancelled: &dyn Fn() -> bool,
) -> Result<usize, UpdateFail> {
    let mut folders = Folders::new();
    let mut lists: Vec<(Platform, Option<Vec<String>>)> = Vec::new();
    let mut landed = 0;
    for cart in missing(root) {
        if cancelled() {
            break;
        }
        if !lists.iter().any(|(p, _)| *p == cart.platform) {
            let names = names(root, cart.platform, &mut folders, fetch).ok();
            lists.push((cart.platform, names));
        }
        let Some(names) = lists
            .iter()
            .find(|(p, _)| *p == cart.platform)
            .and_then(|(_, n)| n.as_deref())
        else {
            continue;
        };
        let Some(cheats) = cheats_for(&cart, names, fetch)? else {
            continue;
        };
        let path = slot_store::cheat_path(root, cart.platform, &cart.stem);
        if slot_store::write_cheats(&path, &cheats).is_err() {
            return Err(UpdateFail::Space);
        }
        landed += 1;
    }
    Ok(landed)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_device_tag_is_not_part_of_the_game() {
        assert_eq!(
            game_of("Metroid Fusion (World) (Code Breaker)"),
            "Metroid Fusion (World)"
        );
        assert_eq!(
            game_of("Legend of Zelda, The (USA) (Rev 1)"),
            "Legend of Zelda, The (USA) (Rev 1)"
        );
    }

    #[test]
    fn every_device_file_of_the_game_is_taken() {
        let names: Vec<String> = [
            "Legend of Zelda, The - Link's Awakening (USA, Europe)",
            "Legend of Zelda, The - Link's Awakening (USA, Europe) (Game Genie)",
            "Legend of Zelda, The - Link's Awakening (USA, Europe) (GameShark)",
            "Legend of Zelda, The - Link's Awakening (USA, Europe) (Rev 1)",
            "Tetris (World)",
        ]
        .map(String::from)
        .to_vec();
        let got = files_for(
            "Legend of Zelda, The - Link's Awakening (USA, Europe)",
            &names,
        );
        assert_eq!(got, &names[..3]);
        assert_eq!(files_for("Tetris (World) (Rev 1)", &names), ["Tetris (World)"]);
    }

    #[test]
    fn the_files_of_a_game_become_one_list_each_code_once() {
        let cart = Cart {
            platform: Platform::Gb,
            stem: "Tetris (World)".into(),
            rom: PathBuf::new(),
            label: None,
            title: String::new(),
            code: String::new(),
            shell: None,
            tags: Vec::new(),
        };
        let names = vec!["Tetris (World)".to_string(), "Tetris (World) (Game Genie)".into()];
        let fetch = |url: &str| -> Result<Vec<u8>, UpdateFail> {
            assert!(url.starts_with(DB_RAW), "{url}");
            Ok(match url.contains("Genie") {
                true => b"cheat0_desc = \"Blocks\"\ncheat0_code = \"AAA-BBB\"\ncheat0_enable = true\ncheat1_desc = \"Same\"\ncheat1_code = \"010203\"\n".to_vec(),
                false => b"cheat0_desc = \"Score\"\ncheat0_code = \"010203\"\n".to_vec(),
            })
        };
        let got = cheats_for(&cart, &names, &fetch).unwrap().unwrap();
        assert_eq!(
            got.iter().map(|c| c.desc.as_str()).collect::<Vec<_>>(),
            ["Score", "Blocks"]
        );
        assert!(got.iter().all(|c| !c.enabled), "a new cheat starts off");
    }
}
