import asyncio
import time
import typing

from pytoniq_core import (
    Account, AccountState, AccountStorage, Address, Cell, CurrencyCollection, ExternalMsgInfo, InternalMsgInfo,
    MessageAny, ShardAccount, StateInit, StorageInfo, begin_cell,
)
from pytoniq_core.tlb.account import StorageExtraInfo, StorageUsed

from pytvm.transaction_emulator import BlockchainApi, TraceEmulator, TraceResult, TransactionEmulator


WALLET_CODE = Cell.one_from_boc('te6ccgECFAEAAtQAART/APSkE/S88sgLAQIBIAIPAgFIAwYC5tAB0NMDIXGwkl8E4CLXScEgkl8E4ALTHyGCEHBsdWe9IoIQZHN0cr2wkl8F4AP6QDAg+kQByMoHy//J0O1E0IEBQNch9AQwXIEBCPQKb6Exs5JfB+AF0z/IJYIQcGx1Z7qSODDjDQOCEGRzdHK6kl8G4w0EBQB4AfoA9AQw+CdvIjBQCqEhvvLgUIIQcGx1Z4MesXCAGFAEywUmzxZY+gIZ9ADLaRfLH1Jgyz8gyYBA+wAGAIpQBIEBCPRZMO1E0IEBQNcgyAHPFvQAye1UAXKwjiOCEGRzdHKDHrFwgBhQBcsFUAPPFiP6AhPLassfyz/JgED7AJJfA+ICASAHDgIBIAgNAgFYCQoAPbKd+1E0IEBQNch9AQwAsjKB8v/ydABgQEI9ApvoTGACASALDAAZrc52omhAIGuQ64X/wAAZrx32omhAEGuQ64WPwAARuMl+1E0NcLH4AFm9JCtvaiaECAoGuQ+gIYRw1AgIR6STfSmRDOaQPp/5g3gSgBt4EBSJhxWfMYQE+PKDCNcYINMf0x/THwL4I7vyZO1E0NMf0x/T//QE0VFDuvKhUVG68qIF+QFUEGT5EPKj+AAkpMjLH1JAyx9SMMv/UhD0AMntVPgPAdMHIcAAn2xRkyDXSpbTB9QC+wDoMOAhwAHjACHAAuMAAcADkTDjDQOkyMsfEssfy/8QERITAG7SB/oA1NQi+QAFyMoHFcv/ydB3dIAYyMsFywIizxZQBfoCFMtrEszMyXP7AMhAFIEBCPRR8qcCAHCBAQjXGPoA0z/IVCBHgQEI9FHyp4IQbm90ZXB0gBjIywXLAlAGzxZQBPoCFMtqEssfyz/Jc/sAAgBsgQEI1xj6ANM/MFIkgQEI9Fnyp4IQZHN0cnB0gBjIywXLAlAFzxZQA/oCE8tqyx8Syz/Jc/sAAAr0AMntVA==')
JETTON_WALLET_CODE = Cell.one_from_boc('te6ccgECEwEAA4UAART/APSkE/S88sgLAQIBYgISAgLLAwgCAc4EBwL3CDHAJJfBOAB0NMDAXGwlRNfA/Ad4PpA+kAx+gAxcdch+gAx+gAwc6m0AALTHwHbPFsyNDQ0JIIQD4p+pbqaMGwiNl4xECPwGuAkghAXjUUZupswbCJeMhAkQwDwG+A3WzaCEFlfB7y6nwJxsPLSwFAjuvLixgHwHOBfBYAUGAFyAT/gzIG6VMICx+DPeIG7y0prQ0wcx0//T//QE0wfUMND6APoA+gD6APoA+gAwAAiED/LwABE+kQwwADy4U2ACAVgJDwIBWAoMAfcBdM/AQH6APpAIfAB7UTQ+gD6QPpA1NFRNqFSLMcF8uLBKsL/8uLCVDRCcFQgE1QUA8hQBPoCWM8WAc8WzMkiyMsBEvQA9ADLAMkgcAH5AHTIywISygfL/8nQBPpA9AQx+gAg10nCAPLixMiAGAHLBVAHzxZw+gJ3ActrgCwCqE8zIghAXjUUZWAoCyx/LP1AH+gIizxZQBs8WJfoCUAPPFslQBcwjkXKRceJQB6gToAiqAFAEoBegFLzy4sUByYBA+wBDAMhQBPoCWM8WAc8WzMntVALzO1E0PoA+kD6QNTRCtM/AQH6AFFRoAX6QPpAU13HBVRzb3BUIBNUFAPIUAT6AljPFgHPFszJIsjLARL0APQAywDJcAH5AHTIywISygfL/8nQUA/HBR6x8uLDDPoAUcqhKbYIGaFQB6AYoSaSbFXjDSXXCwHDACHCALCANDgByUmmgGKHIghBzYtCcKQLLH8s/UAf6AlAEzxZQB88WyciAEAHLBSfPFlAE+gJxActqE8zJcfsAUEITAHSOI8iAEAHLBVAGzxZQBfoCcAHLaoIQ1TJ221gFAssfyz/JcvsAklsz4kADyFAE+gJYzxYBzxbMye1UAgFIEBEA6ztRND6APpA+kDU0QXTPwEB+gAhwgDy4sL6QPQEAdDTn9EB0VFioVJYxwXy4sEmwv/y4sLIghB73ZfeWAQCyx/LPwH6AiPPFgHPFhPLn8nIgBgBywUjzxZw+gJxActqzMmAQPsAQBPIUAT6AljPFgHPFszJ7VSAAhyAINch7UTQ+gD6QPpA1NEE0x8BhA8hghAXjUUZugKCEHvdl966ErHy9NM/ATD6ADAToFAjyFAE+gJYzxYBzxbMye1UgABug9gXaiaH0AfSB9IGpow==')

