# Migration from `vault_client`

## What Changed

- PyPI distribution changed from `vault-client` to `vault-kv-client`.
- Canonical import path changed from `vault_client` to `vault_kv_client`.
- The old package name is still shipped temporarily as a compatibility layer.

## Recommended Migration

### Before

```python
from vault_client import VaultManager, VaultSettings, VaultAuth
```

### After

```python
from vault_kv_client import VaultManager, VaultSettings, VaultAuth
```

## Compatibility Window

- `vault_client` still imports successfully.
- Importing `vault_client` emits a `DeprecationWarning`.
- New code, docs, and examples should use `vault_kv_client` only.

## Public API Notes

`VaultKubernetesAuth` is now available directly from the root package:

```python
from vault_kv_client import VaultKubernetesAuth
```
