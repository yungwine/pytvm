# pytvm

[![PyPI version](https://badge.fury.io/py/pytvm.svg)](https://badge.fury.io/py/pytvm) 
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/pytvm)](https://pypi.org/project/pytvm/)
[![Downloads](https://static.pepy.tech/badge/pytvm)](https://pepy.tech/project/pytvm)
[![Downloads](https://static.pepy.tech/badge/pytvm/month)](https://pepy.tech/project/pytvm)
[![](https://img.shields.io/badge/%F0%9F%92%8E-TON-grey)](https://ton.org)

> :warning: **WARNING: The pytvm library is currently in active development. Features and functionality may change frequently. Please keep this in mind when using this library.**

**pytvm** is a Python binding to the C++ TON Virtual Machine (TVM) emulator. It lets you:

* Run get methods locally, for trustless and fast data retrieval
* Emulate internal and external messages
* Emulate transactions with all their phases
* Emulate traces: a message and every transaction it causes

## Installation

```commandline
pip install pytvm
```

Wheels include the emulator and work with Python 3.9 and newer on:

| Platform | Architecture | Requirements |
|---|---|---|
| Linux | x86_64, arm64 | glibc 2.35 or newer: Ubuntu 22.04, Debian 12 |
| macOS | arm64, x86_64 | macOS 15 or newer |
| Windows | x86_64 | |

On other systems you need your own build of the emulator, see [Installation](https://github.com/yungwine/pytvm/blob/master/docs/installation.md).

## Quick start

Run a get method of a contract from its code and data:

```python
from pytoniq_core import Cell, begin_cell
from pytvm.tvm_emulator import TvmEmulator

code = Cell.one_from_boc('te6ccgEBBAEAPQABFP8A9KQT9LzyyAsBAgFiAgMAPND4kfJA1ywj9DsnfPK/0x/R7UTQ0x/RoMjLH8ntVAARoTQx2omhpj+j')
data = begin_cell().store_uint(5, 32).end_cell()

emulator = TvmEmulator(code, data)
result = emulator.run_get_method('counter', [])
print(result['stack'])
```

This prints `[5]`.

With [pytoniq](https://github.com/yungwine/pytoniq) you can run get methods of contracts from the network. It downloads the account state, checks the proofs and executes the method locally:

```python
import asyncio
from pytoniq import LiteBalancer


async def main():
    async with LiteBalancer.from_mainnet_config(trust_level=1) as client:
        print(await client.run_get_method_local('EQCxE6mUtQJKFnGfaROTKOt1lZbDiiX1kCixRv7Nw2Id_sDs', 'get_jetton_data', []))

asyncio.run(main())
```

## Documentation

* [Get methods and messages](https://github.com/yungwine/pytvm/blob/master/docs/tvm-emulator.md): `TvmEmulator`
* [Transactions](https://github.com/yungwine/pytvm/blob/master/docs/transactions.md): `TransactionEmulator`
* [Traces](https://github.com/yungwine/pytvm/blob/master/docs/traces.md): `TraceEmulator`, including a jetton transfer
* [Settings](https://github.com/yungwine/pytvm/blob/master/docs/settings.md): network config, libraries, previous blocks and logs
* [Installation](https://github.com/yungwine/pytvm/blob/master/docs/installation.md): your own emulator build, other versions, running the tests

Complete scripts are in the [examples](https://github.com/yungwine/pytvm/tree/master/examples) folder.

## License

pytvm is available under the [MIT License](https://github.com/yungwine/pytvm/blob/master/LICENSE). The emulator library inside the wheels is built from the [TON repository](https://github.com/ton-blockchain/ton) and is distributed under the licenses of that repository.

## Donation

TON wallet: `EQBvW8Z5huBkMJYdnfAEM5JqTNkuWX3diqYENkWsIL0XggGG`