WALLET_ID = 698983191
TON = 10 ** 9
OPCODES = {
    0x0f8a7ea5: 'transfer',
    0x178d4519: 'internal_transfer',
    0x7362d09c: 'transfer_notification',
    0xd53276db: 'excesses',
}


class LocalApi(BlockchainApi):

    last_mc_block = None

    def __init__(self, accounts: typing.Dict[Address, ShardAccount]):
        self.accounts = accounts

    async def raw_get_account_state(self, address, block=None, *args, **kwargs):
        return None, self.accounts.get(address)

    async def get_libraries(self, library_list):
        return {}


def get_address(state_init: StateInit) -> Address:
    return Address((0, state_init.serialize().hash))


def create_account(address: Address, state_init: StateInit, balance: int) -> ShardAccount:
    account = Account(
        addr=address,
        storage_stat=StorageInfo(StorageUsed(0, 0), StorageExtraInfo('storage_extra_none'), int(time.time()), None),
        storage=AccountStorage(0, CurrencyCollection(balance), AccountState('account_active', state_init=state_init)),
    )
    shard_account = ShardAccount(account=account, last_trans_hash=bytes(32), last_trans_lt=0)
    return ShardAccount.deserialize(shard_account.serialize().begin_parse())


def create_wallet(public_key: bytes) -> StateInit:
    data = begin_cell().store_uint(0, 32).store_uint(WALLET_ID, 32).store_bytes(public_key).store_bit(0).end_cell()
    return StateInit(code=WALLET_CODE, data=data)


def create_jetton_wallet(owner: Address, master: Address, balance: int) -> StateInit:
    data = (begin_cell()
            .store_coins(balance)
            .store_address(owner)
            .store_address(master)
            .store_ref(JETTON_WALLET_CODE)
            .end_cell())
    return StateInit(code=JETTON_WALLET_CODE, data=data)


def create_transfer(sender: Address, jetton_wallet: Address, recipient: Address, amount: int) -> MessageAny:
    body = (begin_cell()
            .store_uint(0x0f8a7ea5, 32)
            .store_uint(0, 64)
            .store_coins(amount)
            .store_address(recipient)
            .store_address(sender)
            .store_bit(0)
            .store_coins(1)
            .store_bit(0)
            .end_cell())
    info = InternalMsgInfo(
        ihr_disabled=True, bounce=True, bounced=False, src=None, dest=jetton_wallet,
        value=CurrencyCollection(TON // 10), ihr_fee=0, fwd_fee=0, created_lt=0, created_at=0,
    )
    order = (begin_cell()
             .store_uint(WALLET_ID, 32)
             .store_uint(int(time.time()) + 60, 32)
             .store_uint(0, 32)
             .store_uint(0, 8)
             .store_uint(3, 8)
             .store_ref(MessageAny(info=info, init=None, body=body).serialize())
             .end_cell())
    signature = bytes(64)
    return MessageAny(
        info=ExternalMsgInfo(src=None, dest=sender, import_fee=0),
        init=None,
        body=begin_cell().store_bytes(signature).store_cell(order).end_cell(),
    )


def show(trace: TraceResult, names: typing.Dict[Address, str], depth: int = 0) -> None:
    if trace['error'] is not None:
        print('  ' * depth + trace['error']['message'])
        return
    transaction = trace['transaction']
    message = transaction.in_msg
    compute = transaction.description.compute_ph
    body = message.body.begin_parse()
    opcode = body.load_uint(32) if message.is_internal and len(body.bits) >= 32 else None
    status = 'skipped' if compute.type_ == 'skipped' else f'exit code {compute.exit_code}'
    print('  ' * depth + f"{names[message.info.dest]}: {OPCODES.get(opcode, 'external')}, {status}")
    for child in trace['children']:
        show(child, names, depth + 1)


async def main():
    master = Address((0, bytes.fromhex('11' * 32)))
    alice = create_wallet(bytes.fromhex('22' * 32))
    bob = create_wallet(bytes.fromhex('33' * 32))
    alice_address, bob_address = get_address(alice), get_address(bob)
    alice_jettons = get_address(create_jetton_wallet(alice_address, master, 0))
    bob_jettons = get_address(create_jetton_wallet(bob_address, master, 0))

    api = LocalApi({
        alice_address: create_account(alice_address, alice, TON),
        bob_address: create_account(bob_address, bob, TON),
        alice_jettons: create_account(alice_jettons, create_jetton_wallet(alice_address, master, 100), TON // 20),
    })

    transaction_emulator = TransactionEmulator()
    transaction_emulator.set_ignore_chksig(True)
    trace_emulator = TraceEmulator(api, transaction_emulator)

    trace = await trace_emulator.emulate(create_transfer(alice_address, alice_jettons, bob_address, 30))
    show(trace, {
        alice_address: 'alice',
        bob_address: 'bob',
        alice_jettons: "alice's jetton wallet",
        bob_jettons: "bob's jetton wallet",
    })

    for name, address in (('alice', alice_jettons), ('bob', bob_jettons)):
        data = trace_emulator.current_states[address].account.storage.state.state_init.data
        print(f'{name} has {data.begin_parse().load_coins()} jettons')


if __name__ == '__main__':
    asyncio.run(main())
