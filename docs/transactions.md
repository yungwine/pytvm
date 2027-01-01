# Transactions

`TransactionEmulator` applies a message to an account the way a validator does: it charges fees, runs the contract, performs its actions and returns the resulting transaction and the new account state. It emulates one transaction. To follow outgoing messages to other contracts, use [`TraceEmulator`](traces.md).

## Emulate a transaction

`emulate_transaction` takes two cells: a serialized `ShardAccount` and a serialized message, internal or external. This example deploys the contract from [Get methods and messages](tvm-emulator.md) and increases its counter with the same message:

```python
from pytoniq_core import Address, Cell, CurrencyCollection, InternalMsgInfo, MessageAny, ShardAccount, StateInit, begin_cell
from pytvm.transaction_emulator import TransactionEmulator

code = Cell.one_from_boc('te6ccgEBBAEAPQABFP8A9KQT9LzyyAsBAgFiAgMAPND4kfJA1ywj9DsnfPK/0x/R7UTQ0x/RoMjLH8ntVAARoTQx2omhpj+j')
state_init = StateInit(code=code, data=begin_cell().store_uint(5, 32).end_cell())
contract = Address((0, state_init.serialize().hash))
sender = Address('EQCPCZU37-aComPLgaQBcOkevn4x5GJHSfZsFt6eF9DpHcw4')

info = InternalMsgInfo(
    ihr_disabled=True, bounce=True, bounced=False, src=sender, dest=contract,
    value=CurrencyCollection(5 * 10 ** 7), ihr_fee=0, fwd_fee=0, created_lt=0, created_at=0,
)
body = begin_cell().store_uint(0x7e8764ef, 32).store_uint(3, 32).end_cell()
message = MessageAny(info=info, init=state_init, body=body)
empty_account = ShardAccount(account=None, last_trans_hash=bytes(32), last_trans_lt=0)

emulator = TransactionEmulator()
result = emulator.emulate_transaction(empty_account.serialize(), message.serialize())

transaction = result['transaction']
storage = result['shard_account'].account.storage
print(transaction.description.compute_ph.exit_code)
print(transaction.total_fees.grams)
print(storage.state.state_init.data.begin_parse().load_uint(32))
```

The counter at the end is `8`. To send one more message to the same account, pass `result['shard_account'].cell` as the first argument of the next call.

For an account from the network, take the state from pytoniq:

```python
account, shard_account = await client.raw_get_account_state(address)
result = emulator.emulate_transaction(shard_account.cell, message.serialize())
```

`shard_account` is `None` if the account does not exist. Use `empty_account` from the example above in this case.

## Result

If the transaction was created, `success` is `True`:

| Key | Value |
|---|---|
| `transaction` | `pytoniq_core.Transaction`. The exit code is in `description.compute_ph`, outgoing messages are in `out_msgs` |
| `shard_account` | New account state, `pytoniq_core.ShardAccount` |
| `actions` | Actions the contract created, as a list of `OutAction` |
| `vm_log` | Execution log, see [Logs](settings.md#logs) |
| `elapsed_time` | Execution time in seconds |

`success` does not mean that the contract succeeded. If it throws an exception, the transaction still exists: `description.aborted` is `True` and `compute_ph.exit_code` has the exit code. If the contract did not run at all, for example because the account has no code, `compute_ph.type_` is `skipped` and there is no exit code.

If there is no transaction, `success` is `False` and `error` has the reason. `external_not_accepted` is `True` if the contract rejected an external message. The result then also has `vm_exit_code` and `vm_log`.

## Settings

| Method | Default | Description |
|---|---|---|
| `set_unixtime(unixtime)` | Current time | Time of the transaction. Set it when you replay an old message, because wallets check its expiration time |
| `set_lt(lt)` | Next after the last transaction of the account | Logical time |
| `set_rand_seed(rand_seed_hex)` | Random, chosen once per emulator | Random seed, 64 hex characters |
| `set_ignore_chksig(ignore_chksig)` | `False` | Accept any signature. You can emulate a transfer from a wallet without its private key |
| `set_config(config)` | `DEFAULT_CONFIG_BOC` | [Network config](settings.md#network-config), a cell or `EmulatorConfig`. Can also be passed to the constructor |
| `set_libs(libs)` | None | [Libraries](settings.md#libraries) |
| `set_prev_blocks_info(info)` | None | [Previous blocks](settings.md#previous-blocks) |
| `set_debug_enabled(debug_enabled)` | `False` | Debug instructions, see [Logs](settings.md#logs) |

The constructor and `set_config` raise `ValueError` if the config is not valid.

## Tick and tock transactions

The network runs special contracts in the masterchain, such as the config contract and the elector, at the beginning and at the end of every block. To emulate these transactions, call `emulate_tick_tock_transaction(shard_account, is_tock)`. It takes no message and returns the same result.
