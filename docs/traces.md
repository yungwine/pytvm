# Traces

One message usually causes several transactions. A jetton transfer, for example, goes from your wallet to your jetton wallet, then to the jetton wallet of the recipient, then to the recipient. `TraceEmulator` follows this chain: it emulates a message, then all outgoing messages of the transaction, and so on.

## Emulate a jetton transfer

`TraceEmulator` downloads the accounts it needs, so it takes a network client. [pytoniq](https://github.com/yungwine/pytoniq) clients `LiteClient` and `LiteBalancer` work without changes:

```python
trace_emulator = TraceEmulator(client, TransactionEmulator())
trace = await trace_emulator.emulate(message)
```

[trace_jetton_transfer.py](../examples/trace_jetton_transfer.py) is a complete script. It checks what happens if someone sends 1 USDT, and doesn't need their private key: the message goes directly to their jetton wallet, as if their wallet contract had already sent it.

```commandline
pip install pytoniq pytvm
python examples/trace_jetton_transfer.py <sender address> <recipient address>
```

To start from the wallet contract, pass the signed external message you are going to send to the network. If you have no private key, sign the message with zeros and turn on `set_ignore_chksig(True)` in `TransactionEmulator`.

## Result

`emulate` returns a dictionary for the first transaction:

| Key | Value |
|---|---|
| `transaction` | `pytoniq_core.Transaction`, or `None` if there is no transaction |
| `children` | List of the same dictionaries, one for every outgoing internal message |
| `error` | `None`, or a dictionary with `message` and `exit_code` if there is no transaction |
| `vm_log` | Execution log, see [Logs](settings.md#logs) |

As in [`TransactionEmulator`](transactions.md#result), a contract that throws an exception still creates a transaction, so `error` is `None` and the exit code is in `transaction.description.compute_ph`.

This function checks every transaction of the trace:

```python
def is_successful(trace):
    return (
        trace['error'] is None
        and not trace['transaction'].description.aborted
        and all(is_successful(child) for child in trace['children'])
    )
```

A transfer to a wallet that is not deployed yet is also aborted, although the coins arrive. Skip transactions with `compute_ph.type_ == 'skipped'` if this is fine for you.

## Accounts and limits

* `TraceEmulator(api, transaction_emulator, limit=100, block=None, prev_blocks_info=True)` takes accounts from the last masterchain block, or from `block` if you pass it.
* Ids of previous blocks are downloaded once for the same block, see [Previous blocks](settings.md#previous-blocks). To set them yourself, pass `prev_blocks_info=False`.
* New states are kept in `current_states`. The next `emulate` call on the same object continues from them, as if the previous messages were already in the blockchain. Create a new object to start again from the network state.
* `limit` is the number of transactions for one object, not for one call. If a trace is longer, `emulate` raises an exception.
* All transactions get the same time. Transactions that other users send at the same moment are not taken into account, and the order of transactions can differ from the real one.

## Without the network

For tests you can keep accounts in memory. Implement `BlockchainApi`:

```python
from pytvm.transaction_emulator import BlockchainApi


class LocalApi(BlockchainApi):

    last_mc_block = None

    def __init__(self, accounts):
        self.accounts = accounts

    async def raw_get_account_state(self, address, block=None, *args, **kwargs):
        return None, self.accounts.get(address)

    async def get_libraries(self, library_list):
        return {}
```

`accounts` maps `Address` to `ShardAccount`. `raw_get_account_state` returns a pair, and `TraceEmulator` uses only the second item. It must be `None` if the account does not exist, otherwise a `ShardAccount` with the `cell` attribute, which `ShardAccount.deserialize` fills in.

If the contracts read previous blocks, also implement `get_prev_blocks_info(block)`. It returns the result of `serialize_prev_blocks_info`. Without it these contracts see no previous blocks.

[trace_local.py](../examples/trace_local.py) uses this class to emulate a jetton transfer between two wallets that exist only in memory.
