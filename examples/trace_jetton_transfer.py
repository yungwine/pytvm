import asyncio
import sys

from pytoniq import LiteBalancer
from pytoniq_core import Address, CurrencyCollection, InternalMsgInfo, MessageAny, begin_cell

from pytvm.transaction_emulator import TraceEmulator, TraceResult, TransactionEmulator


USDT_MASTER = Address('EQCxE6mUtQJKFnGfaROTKOt1lZbDiiX1kCixRv7Nw2Id_sDs')
AMOUNT = 10 ** 6


def create_transfer(sender: Address, jetton_wallet: Address, recipient: Address) -> MessageAny:
    body = (begin_cell()
            .store_uint(0x0f8a7ea5, 32)
            .store_uint(0, 64)
            .store_coins(AMOUNT)
            .store_address(recipient)
            .store_address(sender)
            .store_bit(0)
            .store_coins(1)
            .store_bit(0)
            .end_cell())
    info = InternalMsgInfo(
        ihr_disabled=True, bounce=True, bounced=False, src=sender, dest=jetton_wallet,
        value=CurrencyCollection(10 ** 8), ihr_fee=0, fwd_fee=0, created_lt=0, created_at=0,
    )
    return MessageAny(info=info, init=None, body=body)


def show(trace: TraceResult, depth: int = 0) -> None:
    if trace['error'] is not None:
        print('  ' * depth + trace['error']['message'])
        return
    transaction = trace['transaction']
    compute = transaction.description.compute_ph
    status = 'skipped' if compute.type_ == 'skipped' else f'exit code {compute.exit_code}'
    print('  ' * depth + f'{transaction.in_msg.info.dest.to_str()}: {status}, fees {transaction.total_fees.grams}')
    for child in trace['children']:
        show(child, depth + 1)


async def main(sender: Address, recipient: Address):
    async with LiteBalancer.from_mainnet_config(trust_level=2) as client:
        stack = [begin_cell().store_address(sender).to_slice()]
        jetton_wallet = (await client.run_get_method_local(USDT_MASTER, 'get_wallet_address', stack))[0].load_address()
        trace_emulator = TraceEmulator(client, TransactionEmulator())
        show(await trace_emulator.emulate(create_transfer(sender, jetton_wallet, recipient)))


if __name__ == '__main__':
    asyncio.run(main(Address(sys.argv[1]), Address(sys.argv[2])))
