# vault-client — HashiCorp Vault helper library (KV v1/v2)

`vault-client` — небольшой и практичный пакет для работы с HashiCorp Vault на базе `hvac`.

- PyPI package name: **vault-client**
- Import name: **vault_client**
- Layout: **src/** (код в `src/vault_client/`)

---

## Возможности

- KV engine **v1/v2** (автодетект по mount point и кэширование результата)
- Аутентификация:
  - `token`
  - `AppRole` (role_id + secret_id)
  - `Kubernetes` auth
  - `Vault JWT/OIDC` auth backend (например, GitLab ID token -> Vault token)
- `namespace` (Vault Enterprise)
- Высокоуровневые операции:
  - `get_secret`
  - `upsert_secret`
  - `list_secrets`, `list_all_secrets`
  - `copy_secret`
- Опциональный LRU-кэш чтения секретов + `clear_cache()`

---

## Установка

### Из GitLab Package Registry

GitLab PyPI endpoints:
- install (simple): `https://<gitlab_host>/api/v4/projects/<project_id>/packages/pypi/simple`
- publish: `https://<gitlab_host>/api/v4/projects/<project_id>/packages/pypi`

#### pip

**В CI (Job Token):**
```bash
pip install   --index-url "https://gitlab-ci-token:${CI_JOB_TOKEN}@${CI_SERVER_HOST}/api/v4/projects/${CI_PROJECT_ID}/packages/pypi/simple"   vault-client
```

**Локально (Deploy token или PAT):**
```bash
pip install   --index-url "https://<user>:<token>@gitlab.tripster.ru/api/v4/projects/<project_id>/packages/pypi/simple"   vault-client
```

#### uv

`uv` удобно настраивать через индекс в `pyproject.toml` потребляющего проекта:

```toml
[project]
dependencies = ["vault-client"]

[tool.uv.sources]
vault-client = { index = "gitlab" }

[[tool.uv.index]]
name = "gitlab"
url = "https://<gitlab_host>/api/v4/projects/<project_id>/packages/pypi/simple"
explicit = true
```

Креды лучше задавать через env:
```bash
export UV_INDEX_GITLAB_USERNAME="gitlab-ci-token"
export UV_INDEX_GITLAB_PASSWORD="<token>"
uv sync
```

#### Poetry

```bash
poetry source add --priority=supplemental gitlab   "https://<gitlab_host>/api/v4/projects/<project_id>/packages/pypi/simple"

poetry config http-basic.gitlab "gitlab-ci-token" "<token>"
poetry add vault-client --source gitlab
```

---

## Быстрый старт

### 1) Явная инициализация (рекомендуется)

```python
from vault_client import VaultManager, VaultSettings, VaultAuth

settings = VaultSettings(
    addr="https://vault.example.com",
    verify=True,
    namespace=None,  # или "your-namespace" для enterprise
)

auth = VaultAuth(token="s.xxxxx")  # или VaultAuth(approle=(role_id, secret_id))

vm = VaultManager(settings=settings, auth=auth)

secret = vm.get_secret("kv", "path/to/secret")
print(secret["username"])
```

### 2) AppRole

```python
auth = VaultAuth(approle=("ROLE_ID", "SECRET_ID"))
vm = VaultManager(settings=settings, auth=auth)
```

### 3) Vault JWT auth backend

```python
from vault_client import VaultAuth, VaultJWTAuth

auth = VaultAuth(
    jwt=VaultJWTAuth(
        role="gitlab-role",
        mount_point="jwt",
        jwt="eyJhbGciOi...",
    )
)
vm = VaultManager(settings=settings, auth=auth)
```

Если на auth mount в Vault настроен `default_role`, `role` можно не передавать:

```python
auth = VaultAuth(jwt=VaultJWTAuth(mount_point="jwt", jwt="eyJhbGciOi..."))
```

### 4) Удобный default manager (ENV / Airflow Variables)

> Это удобство для быстрых сценариев и Airflow. В больших проектах лучше делать явную
> инициализацию и DI.

Поддерживаемые ключи:
- `VAULT_ADDR` или `VAULT_SERVER_URL`
- `VAULT_VERIFY` (true/false/0/1)
- `VAULT_NAMESPACE`
- `VAULT_TOKEN` **или**
- `VAULT_AUTH_METHOD=jwt` + `VAULT_JWT` / `VAULT_ID_TOKEN` / `VAULT_JWT_ENV_VAR` / `VAULT_JWT_FILE`
  - опционально: `VAULT_AUTH_ROLE`
  - path: `VAULT_PATH` или `VAULT_AUTH_PATH`
- `VAULT_ROLE` + `VAULT_PATH` для Kubernetes auth **или**
- `VAULT_ROLE_ID` + `VAULT_SECRET_ID`

```python
from vault_client import get_default_manager

vm = get_default_manager()
secret = vm.get_secret("kv", "path/to/secret")
```

### 5) GitLab CI -> Vault JWT

Ниже пример именно для Vault JWT/OIDC auth backend, а не Kubernetes auth с JWT:

```yaml
job:
  id_tokens:
    VAULT_ID_TOKEN:
      aud: https://vault.example.com
  variables:
    VAULT_SERVER_URL: https://vault.example.com
    VAULT_AUTH_METHOD: jwt
    VAULT_AUTH_PATH: jwt
    VAULT_AUTH_ROLE: gitlab-role
  script:
    - python -c "from vault_client import get_default_manager; print(get_default_manager().get_secret('kv', 'path/to/secret'))"
```

---

## API

### `VaultManager.get_secret(mount_point, path, kv_version=None) -> dict`
Читает секрет. Если `kv_version` не указан, версия KV определяется автоматически по mount configuration.

### `VaultManager.upsert_secret(mount_point, path, secret)`
Создаёт/обновляет секрет.

### `VaultManager.list_secrets(mount_point, path="") -> list[str]`
Листит ключи по префиксу.

### `VaultManager.list_all_secrets(mount_point, path="") -> list[str]`
Рекурсивно получает все пути.

### `VaultManager.copy_secret(source_mount, target_mount, path)`
Копирует секрет между mount points.

### Кэш
По умолчанию включён LRU-кэш чтения (`cache_enabled=True`). Если у вас часто ротируются секреты — можно:
- выключить кэш: `VaultManager(..., cache_enabled=False)`
- или инвалидировать: `vm.clear_cache()`

---

## Best practices

- **Не логируйте значения секретов.**
- Используйте **deploy token** или **project access token** с минимальными правами.
- Для GitLab CI передавайте в Vault именно ID token/JWT и настраивайте Vault JWT auth backend.
- Делайте зависимости на пакет версионно (`>=0.2,<0.3`), чтобы защититься от случайных breaking changes.

---

## Релизы и CI/CD

### Как релизить (tag vX.Y.Z)

Релиз делается через git-тег формата `vX.Y.Z`.

```bash
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

Пайплайн на тег:
1) проставляет версию пакета по тегу,
2) собирает wheel/sdist,
3) публикует в GitLab Package Registry текущего проекта,
4) проверяет установку пакета из registry.

---

## Разработка

```bash
python -m venv .venv
. .venv/bin/activate
pip install -U pip uv
uv pip install -e ".[dev]"
pytest -q
```
