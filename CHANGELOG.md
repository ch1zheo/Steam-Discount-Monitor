# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned for 3.0.0

- Full codebase refactor.
- Replace the manual Steam search HTML parser with the Steam Web API.

## [2.3.0] - 2026-12-02

### Added

- `state.json.tmp` to `.gitignore` for atomic state writes.
- Unit tests for Steam parsing, storage, arbitrage and notification building; CI now runs them.

### Changed

- Console logs translated to English for consistency.
- Notification region list now follows `config.REGIONS` instead of a hardcoded RU/UA/KZ order.
- `state.json` is written atomically via a temporary file and `os.replace`.
- State loading and helpers now tolerate corrupted or unexpected data.
- Exchange rates are not cached on an empty API response; timeouts and malformed JSON are handled.
- Price parsing supports space, comma and dot separators and ignores trailing currency punctuation.

### Fixed

- Game names are HTML-escaped, so titles containing `&`, `<` or `>` no longer break Telegram messages.
- A failed Telegram send no longer loses the notification; the game state is rolled back and retried on the next pass.
- Arbitrage detection no longer crashes on invalid USD values and ignores non-positive prices.

### Removed

- Unused `config.STATE_FILE` and `storage.get_discount`.

## [2.2.1] - 2026-11-03

### Added

- English README section with both languages available as spoilers.
- `CONTRIBUTING.md` with bug report and pull request guidelines.
- `CHANGELOG.md`, `.editorconfig`, `.gitattributes` and a GitHub Actions workflow.
- `.gitignore` protecting `.env`, `state.json` and Python artifacts.

### Changed

- `default.env.example` renamed to `.env.example`.
- README structure, `.env` setup and contributing sections cleaned up.

[Unreleased]: https://github.com/ch1zheo/Steam-Discount-Monitor/compare/v2.3.0...HEAD
[2.3.0]: https://github.com/ch1zheo/Steam-Discount-Monitor/releases/tag/v2.3.0
[2.2.1]: https://github.com/ch1zheo/Steam-Discount-Monitor/releases/tag/v2.2.1
