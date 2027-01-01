import typing

from .engine import EmulatorEngine
from .utils import cell_to_b64, check_config, DEFAULT_CONFIG_BOC

from pytoniq_core import Cell


class EmulatorConfig:

    pointer = None

    def __init__(
            self,
            config: typing.Union[Cell, str, bytes] = None,
            engine: EmulatorEngine = None
    ):
        """
        Blockchain config that is parsed once and shared between emulators

        :param config: blockchain config boc or Cell, if None - default config will be used
        :param engine: TVM Engine, must be loaded from the same library as the engines of the emulators
        """
        if engine is None:
            from .engine import EmulatorEngineC
            engine = EmulatorEngineC.default()
        self.engine = engine

        if config is None:
            config = DEFAULT_CONFIG_BOC
        if isinstance(config, str):
            config = config.encode()
        check_config(config)

        self.pointer = self.engine.emulator_config_create(cell_to_b64(config))
        if not self.pointer:
            raise ValueError('failed to create emulator config: invalid config')

    def __del__(self):
        if self.pointer:
            self.engine.emulator_config_destroy(self.pointer)
