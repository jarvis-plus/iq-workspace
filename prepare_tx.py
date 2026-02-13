"""Build unsigned IQLabs transactions for client-side signing."""
import asyncio
import json
import sys
import os
import base64

from solana.rpc.async_api import AsyncClient
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.message import Message
from solders.transaction import Transaction

from iqlabs.contract.constants import DEFAULT_ANCHOR_PROGRAM_ID
from iqlabs.contract.instructions import create_instruction_builder
from iqlabs.contract.pda import (
    get_user_pda, get_code_account_pda, get_user_inventory_pda
)
from iqlabs.sdk.utils.writer_utils import (
    ensure_user_initialized, user_initialize_instruction,
    get_cached_account_exists, refresh_account_exists
)
from iqlabs.sdk.writer.code_in import prepare_code_in
from iqlabs.contract import user_inventory_code_in_instruction

RPC_URL = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
PROGRAM_ID = Pubkey.from_string(str(DEFAULT_ANCHOR_PROGRAM_ID))
SYSTEM_PROGRAM_ID = Pubkey.from_string("11111111111111111111111111111111")


class DummyWalletSigner:
    """A signer that has the user's pubkey but can't actually sign.
    Used to build transactions that the frontend wallet will sign."""
    def __init__(self, pubkey: Pubkey):
        self._pubkey = pubkey
    
    @property
    def public_key(self) -> Pubkey:
        return self._pubkey
    
    async def sign_transaction(self, tx):
        raise NotImplementedError("Frontend wallet should sign this")
    
    async def sign_all_transactions(self, txs):
        raise NotImplementedError("Frontend wallet should sign this")


async def build_note_tx(user_pubkey_str: str, title: str, content: str):
    """Build an unsigned note inscription transaction for client signing.
    
    We manually construct the instructions instead of using prepare_code_in,
    because prepare_code_in tries to send intermediate txs with the signer.
    """
    import time
    
    user_pubkey = Pubkey.from_string(user_pubkey_str)
    connection = AsyncClient(RPC_URL)
    
    try:
        builder = create_instruction_builder(PROGRAM_ID)
        user_state = get_user_pda(user_pubkey, PROGRAM_ID)
        code_account = get_code_account_pda(user_pubkey, PROGRAM_ID)
        user_inventory = get_user_inventory_pda(user_pubkey, PROGRAM_ID)
        
        # Check if user needs initialization
        needs_init = not await refresh_account_exists(connection, user_inventory)
        
        instructions = []
        
        if needs_init:
            from iqlabs.sdk.utils.writer_utils import user_initialize_instruction
            init_ix = user_initialize_instruction(builder, {
                "user": user_pubkey,
                "code_account": code_account,
                "user_state": user_state,
                "user_inventory": user_inventory,
                "system_program": SYSTEM_PROGRAM_ID,
            })
            instructions.append(init_ix)
        
        # Build note data
        note_data = json.dumps({
            "title": title, "content": content,
            "timestamp": int(time.time()),
            "author": user_pubkey_str,
            "app": "iq-onchain-app"
        })
        
        # Build metadata inline (for single-chunk notes)
        from iqlabs.sdk.utils.writer_utils import read_magic_bytes
        magic = read_magic_bytes(note_data)
        
        # Get sequence number for filename
        seq = 0
        info = await connection.get_account_info(user_state)
        if info.value:
            from iqlabs.sdk.writer.code_in import decode_user_state
            decoded = decode_user_state(bytes(info.value.data))
            if decoded:
                seq = int(decoded["total_session_files"])
        
        filename = f"note-{int(time.time())}.json"
        base_metadata = {
            "filetype": magic["mime"] or "application/json",
            "method": 0,
            "filename": filename,
            "total_chunks": 1,
        }
        inline_metadata = json.dumps({**base_metadata, "data": note_data})
        
        # Build the code_in instruction directly
        from iqlabs.sdk.writer.code_in import (
            DEFAULT_WRITE_FEE_RECEIVER, DEFAULT_IQ_MINT,
        )
        from iqlabs.sdk.utils.ata import resolve_associated_token_account
        
        fee_receiver = Pubkey.from_string(DEFAULT_WRITE_FEE_RECEIVER)
        iq_ata = await resolve_associated_token_account(
            connection, user_pubkey, Pubkey.from_string(DEFAULT_IQ_MINT), 
            require_exists=False
        )
        
        db_ix = user_inventory_code_in_instruction(
            builder,
            {
                "user": user_pubkey,
                "user_inventory": user_inventory,
                "system_program": SYSTEM_PROGRAM_ID,
                "receiver": fee_receiver,
                "session": None,
                "iq_ata": iq_ata,
            },
            {
                "on_chain_path": "",
                "metadata": inline_metadata,
                "session": None,
            },
        )
        instructions.append(db_ix)
        
        # Build the transaction message with user as fee payer
        blockhash_resp = await connection.get_latest_blockhash()
        blockhash = blockhash_resp.value.blockhash
        
        msg = Message.new_with_blockhash(instructions, user_pubkey, blockhash)
        msg_bytes = bytes(msg)
        
        return {
            "transaction": base64.b64encode(msg_bytes).decode(),
            "blockhash": str(blockhash),
            "needs_init": needs_init,
            "message": "Sign this transaction with your wallet"
        }
        
    finally:
        await connection.close()


async def submit_signed_tx(signed_tx_base64: str):
    """Submit a signed transaction."""
    connection = AsyncClient(RPC_URL)
    try:
        tx_bytes = base64.b64decode(signed_tx_base64)
        result = await connection.send_raw_transaction(tx_bytes)
        sig = result.value
        await connection.confirm_transaction(sig)
        return {"signature": str(sig)}
    except Exception as e:
        msg = str(e)
        if "insufficient lamports" in msg:
            import re
            m = re.search(r'insufficient lamports (\d+), need (\d+)', msg)
            if m:
                have = int(m.group(1)) / 1e9
                need = int(m.group(2)) / 1e9
                return {"error": f"Insufficient SOL. You have ~{have:.4f} SOL but need ~{need:.4f} SOL. Please add at least {need - have:.4f} SOL to your wallet."}
            return {"error": "Insufficient SOL to complete the transaction. Please fund your wallet."}
        if "Blockhash not found" in msg or "blockhash" in msg.lower():
            return {"error": "Transaction expired. Please try again."}
        if "already been processed" in msg:
            return {"error": "Transaction already processed."}
        return {"error": msg}
    finally:
        await connection.close()


if __name__ == "__main__":
    cmd = sys.argv[1]
    
    if cmd == "prepare_note":
        pubkey = sys.argv[2]
        title = sys.argv[3]
        content = sys.argv[4]
        result = asyncio.run(build_note_tx(pubkey, title, content))
        print(json.dumps(result))
    
    elif cmd == "submit":
        signed_tx = sys.argv[2]
        result = asyncio.run(submit_signed_tx(signed_tx))
        print(json.dumps(result))
    
    else:
        print(json.dumps({"error": f"Unknown command: {cmd}"}))
