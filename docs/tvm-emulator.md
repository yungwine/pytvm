# Get methods and messages

`TvmEmulator` runs the code of one contract. It executes get methods and messages without a blockchain around them: there are no fees, no action phase and no outgoing messages. To get a full transaction, use [`TransactionEmulator`](transactions.md).

The examples on this page use this contract, written in [Tolk](https://docs.ton.org/tolk):

```tolk
struct Storage {
    counter: uint32
}

struct (0x7e8764ef) Increase {
    by: uint32
}

fun onInternalMessage(in: InMessage) {
    val msg = Increase.fromSlice(in.body);
    var storage = Storage.fromCell(contract.getData());
    storage.counter += msg.by;
    contract.setData(storage.toCell());
}

get fun counter(): int {
    return Storage.fromCell(contract.getData()).counter;
}
```

## Create an emulator

```python
from pytoniq_core import Cell, begin_cell
from pytvm.tvm_emulator import TvmEmulator

code = Cell.one_from_boc('te6ccgEBBAEAPQABFP8A9KQT9LzyyAsBAgFiAgMAPND4kfJA1ywj9DsnfPK/0x/R7UTQ0x/RoMjLH8ntVAARoTQx2omhpj+j')
data = begin_cell().store_uint(5, 32).end_cell()

emulator = TvmEmulator(code, data)
```

`Cell.one_from_boc` accepts hex, base64 and bytes, so you can pass the output of any compiler or the code and data shown by an explorer.

The constructor raises `ValueError` if the code or the data is not valid.

## Run a get method

```python
result = emulator.run_get_method('counter', [])
print(result['stack'])
```

This prints `[5]`. The first argument is a method name or a numeric method id.

The result is a dictionary:

| Key | Value |
|---|---|
| `success` | `False` if the emulator could not start the method. Then the only other useful key is `error` |
| `vm_exit_code` | Exit code of the TVM. `0` and `1` mean success, `11` usually means that the method does not exist |
| `stack` | List of returned values |
| `gas_used` | Gas used |
| `vm_log` | Execution log, see [Logs](settings.md#logs) |
| `missing_library` | Hash of a library the contract needs, see [Libraries](settings.md#libraries) |

`success` is `True` even when the contract throws an exception, so always check `vm_exit_code` too.

### Arguments and returned values

| TVM type | Python type |
|---|---|
| Integer | `int` |
| Cell | `pytoniq_core.Cell` |
| Slice | `pytoniq_core.Slice` |
| Builder | `pytoniq_core.Builder` |
| Tuple | `pytoniq_core.tlb.VmTuple` |
| Null | `None` |

Addresses are slices. For example, `get_wallet_address` of a jetton master takes the owner address like this:

```python
owner = begin_cell().store_address('EQCPCZU37-aComPLgaQBcOkevn4x5GJHSfZsFt6eF9DpHcw4').to_slice()
stack = [owner]
```

To read an address from the result, use `result['stack'][0].load_address()`. [get_method.py](../examples/get_method.py) is a complete script.

Plain Python lists and strings are not supported as arguments. Create a new `VmTuple` for every call, because pytoniq-core empties it during serialization.

## Send a message

```python
body = begin_cell().store_uint(0x7e8764ef, 32).store_uint(3, 32).end_cell()
result = emulator.send_internal_message(body, 10 ** 7)
print(result['vm_exit_code'], emulator.run_get_method('counter', [])['stack'])
```

This prints `0 [8]`. The second argument is the value of the message in nanotons.

`send_external_message(body)` does the same for external messages. In both cases you pass only the body, not the whole message.

The emulator keeps the new state after a successful message, so the next call sees it. If the contract throws an exception, the state does not change.

Besides the keys described above, except `stack`, the result has:

| Key | Value |
|---|---|
| `accepted` | Whether the contract accepted the message. External messages are not accepted until the contract executes `ACCEPT` or `SETGASLIMIT` |
| `new_code`, `new_data` | Code and data after the message, as cells |
| `actions` | Actions the contract created, such as outgoing messages, as a list of `OutAction` |

## Set the context

By default the contract sees zero time, zero balance and an empty address, and network config parameters are not available. If the contract uses any of them, call `set_c7` first:

```python
import os
import time

from pytvm.utils import DEFAULT_CONFIG_BOC

emulator.set_c7(
    address='EQCPCZU37-aComPLgaQBcOkevn4x5GJHSfZsFt6eF9DpHcw4',
    unixtime=int(time.time()),
    balance=5 * 10 ** 9,
    rand_seed_hex=os.urandom(32).hex(),
    config=Cell.one_from_boc(DEFAULT_CONFIG_BOC),
)
```

The balance is in nanotons. `set_c7` returns `False` if the address or the seed is not valid, and raises `ValueError` if the config is not valid. [Network config](settings.md#network-config) explains what `DEFAULT_CONFIG_BOC` is, how to get a fresh config and how to share it between emulators.

Other settings:

* `set_gas_limit(gas_limit)` limits gas. The default is 1,000,000. Exit code `-14` means that the contract ran out of gas.
* `set_libraries(libraries)` and `set_prev_blocks_info(info)` are described in [Settings](settings.md), and `set_debug_enabled(debug_enabled)` in [Logs](settings.md#logs).
