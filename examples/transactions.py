from pytoniq_core import Address, Cell, CurrencyCollection, InternalMsgInfo, MessageAny, ShardAccount, StateInit, begin_cell

from pytvm.transaction_emulator import TransactionEmulator


INCREASE = 0x7e8764ef

code = Cell.one_from_boc('te6ccgEBBAEAPQABFP8A9KQT9LzyyAsBAgFiAgMAPND4kfJA1ywj9DsnfPK/0x/R7UTQ0x/RoMjLH8ntVAARoTQx2omhpj+j')
state_init = StateInit(code=code, data=begin_cell().store_uint(5, 32).end_cell())
contract = Address((0, state_init.serialize().hash))
sender = Address('EQCPCZU37-aComPLgaQBcOkevn4x5GJHSfZsFt6eF9DpHcw4')


def create_message(body: Cell, init: StateInit = None) -> Cell:
    info = InternalMsgInfo(
        ihr_disabled=True, bounce=True, bounced=False, src=sender, dest=contract,
        value=CurrencyCollection(5 * 10 ** 7), ihr_fee=0, fwd_fee=0, created_lt=0, created_at=0,
    )
    return MessageAny(info=info, init=init, body=body).serialize()


def increase(by: int) -> Cell:
    return begin_cell().store_uint(INCREASE, 32).store_uint(by, 32).end_cell()


def show(name: str, result: dict) -> None:
    transaction = result['transaction']
    storage = result['shard_account'].account.storage
    counter = storage.state.state_init.data.begin_parse().load_uint(32)
    print(
        f'{name}: exit code {transaction.description.compute_ph.exit_code}, '
        f'fees {transaction.total_fees.grams}, balance {storage.balance.grams}, counter {counter}'
    )


emulator = TransactionEmulator()
account = ShardAccount(account=None, last_trans_hash=bytes(32), last_trans_lt=0).serialize()

result = emulator.emulate_transaction(account, create_message(increase(3), state_init))
show('deploy', result)

result = emulator.emulate_transaction(result['shard_account'].cell, create_message(increase(4)))
show('increase', result)

result = emulator.emulate_transaction(result['shard_account'].cell, create_message(Cell.empty()))
show('unknown message', result)
