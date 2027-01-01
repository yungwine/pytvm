import functools
import typing

from pytoniq_core import Block, BlockIdExt, Cell, ShardStateUnsplit
from pytoniq_core.proof.check_proof import check_block_header_proof, check_proof
from pytoniq_core.tlb.block import ExtBlkRef
from pytoniq_core.tlb.vm_stack import VmStackValue, VmTuple


NEED_PREV_BLOCKS = 0x80
ONLY_LISTED_PARAMS = 0x10000


def serialize_prev_blocks_info(
        last_mc_blocks: typing.List[BlockIdExt],
        prev_key_block: BlockIdExt,
        last_mc_blocks_100: typing.List[BlockIdExt] = None
) -> Cell:
    """
    :param last_mc_blocks: 16 last masterchain blocks, newest first
    :param prev_key_block: last key block
    :param last_mc_blocks_100: 16 last masterchain blocks with seqno divisible by 100, newest first, exists since TVM 9
    :return: cell for set_prev_blocks_info
    """
    def to_tuple(block: BlockIdExt) -> VmTuple:
        return VmTuple([
            block.workchain,
            block.shard % 2 ** 64,
            block.seqno,
            int.from_bytes(block.root_hash, 'big'),
            int.from_bytes(block.file_hash, 'big')
        ])

    info = VmTuple([VmTuple([to_tuple(block) for block in last_mc_blocks]), to_tuple(prev_key_block)])
    if last_mc_blocks_100 is not None:
        info.append(VmTuple([to_tuple(block) for block in last_mc_blocks_100]))
    return VmStackValue.serialize(info)


def parse_prev_blocks_info(block: BlockIdExt, state_proof: bytes, config_proof: bytes) -> Cell:
    block_cell = Cell.one_from_boc(state_proof)[0]
    state_hash = check_block_header_proof(block_cell, block.root_hash, True)
    is_key_block = Block.deserialize(block_cell.begin_parse()).info.key_block
    state_cell = Cell.one_from_boc(config_proof)
    check_proof(state_cell, state_hash)
    extra = ShardStateUnsplit.deserialize(state_cell[0].begin_parse()).custom

    def to_block_id(ref: ExtBlkRef) -> BlockIdExt:
        return BlockIdExt(block.workchain, block.shard, ref.seqno, ref.root_hash, ref.file_hash)

    def get_block(seqno: int) -> BlockIdExt:
        return block if seqno == block.seqno else to_block_id(extra.prev_blocks[0][seqno].blk_ref)

    last_mc_blocks = [get_block(seqno) for seqno in range(block.seqno, max(block.seqno - 16, -1), -1)]
    prev_key_block = block if is_key_block else to_block_id(extra.last_key_block)
    last_mc_blocks_100 = None
    tvm_version = extra.config.config[8].skip_bits(8).load_uint(32)
    if tvm_version >= 9:
        last_seqno = block.seqno // 100 * 100
        last_mc_blocks_100 = [get_block(seqno) for seqno in range(last_seqno, max(last_seqno - 1600, -1), -100)]
    return serialize_prev_blocks_info(last_mc_blocks, prev_key_block, last_mc_blocks_100)


async def get_prev_blocks_info(api, block: BlockIdExt) -> typing.Optional[Cell]:
    """
    :param api: BlockchainApi or pytoniq's LiteBalancer or LiteClient
    :param block: masterchain block
    :return: cell for set_prev_blocks_info or None if the api can't provide it
    """
    if hasattr(api, 'get_prev_blocks_info'):
        return await api.get_prev_blocks_info(block)
    if hasattr(api, 'liteserver_request'):
        request = api.liteserver_request
    elif hasattr(api, 'execute_method'):
        request = functools.partial(api.execute_method, 'liteserver_request')
    else:
        return None
    result = await request('getConfigParams', {
        'mode': NEED_PREV_BLOCKS | ONLY_LISTED_PARAMS,
        'id': block.to_dict(),
        'param_list': []
    })
    return parse_prev_blocks_info(block, result['state_proof'], result['config_proof'])
