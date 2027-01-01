# Settings

## Network config

Contracts and the emulator use the network config: gas prices, fees, the global version that decides which TVM instructions are available, and so on.

`TransactionEmulator` uses `pytvm.utils.DEFAULT_CONFIG_BOC` unless you pass another config. It is the mainnet config at masterchain block 115626583 (January 1, 2027, global version 18) without the validator sets, parameters 32 to 37. `TvmEmulator` has no config until you call `set_c7`.

The network config changes over time. For exact fees, download the current one with `LiteClient` from pytoniq:

```python
from pytoniq import LiteClient

async with LiteClient.from_mainnet_config(trust_level=2) as client:
    response = await client.liteserver_request('getConfigAll', {'mode': 0, 'id': client.last_mc_block.to_dict()})

config = Cell.one_from_boc(response['config_proof'])[0][3][1]
emulator = TransactionEmulator(config=config)
```

This code trusts the liteserver and does not check the proof. `LiteBalancer` has no `liteserver_request` method.

### Share a config

If you create many emulators with the same config, load it once with `EmulatorConfig`. Otherwise every emulator parses it again, which takes about a millisecond, often longer than a get method itself:

```python
from pytvm.config import EmulatorConfig

shared_config = EmulatorConfig(config)

transaction_emulator = TransactionEmulator(shared_config)
tvm_emulator = TvmEmulator(code, data)
tvm_emulator.set_c7(address, unixtime, balance, rand_seed_hex, shared_config)
```

`EmulatorConfig()` without arguments uses `DEFAULT_CONFIG_BOC`. To change the config later, call `set_config(shared_config)` on either emulator.

## Libraries

Some contracts, such as jetton wallets of USDT, keep only a hash of their code in the account. The code itself is in the library storage of the masterchain. `TraceEmulator` and `run_get_method_local` in pytoniq download libraries automatically. With `TvmEmulator` and `TransactionEmulator` you need to set them yourself.

If a library is missing, `missing_library` in the result of `TvmEmulator` has its hash. Build a dictionary of libraries and pass it to `TvmEmulator.set_libraries` or `TransactionEmulator.set_libs`:

```python
from pytoniq_core import HashMap


def serialize_library(src, dest):
    dest.store_uint(0, 2).store_ref(src).store_maybe_ref(None)


def build_libraries(cells):
    libraries = HashMap(256, value_serializer=serialize_library)
    for cell in cells:
        libraries.set_int_key(int.from_bytes(cell.hash, 'big'), cell)
    return libraries.serialize()
```

`client.get_libraries([library_hash])` in pytoniq returns library cells from the network.

## Previous blocks

Contracts can read ids of previous masterchain blocks with `PREVMCBLOCKS`, `PREVKEYBLOCK` and `PREVMCBLOCKS_100`. `TraceEmulator` downloads this data automatically. With `TvmEmulator` and `TransactionEmulator`, call `set_prev_blocks_info`. Without it the instructions fail with exit code 7.

With a pytoniq client:

```python
from pytvm.transaction_emulator import get_prev_blocks_info

emulator.set_prev_blocks_info(await get_prev_blocks_info(client, client.last_mc_block))
```

With your own data:

```python
from pytvm.transaction_emulator import serialize_prev_blocks_info

emulator.set_prev_blocks_info(serialize_prev_blocks_info(last_blocks, key_block, last_blocks_100))
```

`last_blocks` are the 16 last masterchain blocks, `key_block` is the last key block, and `last_blocks_100` are the 16 last blocks whose seqno is divisible by 100. Both lists start from the newest block. All blocks are `pytoniq_core.BlockIdExt`.

## Logs

Both emulators take `verbosity_level`, and the log of the contract is in `vm_log` of the result:

| Level | Log |
|---|---|
| 0 | Instructions. `TransactionEmulator` keeps only the last 256 characters |
| 1 | Instructions, full log |
| 2 | Also the cell hash and the offset of every instruction |
| 3 | Also the remaining gas |
| 4 | Also the stack before every instruction |

Higher levels are slower.

`set_debug_enabled(True)` adds the output of debug instructions, such as `DUMPSTK`, to `vm_log`. The emulator applies this setting once per process, so call it before the first emulation. Later calls have no effect.

The emulator library itself prints errors to stderr, which is separate from `vm_log`. This is off by default. To turn it on, create the engine with `EmulatorEngineC.default(verbosity_level=1)` and pass it to the emulator as `engine`. Use it when a setter returns `False` and you don't know why.

## Emulator version

To see which version of the library is loaded:

```python
from pytvm.engine import EmulatorEngineC

print(EmulatorEngineC.default().emulator_version())
```

The result has the hash and the date of a commit in the [TON repository](https://github.com/ton-blockchain/ton).
