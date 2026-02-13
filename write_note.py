"""Lightweight script to write a single note via IQLabs. Called by Bun server."""
import asyncio
import json
import sys
import os
import time

from iqlabs import writer
from solana.rpc.async_api import AsyncClient
from solders.keypair import Keypair

KEYPAIR_PATH = os.environ.get("KEYPAIR_PATH", "/root/clawd/jarvis-wallet.json")
RPC_URL = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")

async def main():
    title = sys.argv[1]
    content = sys.argv[2]
    
    with open(KEYPAIR_PATH) as f:
        signer = Keypair.from_bytes(bytes(json.load(f)))
    
    connection = AsyncClient(RPC_URL)
    try:
        note_data = json.dumps({
            "title": title,
            "content": content,
            "timestamp": int(time.time()),
            "author": str(signer.pubkey()),
            "app": "iqlabs-notes-mvp"
        })
        
        signature = await writer.code_in(
            connection, signer, [note_data],
            filename=f"note-{int(time.time())}.json"
        )
        print(json.dumps({"signature": signature}))
    finally:
        await connection.close()

asyncio.run(main())
