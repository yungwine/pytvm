import pytest
from pytoniq_core import Cell, begin_cell

from pytvm.config import EmulatorConfig
from pytvm.engine import EmulatorEngineC
from pytvm.transaction_emulator import TransactionEmulator
from pytvm.tvm_emulator import TvmEmulator
from pytvm.utils import DEFAULT_CONFIG_BOC

ADDRESS = '0:' + '00' * 32


def test_emulator_version():
    version = EmulatorEngineC.default().emulator_version()

    assert len(version['emulatorLibCommitHash']) == 40
    assert version['emulatorLibCommitDate']


@pytest.mark.parametrize('config', [b'garbage', Cell.empty()])
def test_invalid_config(config):
    with pytest.raises(ValueError):
        EmulatorConfig(config)


def test_tvm_emulators_share_config():
    # DROP; CONFIGROOT
    code = begin_cell().store_bytes(bytes.fromhex('30f829')).end_cell()
    config = EmulatorConfig()
    emulators = [TvmEmulator(code, Cell.empty()) for _ in range(3)]
    for emulator in emulators:
        assert emulator.set_c7(ADDRESS, 1700000000, 1, '00' * 32, config)
    del config

    for emulator in emulators:
        assert emulator.run_get_method(0, [])['stack'] == [Cell.one_from_boc(DEFAULT_CONFIG_BOC)]


def test_transaction_emulator_uses_shared_config(monkeypatch):
    config = EmulatorConfig()
    emulator = TransactionEmulator(config)
    passed = []
    monkeypatch.setattr(config.engine, 'transaction_emulator_set_config_object', lambda *args: passed.append(args))

    emulator.set_config(config)

    assert emulator.engine is config.engine
    assert passed == [(emulator.emulator, config.pointer)]
