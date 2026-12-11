import builtins
import logging
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import environ


logger = logging.getLogger(__name__)


class DjangoEnvironPrefix(environ.Env):
    def __init__(self, prefix: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.prefix = prefix


class ModuleImporter:
    @staticmethod
    def import_module(module_name: str) -> ModuleType:
        try:
            return __import__(module_name)
        except ImportError as exc:
            logger.warning('Failed to import module %s', module_name)
            raise exc from exc


class PyConfiguration:
    def __init__(self, module_name: builtins.str, module_importer: type[ModuleImporter] = ModuleImporter):
        self.configs = module_importer.import_module(module_name)

    def __call__(self, var, cast=None, default=environ.Env.NOTSET, parse_default: builtins.bool = False):
        return self.get_value(var, cast=cast, default=default, parse_default=parse_default)

    def get_value(self, var: builtins.str, cast=None, default: Any = environ.Env.NOTSET, parse_default: builtins.bool = False) -> Any:
        """Return value for given environment variable.

        :param str var:
            Name of variable.
        :param collections.abc.Callable or None cast:
            Type to cast return value as.
        :param default:
            If var not present in environ, return this instead.
        :param bool parse_default:
            Force to parse default.
        :returns: Value from environment or default (if set).
        """
        logger.debug("get '%s' casted as '%s' with default '%s'", var, cast, default)

        if hasattr(self.configs, var):
            value = getattr(self.configs, var)
            if cast is not None:
                value = cast(value)
            return value
        else:
            if default is environ.Env.NOTSET:
                raise AttributeError(f"No such attribute: '{var}'")
            return default

    def str(
        self, var: builtins.str, default: builtins.str | None | environ.NoValue = environ.Env.NOTSET, multiline: builtins.bool = False
    ) -> builtins.str | None:
        """
        :rtype: str
        """
        value = self.get_value(var, cast=str, default=default)
        if multiline:
            return re.sub(r'(\\r)?\\n', r'\n', value)
        return value

    def bool(self, var: builtins.str, default: builtins.bool | environ.NoValue = environ.Env.NOTSET) -> builtins.bool:
        """
        :rtype: bool
        """
        return self.get_value(var, cast=bool, default=default)

    def int(self, var: builtins.str, default: builtins.int | environ.NoValue = environ.Env.NOTSET) -> builtins.int:
        """
        :rtype: int
        """
        return self.get_value(var, cast=int, default=default)

    def float(self, var: builtins.str, default: builtins.float | environ.NoValue = environ.Env.NOTSET) -> builtins.float:
        """
        :rtype: float
        """
        return self.get_value(var, cast=float, default=default)

    def list(self, var: builtins.str, cast=None, default: builtins.list | environ.NoValue = environ.Env.NOTSET) -> builtins.list:
        """
        :rtype: list
        """
        return self.get_value(var, cast=list if not cast else [cast], default=default)

    def db_url(
        self,
        var: builtins.str = environ.Env.DEFAULT_DATABASE_ENV,
        default: builtins.str | environ.NoValue = environ.Env.NOTSET,
        engine: builtins.str | None = None,
    ):
        """Returns a config dictionary, defaulting to DATABASE_URL.

        The db method is an alias for db_url.

        :rtype: dict
        """
        return environ.Env.db_url_config(self.get_value(var, default=default), engine=engine)

    db = db_url


def load_configs(base_dir: Path) -> DjangoEnvironPrefix | PyConfiguration:
    try:
        return PyConfiguration('configs')
    except ImportError:
        pass

    configs = DjangoEnvironPrefix(prefix='DJANGO_')
    if configs.bool('READ_DOT_ENV_FILE', default=True):
        # OS environment variables take precedence over variables from .env
        configs.read_env(str(base_dir / '.env'))
    return configs
