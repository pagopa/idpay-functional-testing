"""Parse configuration file to obtain current settings.
"""
from collections.abc import Mapping
from pathlib import Path

from dynaconf import Dynaconf

PARI_ENV_VAR_PREFIX = 'PARI'

# `envvar_prefix` = export envvars with IDPAY_ENV_VAR_PREFIX as prefix.
# `settings_files` = Load settings files in the order.
BE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BE_ROOT.parent

settings = Dynaconf(
    envvar_prefix=PARI_ENV_VAR_PREFIX,
    settings_files=[str(REPO_ROOT / 'conf' / 'settings.yaml'), str(BE_ROOT / 'settings.yaml')],
)


def _resolve_secret_path(value):
    # A relative path is looked up from the current directory first, then from the repository root.
    path = Path(value)
    if path.is_absolute() or path.exists():
        return str(path)
    return str(REPO_ROOT / path)


settings.SECRET_PATH = _resolve_secret_path(settings.SECRET_PATH)

# Load only the explicitly selected environment; never fall back to empty secrets.
all_secrets = Dynaconf(settings_files=settings.SECRET_PATH)

if settings.TARGET_ENV not in all_secrets:
    raise ValueError(
        f"Missing environment '{settings.TARGET_ENV}' in {settings.SECRET_PATH}. "
        "Set PARI_TARGET_ENV to the intended environment and PARI_SECRET_PATH "
        "to its configuration file. No tests have been started."
    )
secrets = all_secrets[settings.TARGET_ENV]
if not isinstance(secrets, Mapping) or not secrets:
    raise ValueError(
        f"Environment '{settings.TARGET_ENV}' in {settings.SECRET_PATH} "
        "must contain a nonempty configuration object."
    )
