import pytest

from utils.configs_loader import ModuleImporter
from utils.configs_loader import PyConfiguration


@pytest.fixture
def mock_configs():
    class MockConfigs:
        STRING_VALUE = 'test'
        INT_VALUE = 42
        FLOAT_VALUE = '0.25'
        BOOL_VALUE = True
        LIST_VALUE = ['item1', 'item2']
        MULTILINE_STRING = 'line1\\nline2'

    return MockConfigs


@pytest.fixture
def py_config(monkeypatch, mock_configs):
    class MockModuleImporter(ModuleImporter):
        @staticmethod
        def import_module(name):
            if name == 'test_configs':
                return mock_configs
            raise ImportError(f"No module named '{name}'")

    return PyConfiguration('test_configs', module_importer=MockModuleImporter)


def test_py_configuration_init_success(py_config):
    """Test successful initialization of PyConfiguration"""
    assert py_config.configs is not None
    assert hasattr(py_config.configs, 'STRING_VALUE')


def test_py_configuration_init_failure():
    """Test initialization with non-existent module"""
    with pytest.raises(ImportError):
        PyConfiguration('non_existent_module')


def test_get_value_basic(py_config):
    """Test basic value retrieval without casting"""
    value = py_config.get_value('STRING_VALUE')
    assert value == 'test'


def test_get_value_call(py_config):
    """Test basic value retrieval without casting"""
    value = py_config('STRING_VALUE')
    assert value == 'test'


def test_get_value_with_cast(py_config):
    """Test value retrieval with type casting"""
    value = py_config.get_value('INT_VALUE', cast=int)
    assert value == 42
    assert isinstance(value, int)


def test_get_value_with_default(py_config):
    """Test value retrieval with default value"""
    value = py_config.get_value('NON_EXISTENT', default='default_value')
    assert value == 'default_value'


def test_get_value_missing_no_default(py_config):
    """Test value retrieval for missing attribute without default"""
    with pytest.raises(AttributeError):
        py_config.get_value('NON_EXISTENT')


def test_str_method(py_config):
    """Test str method"""
    value = py_config.str('STRING_VALUE')
    assert value == 'test'
    assert isinstance(value, str)


def test_str_method_multiline(py_config):
    """Test str method with multiline option"""
    value = py_config.str('MULTILINE_STRING', multiline=True)
    assert value == 'line1\nline2'
    assert '\n' in value


def test_bool_method(py_config):
    """Test bool method"""
    value = py_config.bool('BOOL_VALUE')
    assert value is True
    assert isinstance(value, bool)


def test_int_method(py_config):
    """Test int method"""
    value = py_config.int('INT_VALUE')
    assert value == 42
    assert isinstance(value, int)


def test_float_method_casts_value(py_config):
    value = py_config.float('FLOAT_VALUE')
    assert value == 0.25
    assert isinstance(value, float)


def test_list_method(py_config):
    """Test list method"""
    value = py_config.list('LIST_VALUE')
    assert value == ['item1', 'item2']
    assert isinstance(value, list)


def test_db_url_method(py_config):
    """Test db_url method"""

    class MockConfigsWithDB:
        DATABASE_URL = 'sqlite:///test.db'

    py_config.configs = MockConfigsWithDB
    value = py_config.db_url()
    assert isinstance(value, dict)
    assert value['ENGINE'] == 'django.db.backends.sqlite3'


def test_db_alias_method(py_config):
    """Test db alias method (should be same as db_url)"""
    assert py_config.db == py_config.db_url
