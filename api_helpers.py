"""IQLabs API helper scripts — called by the web server."""
import asyncio
import json
import sys
import os
import time

from iqlabs import writer, reader
from solana.rpc.async_api import AsyncClient
from solders.keypair import Keypair
from solders.signature import Signature
from solders.pubkey import Pubkey

KEYPAIR_PATH = os.environ.get("KEYPAIR_PATH", "/root/clawd/jarvis-wallet.json")
RPC_URL = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
DB_ROOT = "iq-onchain-app"

def get_signer():
    with open(KEYPAIR_PATH) as f:
        return Keypair.from_bytes(bytes(json.load(f)))

async def store_note(title, content):
    signer = get_signer()
    connection = AsyncClient(RPC_URL)
    try:
        note = json.dumps({
            "title": title, "content": content,
            "timestamp": int(time.time()),
            "author": str(signer.pubkey()),
            "app": "iq-onchain-app"
        })
        sig = await writer.code_in(connection, signer, [note], filename=f"note-{int(time.time())}.json")
        return {"signature": sig, "type": "note"}
    finally:
        await connection.close()

async def read_note(tx_sig):
    # IQLabs SDK has bugs with str->Signature and RPC URL detection
    # Bypass SDK read and fetch tx data directly
    from iqlabs.sdk.utils.connection_helper import set_rpc_url
    set_rpc_url(RPC_URL)
    connection = AsyncClient(RPC_URL)
    try:
        resp = await connection.get_transaction(
            Signature.from_string(tx_sig),
            encoding="json",
            max_supported_transaction_version=0
        )
        if not resp.value:
            return {"error": "Transaction not found"}
        
        # Extract memo/instruction data from the transaction
        tx_data = resp.value
        meta = tx_data.transaction.meta
        
        # Try to get log messages which often contain the inscribed data
        logs = meta.log_messages if meta else []
        
        # Try to extract data from instructions
        msg = tx_data.transaction.transaction.message
        instructions = msg.instructions
        
        # Look for memo program data or instruction data
        result_data = None
        for ix in instructions:
            try:
                data = ix.data
                if data:
                    import base64
                    decoded = base64.b64decode(data).decode('utf-8', errors='ignore')
                    if decoded and ('{' in decoded or decoded.strip()):
                        result_data = decoded
                        break
            except:
                continue
        
        # Detect IQLabs program
        is_iqlabs = any("iQLabs" in str(l) for l in (logs or []))
        instruction_type = None
        for l in (logs or []):
            if "Instruction:" in str(l):
                instruction_type = str(l).split("Instruction:")[1].strip()
                break
        
        return {
            "data": result_data,
            "metadata": {
                "program": "IQLabs" if is_iqlabs else "Unknown",
                "instruction": instruction_type,
                "logs": [str(l) for l in (logs or [])],
            },
            "signature": tx_sig,
            "explorer_url": f"https://solscan.io/tx/{tx_sig}"
        }
    finally:
        await connection.close()

async def write_to_table(table_name, row_data):
    signer = get_signer()
    connection = AsyncClient(RPC_URL)
    try:
        sig = await writer.write_row(connection, signer, DB_ROOT, table_name, json.dumps(row_data))
        return {"signature": sig, "table": table_name}
    finally:
        await connection.close()

async def read_table(table_name):
    signer = get_signer()
    rows = await reader.read_table_rows(DB_ROOT, table_name, str(signer.pubkey()))
    return rows

async def list_tables():
    signer = get_signer()
    tables = await reader.get_tablelist_from_root(DB_ROOT, str(signer.pubkey()))
    return tables

async def list_files(pubkey_str=None):
    """List files from on-chain inventory by reading CodeIn transactions."""
    from iqlabs.sdk.utils.connection_helper import set_rpc_url
    set_rpc_url(RPC_URL)
    pk = Pubkey.from_string(pubkey_str) if pubkey_str else get_signer().pubkey()
    try:
        txs = await reader.fetch_account_transactions(pk, limit=50)
        conn = AsyncClient(RPC_URL)
        files = []
        for t in txs:
            sig_str = str(t.signature)
            if t.err:
                continue
            try:
                resp = await conn.get_transaction(
                    Signature.from_string(sig_str),
                    encoding="base64", max_supported_transaction_version=0
                )
                if not resp.value:
                    continue
                meta = resp.value.transaction.meta
                logs = [str(l) for l in (meta.log_messages or [])]
                if not any("UserInventoryCodeIn" in l for l in logs):
                    continue
                msg = resp.value.transaction.transaction.message
                for ix in msg.instructions:
                    data = bytes(ix.data)
                    if len(data) < 50:
                        continue
                    slen = int.from_bytes(data[12:16], 'little')
                    if slen < 1 or slen > 5000 or 16 + slen > len(data):
                        continue
                    payload = data[16:16+slen].decode('utf-8')
                    obj = json.loads(payload)
                    files.append({
                        "filename": obj.get("filename", "unknown"),
                        "filetype": obj.get("filetype", ""),
                        "signature": sig_str,
                        "tx": sig_str,
                        "block_time": t.block_time if hasattr(t, 'block_time') else None
                    })
                    break
            except:
                continue
        await conn.close()
        return files
    except Exception as e:
        return []

async def upload_file(filename, data_b64, filetype=""):
    """Upload a file on-chain via code_in."""
    import base64
    signer = get_signer()
    connection = AsyncClient(RPC_URL)
    try:
        file_data = base64.b64decode(data_b64).decode('utf-8', errors='replace')
        sig = await writer.code_in(
            connection, signer, [file_data],
            filename=filename, filetype=filetype or ""
        )
        return {"signature": sig, "filename": filename}
    finally:
        await connection.close()

