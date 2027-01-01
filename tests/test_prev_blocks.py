import asyncio
import base64
import json
from pathlib import Path

import pytest
from pytoniq_core import (
    Address, BlockIdExt, Cell, CurrencyCollection, InternalMsgInfo, MessageAny, StateInit, begin_cell
)

from pytvm.transaction_emulator import (
    BlockchainApi, TraceEmulator, TransactionEmulator, get_prev_blocks_info, serialize_prev_blocks_info
)
from pytvm.tvm_emulator import TvmEmulator

FIXTURE = json.loads((Path(__file__).parent / 'data' / 'prev_blocks.json').read_text())


def make_block(seqno: int) -> BlockIdExt:
    return BlockIdExt(-1, None, seqno, b'\xaa' * 32, b'\xbb' * 32)


def to_list(block: BlockIdExt) -> list:
    return [-1, 2 ** 63, block.seqno, int('aa' * 32, 16), int('bb' * 32, 16)]


def read_prev_blocks_info(prev_blocks_info: Cell) -> list:
    # DROP; PREVMCBLOCKS; PREVKEYBLOCK; PREVMCBLOCKS_100
    code = begin_cell().store_bytes(bytes.fromhex('30f83400f83401f83402')).end_cell()
    emulator = TvmEmulator(code, Cell.empty())
    assert emulator.set_prev_blocks_info(prev_blocks_info)
    last, key, last_100 = emulator.run_get_method(0, [])['stack']
    return [[block.list for block in last.list], key.list, [block.list for block in last_100.list]]


def test_serialize_prev_blocks_info():
    last = [make_block(1234 - i) for i in range(16)]
    key = make_block(1000)
    last_100 = [make_block(1200 - 100 * i) for i in range(13)]

    assert read_prev_blocks_info(serialize_prev_blocks_info(last, key, last_100)) == [
        [to_list(block) for block in last], to_list(key), [to_list(block) for block in last_100]
    ]


class LiteClient:
    async def liteserver_request(self, method, data):
        assert method == 'getConfigParams'
        return {name: base64.b64decode(FIXTURE[name]) for name in ('state_proof', 'config_proof')}


class LiteBalancer:
    async def execute_method(self, method, *args):
        return await getattr(LiteClient(), method)(*args)


@pytest.mark.parametrize('api', [LiteClient(), LiteBalancer()])
def test_get_prev_blocks_info(api):
    block = BlockIdExt.from_dict(FIXTURE['block'])

    last, key, last_100 = read_prev_blocks_info(asyncio.run(get_prev_blocks_info(api, block)))

    assert last[0][2:] == [115628943, int(FIXTURE['block']['root_hash'], 16), int(FIXTURE['block']['file_hash'], 16)]
    assert [item[2] for item in last] == list(range(115628943, 115628927, -1))
    assert key == [
        -1, 2 ** 63, 115553609,
        0x26059a941a39e4ddec36c1200fa904c93c7a9839e73f2d697c96d77bc426720a,
        0xcc9878d89e6dc01f120afeb2630a6497e1631982daacb42f56e1615da9828f49
    ]
    assert [item[2] for item in last_100] == list(range(115628900, 115627300, -100))


def test_trace_emulator_loads_prev_blocks_once():
    requested = []

    class Api(BlockchainApi):
        last_mc_block = make_block(1234)

        async def raw_get_account_state(self, address, block=None, *args, **kwargs):
            return None, None

        async def get_libraries(self, library_list):
            return {}

        async def get_prev_blocks_info(self, block):
            requested.append(block)
            return serialize_prev_blocks_info([block], make_block(1000), [make_block(1200)])

    # PREVMCBLOCKS; FIRST; THIRD; THROWANY
    code = begin_cell().store_bytes(bytes.fromhex('f834006f106f12f2f0')).end_cell()
    init = StateInit(code=code, data=Cell.empty())
    address = Address((0, init.serialize().hash))
    info = InternalMsgInfo(True, False, False, address, address, CurrencyCollection(10 ** 9), 0, 0, 0, 0)
    message = MessageAny(info=info, init=init, body=Cell.empty())
    trace = TraceEmulator(Api(), TransactionEmulator())

    async def emulate():
        return [await trace.emulate(message) for _ in range(2)]

    for result in asyncio.run(emulate()):
        assert result['transaction'].description.compute_ph.exit_code == 1234
    assert requested == [make_block(1234)]
