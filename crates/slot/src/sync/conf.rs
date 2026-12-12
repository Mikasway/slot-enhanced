//! Config/sync.conf: who this console is, the group it belongs to, the consoles it met.
//!
//! ```text
//! id=3fa2c19b7d0e4a61
//! group=<64 hex: the secret every linked console holds>
//! peer=<id>|<last sync, unix seconds>|<name>
//! ```

use super::proto::{self, Key};
use std::path::{Path, PathBuf};

pub const CONF: &str = "Config/sync.conf";
/// What each console looked like at the last sync with a peer, one folder per peer.
pub const BASES: &str = "Config/sync";

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Peer {
    pub id: String,
    pub name: String,
    /// Unix seconds of the last sync that went through; 0 for never.
    pub last_sync: u64,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct SyncConf {
    pub id: String,
    pub group: Option<Key>,
    pub peers: Vec<Peer>,
}

pub fn path(root: &Path) -> PathBuf {
    root.join(CONF)
}

impl SyncConf {
    /// The card's conf; a console without one gets an id of its own (saved with the first link).
    pub fn load(root: &Path) -> SyncConf {
        let text = std::fs::read_to_string(path(root)).unwrap_or_default();
        let mut conf = SyncConf::default();
        for line in text.lines() {
            let Some((key, value)) = line.split_once('=') else {
                continue;
            };
            match key.trim() {
                "id" if value.len() >= 8 && value.bytes().all(|b| b.is_ascii_hexdigit()) => {
                    conf.id = value.to_string()
                }
                "group" => conf.group = proto::unhex(value.trim()).and_then(|b| b.try_into().ok()),
                "peer" => {
                    let mut parts = value.splitn(3, '|');
                    let (Some(id), Some(at), Some(name)) =
                        (parts.next(), parts.next(), parts.next())
                    else {
                        continue;
                    };
                    if !id.is_empty() && !conf.peers.iter().any(|p| p.id == id) {
                        conf.peers.push(Peer {
                            id: id.to_string(),
                            name: proto::clean_name(name),
                            last_sync: at.parse().unwrap_or(0),
                        });
                    }
                }
                _ => {}
            }
        }
        if conf.id.is_empty() {
            conf.id = proto::hex(&proto::random::<8>());
        }
        conf
    }

    pub fn save(&self, root: &Path) -> std::io::Result<()> {
        let mut text = format!("id={}\n", self.id);
        if let Some(group) = &self.group {
            text.push_str(&format!("group={}\n", proto::hex(group)));
        }
        for p in &self.peers {
            text.push_str(&format!(
                "peer={}|{}|{}\n",
                p.id,
                p.last_sync,
                proto::clean_name(&p.name)
            ));
        }
        let file = path(root);
        if let Some(dir) = file.parent() {
            std::fs::create_dir_all(dir)?;
        }
        slot_store::atomic_write(&file, text.as_bytes())
    }

    pub fn linked(&self) -> bool {
        self.group.is_some()
    }

    /// Notes a console of the group; its name is refreshed when it says a new one.
    pub fn meet(&mut self, id: &str, name: &str) -> &mut Peer {
        let at = match self.peers.iter().position(|p| p.id == id) {
            Some(at) => at,
            None => {
                self.peers.push(Peer {
                    id: id.to_string(),
                    ..Peer::default()
                });
                self.peers.len() - 1
            }
        };
        let peer = &mut self.peers[at];
        let name = proto::clean_name(name);
        if !name.is_empty() {
            peer.name = name;
        }
        peer
    }

    /// Leaves the group: the secret, the consoles met and what was synced with them go.
    pub fn leave(&mut self, root: &Path) {
        self.group = None;
        self.peers.clear();
        let _ = std::fs::remove_dir_all(root.join(BASES));
    }
}
