# Auth Methods

Подробная инструкция по всем поддерживаемым способам аутентификации в `vault-client`.

Поддерживаемые auth methods:
- `token`
- `approle`
- `kubernetes`
- `jwt`

Важно:
- в `VaultAuth(...)` можно указывать только один метод аутентификации за раз
- `jwt` здесь означает Vault JWT/OIDC auth backend, а не Kubernetes auth с JWT service account token
- для Kubernetes auth через ENV каноническое значение `VAULT_AUTH_METHOD` теперь `k8s`
- `VAULT_AUTH_METHOD=kubernetes` продолжает работать как alias
- legacy-конфиг `VAULT_AUTH_METHOD=jwt` вместе с `VAULT_ROLE` и `VAULT_PATH` временно поддерживается как мостик для старых Airflow deployment'ов, но считается deprecated

## 1. Явная инициализация через Python API

Общий шаблон:

```python
from vault_client import VaultManager, VaultSettings, VaultAuth

settings = VaultSettings(
    addr="https://vault.example.com",
    verify=True,
    namespace=None,
)
```

### Token

```python
auth = VaultAuth(token="s.xxxxx")
vm = VaultManager(settings=settings, auth=auth)
```

Используйте этот вариант, если у приложения уже есть готовый Vault token.

### AppRole

```python
auth = VaultAuth(approle=("ROLE_ID", "SECRET_ID"))
vm = VaultManager(settings=settings, auth=auth)
```

Используйте этот вариант, если приложение получает `role_id` и `secret_id`, а не готовый Vault token.

### Kubernetes auth

```python
from vault_client.settings import VaultKubernetesAuth

auth = VaultAuth(
    kubernetes=VaultKubernetesAuth(
        role="app-role",
        mount_point="k8s",
        jwt="k8s-service-account-jwt",
    )
)
vm = VaultManager(settings=settings, auth=auth)
```

Если JWT явно не передан, библиотека попробует прочитать его из файла
`/var/run/secrets/kubernetes.io/serviceaccount/token`:

```python
from vault_client.settings import VaultKubernetesAuth

auth = VaultAuth(
    kubernetes=VaultKubernetesAuth(
        role="app-role",
        mount_point="k8s",
    )
)
vm = VaultManager(settings=settings, auth=auth)
```

Это сценарий именно для Vault Kubernetes auth backend.

### Vault JWT auth backend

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

Поля `VaultJWTAuth`:
- `role` — имя Vault role; необязательное поле
- `mount_point` — путь auth backend, по умолчанию `jwt`
- `jwt` — JWT / ID token строкой
- `jwt_file` — путь к файлу, из которого надо прочитать JWT

Обязательно должен быть задан хотя бы один источник токена:
- `jwt`
- `jwt_file`

Пример с `jwt_file`:

```python
auth = VaultAuth(
    jwt=VaultJWTAuth(
        role="gitlab-role",
        mount_point="jwt",
        jwt_file="/tmp/gitlab_jwt",
    )
)
vm = VaultManager(settings=settings, auth=auth)
```

Если на auth mount в Vault настроен `default_role`, поле `role` можно не передавать:

```python
auth = VaultAuth(
    jwt=VaultJWTAuth(
        mount_point="jwt",
        jwt="eyJhbGciOi...",
    )
)
vm = VaultManager(settings=settings, auth=auth)
```

Это сценарий для Vault JWT/OIDC auth backend, например когда JWT приходит из GitLab CI.

## 2. Использование через ENV и `get_default_manager()`

```python
from vault_client import get_default_manager

vm = get_default_manager()
secret = vm.get_secret("kv", "path/to/secret")
```

Общие connection keys:
- `VAULT_ADDR` или `VAULT_SERVER_URL`
- `VAULT_VERIFY`
- `VAULT_NAMESPACE`
- `VAULT_SKIP_VERIFY`
- `VAULT_CACERT`
- `VAULT_CACERT_BYTES`

