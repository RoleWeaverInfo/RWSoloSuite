# Role Weaver Module Studio 1.3.1

Companion conversation fixes, more characterful response defaults, and more reliable Windows conversions. Application packages include Python, the NWScript compiler and **The Emberseal of Briarwatch as the only bundled example**.

## Changes

- **Companion conversations:** hearing ordinary speech through a module's custom listening scripts no longer discards a companion's pending AI reply. Real orders, ownership and preference changes still invalidate stale replies. The shared handler applies to newly created and converted adventures.
- **AI response defaults:** Normal length, Characterful speech, Occasional action descriptions and Conversational follow-up questions. Use `!aisettings` to change them during play. Explicit choices remain saved; companions can inherit the shared settings or use their own length preference.
- **Windows imports:** status and project saves tolerate brief Windows sharing locks, with separate temporary files for concurrent writes. This addresses transient `WinError 5` failures without hiding persistent permission errors.
- **Large module builds:** NWScript compilation uses bounded batches instead of one oversized command, addressing `WinError 206` even when the output module name is short. Conversion progress reports the current compiler batch. Saved AI profiles can be reused.
- **Refreshed Emberseal and guides:** the example includes the updated companion handler and defaults. Its story and reviewed layouts are retained.

The `!npcs` selector, visual mission editor, general mission importer, profile-generation progress and pause/resume features from 1.3.0 remain included. Mission takeover is experimental and needs review and playtesting.

## Downloads

| Platform | Download |
| --- | --- |
| Windows 10/11 x64 | [Installer](https://github.com/RoleWeaverInfo/RWSoloSuite/releases/download/v1.3.1/Role-Weaver-Module-Studio-1.3.1-Setup-x64.exe) |
| Linux x64, Ubuntu 24.04 baseline | [Archive](https://github.com/RoleWeaverInfo/RWSoloSuite/releases/download/v1.3.1/Role-Weaver-Module-Studio-1.3.1-Linux-x64.tar.gz) |
| Linux ARM64, Ubuntu 24.04 baseline | [Archive](https://github.com/RoleWeaverInfo/RWSoloSuite/releases/download/v1.3.1/Role-Weaver-Module-Studio-1.3.1-Linux-arm64.tar.gz) |
| macOS 15+, Intel | [Application](https://github.com/RoleWeaverInfo/RWSoloSuite/releases/download/v1.3.1/Role-Weaver-Module-Studio-1.3.1-macOS-x64.zip) |
| macOS 15+, Apple Silicon | [Application](https://github.com/RoleWeaverInfo/RWSoloSuite/releases/download/v1.3.1/Role-Weaver-Module-Studio-1.3.1-macOS-arm64.zip) |
| Emberseal adventure separately | [Adventure ZIP](https://github.com/RoleWeaverInfo/RWSoloSuite/releases/download/v1.3.1/The-Emberseal-of-Briarwatch-1.3.1.zip) |
| Developer source | [Source ZIP](https://github.com/RoleWeaverInfo/RWSoloSuite/releases/download/v1.3.1/Role-Weaver-Module-Studio-1.3.1-source.zip) |

SHA-256 sidecars accompany the downloads. Windows Setup is unsigned; the Mac application is ad-hoc signed, not notarized. Linux ARM64 Studio support does not imply native ARM64 NWN support. Aurora requires Windows.

## Play and upgrade

Install Studio on the player's computer, configure your own OpenAI or Gemini API key, register the adventure's matching AI profile, and **keep Studio running alongside desktop NWN:EE**. No NWNX or persistent-world server is needed. Type commands in Talk with dialogue closed and the game unpaused: `!npcs` selects nearby NPCs in converted modules, `!companions` opens companion controls, and `!aisettings` adjusts replies.

Update the service and rebuild older adventures to include the companion script fix and new defaults. Reuse saved profiles; they do not need AI regeneration. Install the matching module/profile and start a **new game**, since saves retain older scripts. Existing players with the settings panel can select the four new defaults manually. Use **Load Emberseal example** to load the refreshed bundle; a previous draft is backed up.

A separate [community test pack on Neverwinter Vault](https://neverwintervault.org/sites/all/modules/pubdlcnt/pubdlcnt.php?fid=295846) offers AI-enabled copies of Swordflight Chapter One, Honor Among Thieves, The Cave of Songs, Against the Giants (G1): Steading of the Hill Giant Chief, and Pool of Radiance. These are playtest downloads, not bundled Studio examples. Install their matching profiles and required content and keep Studio running. Original adventure credits and requirements remain with their authors; see the [Vault project page](https://neverwintervault.org/project/nwnee/other/tool/role-weaver-module-studio).

[Installation](https://github.com/RoleWeaverInfo/RWSoloSuite/blob/v1.3.1/docs/INSTALLATION.md) · [Conversion guide](https://github.com/RoleWeaverInfo/RWSoloSuite/blob/v1.3.1/docs/CONVERT-A-MODULE.md) · [NPCs and companions](https://github.com/RoleWeaverInfo/RWSoloSuite/blob/v1.3.1/docs/PLAYER-GUIDE.md)