async def read_profile(pubkey_str=None):
    """Read user state as profile."""
    from iqlabs.sdk.utils.connection_helper import set_rpc_url
    set_rpc_url(RPC_URL)
    pk_str = pubkey_str or str(get_signer().pubkey())
    try:
        state = await reader.read_user_state(pk_str)
        return state or {"name": "", "bio": "", "pubkey": pk_str}
    except Exception:
        return {"name": "", "bio": "", "pubkey": pk_str}

async def save_profile(name, bio):
    """Save profile as a note with special type."""
    signer = get_signer()
    connection = AsyncClient(RPC_URL)
    try:
        profile = json.dumps({
            "type": "profile",
            "name": name,
            "bio": bio,
            "timestamp": int(time.time()),
            "author": str(signer.pubkey()),
            "app": "iq-onchain-app"
        })
        sig = await writer.code_in(
            connection, signer, [profile],
            filename=f"profile-{int(time.time())}.json"
        )
        return {"signature": sig, "name": name, "bio": bio}
    finally:
        await connection.close()

async def list_connections(pubkey_str=None):
    """List all connections for the wallet."""
    from iqlabs.sdk.utils.connection_helper import set_rpc_url
    set_rpc_url(RPC_URL)
    pk_str = pubkey_str or str(get_signer().pubkey())
    try:
        connections = await reader.fetch_user_connections(pk_str)
        return connections or []
    except Exception as e:
        return []

async def check_connection(target_pubkey, pubkey_str=None):
    """Check connection status with a target."""
    from iqlabs.sdk.utils.connection_helper import set_rpc_url
    set_rpc_url(RPC_URL)
    pk_str = pubkey_str or str(get_signer().pubkey())
    try:
        result = await reader.read_connection(DB_ROOT, pk_str, target_pubkey)
        return result or {"status": "none"}
    except Exception:
        return {"status": "none"}

async def request_friend(target_pubkey):
    """Send a friend/connection request."""
    signer = get_signer()
    connection = AsyncClient(RPC_URL)
    try:
        sig = await writer.request_connection(
            connection, signer, DB_ROOT,
            str(signer.pubkey()), target_pubkey,
            "default", ["msg"], "id", []
        )
        return {"signature": sig, "target": target_pubkey}
    finally:
        await connection.close()

async def send_message(target_pubkey, text):
    """Send a message to a connected wallet."""
    from iqlabs.sdk.utils.seed import derive_dm_seed
    signer = get_signer()
    connection = AsyncClient(RPC_URL)
    try:
        seed = derive_dm_seed(str(signer.pubkey()), target_pubkey)
        row = json.dumps({
            "msg": text,
            "from": str(signer.pubkey()),
            "to": target_pubkey,
            "timestamp": int(time.time())
        })
        sig = await writer.write_connection_row(connection, signer, DB_ROOT, seed, row)
        return {"signature": sig, "message": text}
    finally:
        await connection.close()

async def read_messages(target_pubkey):
    """Read messages with a connected wallet."""
    from iqlabs.sdk.utils.connection_helper import set_rpc_url
    set_rpc_url(RPC_URL)
    # For now return empty — reading DMs requires the connection seed
    return []

if __name__ == "__main__":
    cmd = sys.argv[1]
    
    if cmd == "store_note":
        result = asyncio.run(store_note(sys.argv[2], sys.argv[3]))
        print(json.dumps(result))
    
    elif cmd == "read_note":
        result = asyncio.run(read_note(sys.argv[2]))
        print(json.dumps(result, default=str))
    
    elif cmd == "write_row":
        table = sys.argv[2]
        row = json.loads(sys.argv[3])
        result = asyncio.run(write_to_table(table, row))
        print(json.dumps(result))
    
    elif cmd == "read_table":
        result = asyncio.run(read_table(sys.argv[2]))
        print(json.dumps(result, default=str))
    
    elif cmd == "list_tables":
        result = asyncio.run(list_tables())
        print(json.dumps(result, default=str))
    
    elif cmd == "list_files":
        pk = sys.argv[2] if len(sys.argv) > 2 else None
        result = asyncio.run(list_files(pk))
        print(json.dumps(result, default=str))
    
    elif cmd == "upload_file":
        result = asyncio.run(upload_file(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else ""))
        print(json.dumps(result))
    
    elif cmd == "read_profile":
        pk = sys.argv[2] if len(sys.argv) > 2 else None
        result = asyncio.run(read_profile(pk))
        print(json.dumps(result, default=str))
    
    elif cmd == "save_profile":
        result = asyncio.run(save_profile(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""))
        print(json.dumps(result))
    
    elif cmd == "list_connections":
        pk = sys.argv[2] if len(sys.argv) > 2 else None
        result = asyncio.run(list_connections(pk))
        print(json.dumps(result, default=str))
    
    elif cmd == "check_connection":
        pk = sys.argv[3] if len(sys.argv) > 3 else None
        result = asyncio.run(check_connection(sys.argv[2], pk))
        print(json.dumps(result, default=str))
    
    elif cmd == "request_friend":
        result = asyncio.run(request_friend(sys.argv[2]))
        print(json.dumps(result))
    
    elif cmd == "send_message":
        result = asyncio.run(send_message(sys.argv[2], sys.argv[3]))
        print(json.dumps(result))
    
    elif cmd == "read_messages":
        result = asyncio.run(read_messages(sys.argv[2]))
        print(json.dumps(result, default=str))
    
    else:
        print(json.dumps({"error": f"Unknown command: {cmd}"}))
