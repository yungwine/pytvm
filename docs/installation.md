# Installation

`pip install pytvm` installs a wheel with the emulator for the [supported platforms](../README.md#installation). One wheel fits every Python version starting from 3.9.

On other systems, such as Alpine Linux, older distributions and macOS before 15, pip installs pytvm without the emulator. Creating an emulator then fails with `ImportError: No emulator binaries found`. You can still use pytvm with your own build of the emulator library.

## Your own emulator library

1. Get the library. Either download `libemulator` for your platform from the [TON releases](https://github.com/ton-blockchain/ton/releases), or build the `emulator` target of the [TON repository](https://github.com/ton-blockchain/ton).
2. Install pytvm and pass the path to the library:

```python
from pytvm.engine import EmulatorEngineC
from pytvm.transaction_emulator import TransactionEmulator
from pytvm.tvm_emulator import TvmEmulator

engine = EmulatorEngineC('/path/to/libemulator.so')

transaction_emulator = TransactionEmulator(engine=engine)
tvm_emulator = TvmEmulator(code, data, engine=engine)
```

Code that creates emulators itself, like `run_get_method_local` in pytoniq, uses the library from the package. To replace it, put your file into the `engine` folder of the installed package. The file name must start with `libemulator`, and it must be the only such file there. This command prints the folder:

```commandline
python -c "import pytvm.engine; print(pytvm.engine.__path__[0])"
```

The library must support the TVM version of the network. An older one fails with exit code 6 on instructions it does not know. [Emulator version](settings.md#emulator-version) shows how to check what is loaded.

## Development

The repository does not contain the library. To run the tests, clone the repository, download the library for your platform into `pytvm/engine` and install the dependencies. On Linux x86_64:

```commandline
git clone https://github.com/yungwine/pytvm
cd pytvm
curl -fLo pytvm/engine/libemulator-linux-x86_64.so https://github.com/ton-blockchain/ton/releases/download/$(cat TON_VERSION)/libemulator-linux-x86_64.so
pip install -r requirements.txt pytest
python -m pytest
```

Library names for other platforms:

| Platform | File |
|---|---|
| Linux arm64 | `libemulator-linux-arm64.so` |
| macOS arm64 | `libemulator-mac-arm64.dylib` |
| macOS x86_64 | `libemulator-mac-x86-64.dylib` |
| Windows x86_64 | `libemulator.dll` |

The `TON_VERSION` file in the repository has the TON release that the wheels are built from.
