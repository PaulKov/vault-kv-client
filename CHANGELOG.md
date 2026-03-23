# Changelog

## Unreleased
- Restored backward compatibility for legacy Kubernetes auth environments that still set
  `VAULT_AUTH_METHOD=jwt` together with `VAULT_ROLE` and `VAULT_PATH`.
- Added explicit support for `VAULT_AUTH_METHOD=k8s` as the canonical ENV selector for
  Kubernetes auth, while keeping `kubernetes` as an alias.
- Added regression coverage for legacy Airflow-style Kubernetes auth and documented the
  deprecation path away from the `jwt` alias.