### ENV для Token

```bash
export VAULT_ADDR="https://vault.example.com"
export VAULT_TOKEN="s.xxxxx"
```

### ENV для AppRole

```bash
export VAULT_ADDR="https://vault.example.com"
export VAULT_ROLE_ID="ROLE_ID"
export VAULT_SECRET_ID="SECRET_ID"
```

### ENV для Kubernetes auth

```bash
export VAULT_ADDR="https://vault.example.com"
export VAULT_AUTH_METHOD="k8s"
export VAULT_ROLE="app-role"
export VAULT_PATH="k8s"
```

Поддерживается и явный alias:

```bash
export VAULT_AUTH_METHOD="kubernetes"
```

Если Kubernetes service account token лежит не в дефолтном файле, можно передать его явно:

```bash
export VAULT_JWT="k8s-service-account-jwt"
```

или указать путь к файлу:

```bash
export VAULT_JWT_FILE="/path/to/token"
```

Legacy bridge для старых deployment'ов Airflow:

```bash
export VAULT_AUTH_METHOD="jwt"
export VAULT_ROLE="app-role"
export VAULT_PATH="k8s"
```

Такой конфиг по-прежнему будет распознан как Kubernetes auth, но библиотека выдаст `FutureWarning` и рекомендует перейти на `VAULT_AUTH_METHOD=k8s`.

### ENV для Vault JWT auth

```bash
export VAULT_SERVER_URL="https://vault.example.com"
export VAULT_AUTH_METHOD="jwt"
export VAULT_AUTH_ROLE="gitlab-role"
export VAULT_AUTH_PATH="jwt"
export VAULT_ID_TOKEN="$GITLAB_ID_TOKEN"
```

Если имя переменной с токеном произвольное, можно указать его через:

```bash
export VAULT_JWT_ENV_VAR="GITLAB_VAULT_JWT"
```

Тогда библиотека прочитает JWT из переменной окружения `GITLAB_VAULT_JWT`.

Приоритеты для JWT auth:
- address: `VAULT_ADDR` > `VAULT_SERVER_URL`
- jwt: `VAULT_JWT` > env из `VAULT_JWT_ENV_VAR` > `VAULT_ID_TOKEN` > `VAULT_JWT_FILE`
- path: `VAULT_PATH` > `VAULT_AUTH_PATH` > `jwt`

Важно:
- если задан `VAULT_TOKEN`, он имеет приоритет над JWT auth
- для JWT-сценария используйте `VAULT_AUTH_ROLE`, а не `VAULT_ROLE`
- `VAULT_ROLE` относится к Kubernetes auth
- `VAULT_AUTH_METHOD=jwt` вместе с `VAULT_ROLE` поддерживается только как deprecated legacy bridge для Kubernetes auth
- если явно указан `VAULT_AUTH_METHOD=jwt`, но токен не передан, библиотека выбросит ошибку конфигурации

## 3. GitLab CI -> Vault JWT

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

Если переменную с токеном вы хотите назвать иначе:

```yaml
job:
  id_tokens:
    GITLAB_VAULT_JWT:
      aud: https://vault.example.com
  variables:
    VAULT_SERVER_URL: https://vault.example.com
    VAULT_AUTH_METHOD: jwt
    VAULT_AUTH_PATH: jwt
    VAULT_AUTH_ROLE: gitlab-role
    VAULT_JWT_ENV_VAR: GITLAB_VAULT_JWT
```

## 4. Ограничения и замечания

- fallback через Airflow Variables сейчас покрывает connection keys, `VAULT_TOKEN` и `VAULT_ROLE_ID`/`VAULT_SECRET_ID`
- `kubernetes` и `jwt` auth сейчас поддерживаются через ENV, а не через Airflow Variables fallback
- если JWT backend в Vault смонтирован не на `auth/jwt`, обязательно укажите свой `mount_point` или `VAULT_AUTH_PATH`
