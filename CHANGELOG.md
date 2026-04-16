# Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-04-16

### Added

- First public open-source release under the canonical distribution name
  `vault-kv-client`.
- New canonical Python import path: `vault_kv_client`.
- GitHub-ready project metadata, documentation structure, community health files,
  MkDocs configuration, and release automation.
- Root exports for `VaultKubernetesAuth` and broader package typing support.
- Additional tests covering canonical imports, compatibility imports, KV behavior,
  cache invalidation, and package smoke scenarios.

### Changed

- Kept the historical `vault_client` package name as a compatibility shim with
  a `DeprecationWarning`.
- Reframed README and docs for public PyPI installation and GitHub-first workflows.
- Tightened type checking and packaging metadata for public distribution.

### Legacy Behavior

- Legacy Kubernetes env compatibility remains supported, including the deprecated
  `VAULT_AUTH_METHOD=jwt` plus `VAULT_ROLE` bridge for older deployments.
