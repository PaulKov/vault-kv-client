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

auth = VaultAuth(token="s.xxxxx")

vm = VaultManager(settings=settings, auth=auth)

secret = vm.get_secret("kv", "path/to/secret")
print(secret["username"])
```

### 2) Аутентификация

Поддерживаемые auth methods:
- `token`
- `approle`
- `kubernetes`
- `jwt`

Подробные примеры для всех способов аутентификации, `ENV/get_default_manager()`,
GitLab CI и ограничения Airflow fallback вынесены в
[docs/auth-methods.md](docs/auth-methods.md).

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
