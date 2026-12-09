use std::path::Path;

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug, Default)]
pub enum Platform {
    #[default]
    Gba,
    Gb,
    Gbc,
    Gbav,
    Ps1,
    Snes,
    Nes,
    Psp,
    #[cfg(feature = "nds")]
    Nds,
}

impl Platform {
    #[cfg(not(feature = "nds"))]
    pub const ALL: [Platform; 8] = [
        Platform::Gba,
        Platform::Gbav,
        Platform::Gbc,
        Platform::Gb,
        Platform::Nes,
        Platform::Snes,
        Platform::Ps1,
        Platform::Psp,
    ];
    #[cfg(feature = "nds")]
    pub const ALL: [Platform; 9] = [
        Platform::Nds,
        Platform::Gba,
        Platform::Gbav,
        Platform::Gbc,
        Platform::Gb,
        Platform::Nes,
        Platform::Snes,
        Platform::Ps1,
        Platform::Psp,
    ];

    pub fn name(self) -> &'static str {
        match self {
            Platform::Gba => "Game Boy Advance",
            Platform::Gb => "Game Boy",
            Platform::Gbc => "Game Boy Color",
            Platform::Gbav => "Game Boy Advance Video",
            Platform::Ps1 => "PlayStation",
            Platform::Snes => "Super Nintendo",
            Platform::Nes => "Nintendo Entertainment System",
            Platform::Psp => "PlayStation Portable",
            #[cfg(feature = "nds")]
            Platform::Nds => "Nintendo DS",
        }
    }

    pub fn dir_name(self) -> &'static str {
        match self {
            Platform::Gba => "GBA",
            Platform::Gb => "GB",
            Platform::Gbc => "GBC",
            Platform::Gbav => "GBAV",
            Platform::Ps1 => "PS1",
            Platform::Snes => "SNES",
            Platform::Nes => "NES",
            Platform::Psp => "PSP",
            #[cfg(feature = "nds")]
            Platform::Nds => "NDS",
        }
    }

    pub fn hardware(self) -> Platform {
        match self {
            Platform::Gbav => Platform::Gba,
            p => p,
        }
    }

    pub fn extensions(self) -> &'static [&'static str] {
        match self {
            Platform::Gba | Platform::Gbav => &["gba"],
            Platform::Gb | Platform::Gbc => &["gb", "gbc"],
            Platform::Ps1 => &["cue", "chd", "m3u", "pbp", "iso"],
            Platform::Snes => &["sfc", "smc", "swc", "fig"],
            Platform::Nes => &["nes", "fds", "unf", "unif"],
            Platform::Psp => &["iso", "cso", "pbp", "chd"],
            #[cfg(feature = "nds")]
            Platform::Nds => &["nds"],
        }
    }

    pub fn picture(self) -> (u32, u32) {
        match self {
            Platform::Gba | Platform::Gbav => (240, 160),
            Platform::Gb | Platform::Gbc => (160, 144),
            // Drawn at the core's own size by the video pass; this is the fitted 240x160 copy.
            Platform::Ps1 | Platform::Snes | Platform::Nes | Platform::Psp => (240, 160),
            #[cfg(feature = "nds")]
            Platform::Nds => (256, 192),
        }
    }

    /// A console whose picture is drawn at the core's own resolution (PlayStation, Super
    /// Nintendo, NES) rather than in the 240x160 handheld buffer.
    pub fn is_console(self) -> bool {
        matches!(
            self,
            Platform::Ps1 | Platform::Snes | Platform::Nes | Platform::Psp
        )
    }

    pub fn accepts(self, path: &Path) -> bool {
        path.extension()
            .and_then(|e| e.to_str())
            .is_some_and(|ext| {
                self.extensions()
                    .iter()
                    .any(|k| ext.eq_ignore_ascii_case(k))
            })
    }
}
