import sys

from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware

GETH_URL = "http://localhost:8545"


def connect():
    w3 = Web3(Web3.HTTPProvider(GETH_URL))
    w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
    if not w3.is_connected():
        print("ERROR: Cannot connect to Geth node.")
        print("Make sure the node is running: bash setup_geth.sh")
        sys.exit(1)
    return w3


def cmd_accounts(w3):
    accounts = w3.eth.accounts
    if not accounts:
        print("No accounts found. Create one with: geth --datadir ./geth-data account new")
        return
    print(f"Accounts found: {len(accounts)}\n")
    for i, addr in enumerate(accounts):
        balance_wei = w3.eth.get_balance(addr)
        balance_eth = w3.from_wei(balance_wei, "ether")
        print(f"  [{i}] {addr}")
        print(f"      Balance: {balance_eth} ETH ({balance_wei} Wei)")
        print()


def cmd_balance(w3, address):
    address = w3.to_checksum_address(address)
    balance_wei = w3.eth.get_balance(address)
    balance_eth = w3.from_wei(balance_wei, "ether")
    print(f"Address:       {address}")
    print(f"Balance (Wei): {balance_wei}")
    print(f"Balance (ETH): {balance_eth}")


def cmd_send(w3, from_addr, to_addr, amount_eth, password):
    from_addr = w3.to_checksum_address(from_addr)
    to_addr = w3.to_checksum_address(to_addr)
    amount_wei = w3.to_wei(float(amount_eth), "ether")

    print(f"Sending {amount_eth} ETH")
    print(f"  From: {from_addr}")
    print(f"  To:   {to_addr}")
    print()

    try:
        w3.geth.personal.unlock_account(from_addr, password, 0)
        print("  Account unlocked")
    except Exception as e:
        print(f"ERROR unlocking account: {e}")
        sys.exit(1)

    tx = {
        "from": from_addr,
        "to": to_addr,
        "value": amount_wei,
        "gas": 21000,
    }

    try:
        tx_hash = w3.eth.send_transaction(tx)
        print(f"  Tx hash: {tx_hash.hex()}")
    except Exception as e:
        print(f"ERROR sending transaction: {e}")
        sys.exit(1)

    print("  Waiting for confirmation...")
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    status = "success" if receipt.status == 1 else "failed"
    print(f"  Status:   {status}")
    print(f"  Block:    {receipt.blockNumber}")
    print(f"  Gas used: {receipt.gasUsed}")


def cmd_tx(w3, tx_hash):
    tx = w3.eth.get_transaction(tx_hash)
    if tx is None:
        print(f"Transaction {tx_hash} not found")
        return

    print(f"=== Transaction {tx_hash} ===")
    print(f"  From:      {tx['from']}")
    print(f"  To:        {tx['to']}")
    print(f"  Value:     {w3.from_wei(tx['value'], 'ether')} ETH")
    print(f"  Gas limit: {tx['gas']}")
    print(f"  Gas price: {w3.from_wei(tx['gasPrice'], 'gwei')} Gwei")
    print(f"  Nonce:     {tx['nonce']}")
    print(f"  Block:     {tx['blockNumber']}")

    receipt = w3.eth.get_transaction_receipt(tx_hash)
    if receipt:
        status = "success" if receipt.status == 1 else "failed"
        print(f"  Status:    {status}")
        print(f"  Gas used:  {receipt.gasUsed}")


def cmd_block(w3, block_id="latest"):
    if block_id != "latest":
        block_id = int(block_id)

    block = w3.eth.get_block(block_id)

    print(f"=== Block #{block['number']} ===")
    print(f"  Hash:         {block['hash'].hex()}")
    print(f"  Parent hash:  {block['parentHash'].hex()}")
    print(f"  Miner:        {block['miner']}")
    print(f"  Gas limit:    {block['gasLimit']}")
    print(f"  Gas used:     {block['gasUsed']}")
    print(f"  Transactions: {len(block['transactions'])}")
    print(f"  Timestamp:    {block['timestamp']}")

    if block["transactions"]:
        print(f"\n  Transactions:")
        for tx_hash in block["transactions"]:
            print(f"    - {tx_hash.hex()}")


def cmd_newaccount(w3, password):
    address = w3.geth.personal.new_account(password)
    print(f"New account created: {address}")
    print(f"Password: {password}")
    print("WARNING: Save your password — without it the account cannot be unlocked!")


def cmd_unlock(w3, address, password, duration=300):
    address = w3.to_checksum_address(address)
    try:
        w3.geth.personal.unlock_account(address, password, duration)
        print(f"Account {address} unlocked for {duration} seconds")
    except Exception as e:
        print(f"ERROR: {e}")


def cmd_mine(w3, action):
    if action == "start":
        w3.geth.miner.start(1)
        print("Mining started")
    elif action == "stop":
        w3.geth.miner.stop()
        print("Mining stopped")
    else:
        print("Usage: python geth_interact.py mine <start|stop>")


def print_usage():
    print("Usage: python geth_interact.py <command> [args]")
    print()
    print("Commands:")
    print("  accounts                              — list accounts and balances")
    print("  balance <address>                     — get account balance")
    print("  send <from> <to> <amount_ETH> <pass>  — send ETH")
    print("  tx <tx_hash>                          — show transaction details")
    print("  block [number]                        — show block info")
    print("  newaccount <password>                 — create a new account")
    print("  unlock <address> <password>           — unlock an account")
    print("  mine <start|stop>                     — control mining")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    command = sys.argv[1].lower()

    w3 = connect()
    print(f"Connected to Geth (chainId: {w3.eth.chain_id})\n")

    if command == "accounts":
        cmd_accounts(w3)

    elif command == "balance":
        if len(sys.argv) != 3:
            print("Usage: python geth_interact.py balance <address>")
            sys.exit(1)
        cmd_balance(w3, sys.argv[2])

    elif command == "send":
        if len(sys.argv) != 6:
            print("Usage: python geth_interact.py send <from> <to> <amount_ETH> <password>")
            sys.exit(1)
        cmd_send(w3, sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])

    elif command == "tx":
        if len(sys.argv) != 3:
            print("Usage: python geth_interact.py tx <tx_hash>")
            sys.exit(1)
        cmd_tx(w3, sys.argv[2])

    elif command == "block":
        block_id = sys.argv[2] if len(sys.argv) > 2 else "latest"
        cmd_block(w3, block_id)

    elif command == "newaccount":
        if len(sys.argv) != 3:
            print("Usage: python geth_interact.py newaccount <password>")
            sys.exit(1)
        cmd_newaccount(w3, sys.argv[2])

    elif command == "unlock":
        if len(sys.argv) != 4:
            print("Usage: python geth_interact.py unlock <address> <password>")
            sys.exit(1)
        cmd_unlock(w3, sys.argv[2], sys.argv[3])

    elif command == "mine":
        if len(sys.argv) != 3:
            print("Usage: python geth_interact.py mine <start|stop>")
            sys.exit(1)
        cmd_mine(w3, sys.argv[2])

    else:
        print(f"Unknown command: {command}")
        print()
        print_usage()
        sys.exit(1)
