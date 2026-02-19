#!/bin/bash
set -e

# --- Config ---
DATADIR="./geth-data"
GENESIS="./genesis.json"
PASSWORD_FILE="$DATADIR/password.txt"
NETWORK_ID=12345

# --- Check geth is installed ---
if ! command -v geth &> /dev/null; then
    echo "ERROR: geth is not installed."
    echo "Install: sudo add-apt-repository -y ppa:ethereum/ethereum && sudo apt-get update && sudo apt-get install -y geth"
    exit 1
fi

echo "Geth: $(geth version | head -1)"

# --- Prepare data directory ---
if [ -d "$DATADIR" ]; then
    echo "WARNING: $DATADIR already exists."
    read -p "Delete and recreate? (y/n): " confirm
    if [ "$confirm" = "y" ]; then
        rm -rf "$DATADIR"
    else
        echo "Cancelled."
        exit 0
    fi
fi

mkdir -p "$DATADIR"

# --- Write password file used for keystore encryption ---
echo "testpassword" > "$PASSWORD_FILE"

# --- Create sealer account (authorized to sign blocks) ---
SEALER_OUTPUT=$(geth --datadir "$DATADIR" account new --password "$PASSWORD_FILE" 2>&1)
SEALER_ADDRESS=$(echo "$SEALER_OUTPUT" | grep -oP '0x[0-9a-fA-F]{40}')

if [ -z "$SEALER_ADDRESS" ]; then
    echo "ERROR: Failed to create sealer account."
    echo "$SEALER_OUTPUT"
    exit 1
fi

echo "Sealer:    $SEALER_ADDRESS"

# --- Create recipient account (for test transactions) ---
RECIPIENT_OUTPUT=$(geth --datadir "$DATADIR" account new --password "$PASSWORD_FILE" 2>&1)
RECIPIENT_ADDRESS=$(echo "$RECIPIENT_OUTPUT" | grep -oP '0x[0-9a-fA-F]{40}')

echo "Recipient: $RECIPIENT_ADDRESS"

# --- Build Clique extradata: 32 bytes vanity + sealer address + 65 bytes seal ---
SEALER_ADDR_NOPFX="${SEALER_ADDRESS#0x}"
EXTRADATA="0x$(printf '0%.0s' {1..64})${SEALER_ADDR_NOPFX}$(printf '0%.0s' {1..130})"

# --- Generate genesis.json with sealer in extradata and pre-funded alloc ---
python3 -c "
import json

genesis = {
    'config': {
        'chainId': $NETWORK_ID,
        'homesteadBlock': 0,
        'eip150Block': 0,
        'eip155Block': 0,
        'eip158Block': 0,
        'byzantiumBlock': 0,
        'constantinopleBlock': 0,
        'petersburgBlock': 0,
        'istanbulBlock': 0,
        'berlinBlock': 0,
        'londonBlock': 0,
        'clique': {
            'period': 5,
            'epoch': 30000
        },
        'terminalTotalDifficulty': 999999999999999999999999999
    },
    'difficulty': '1',
    'gasLimit': '8000000',
    'extradata': '$EXTRADATA',
    'mixHash': '0x0000000000000000000000000000000000000000000000000000000000000000',
    'nonce': '0x0',
    'timestamp': '0x0',
    'alloc': {
        '$SEALER_ADDRESS': {
            'balance': '1000000000000000000000'
        },
        '$RECIPIENT_ADDRESS': {
            'balance': '500000000000000000000'
        }
    }
}

with open('$GENESIS', 'w') as f:
    json.dump(genesis, f, indent=2)

print('genesis.json generated')
"

# --- Initialize the blockchain from genesis.json ---
geth --datadir "$DATADIR" init "$GENESIS" 2>&1 | grep -E "INFO|ERROR|WARN"

# --- Save account addresses for later reference ---
cat > "$DATADIR/accounts.txt" << EOF
Sealer:    $SEALER_ADDRESS
Recipient: $RECIPIENT_ADDRESS
Password:  testpassword
Network ID: $NETWORK_ID
EOF

echo "Accounts saved to $DATADIR/accounts.txt"
echo "Starting node on localhost:8545 — press Ctrl+C to stop"

# --- Start the node with HTTP RPC and auto-mining enabled ---
geth \
    --datadir "$DATADIR" \
    --networkid "$NETWORK_ID" \
    --http \
    --http.addr "localhost" \
    --http.port 8545 \
    --http.api "eth,net,web3,personal,miner,admin,clique" \
    --http.corsdomain "*" \
    --allow-insecure-unlock \
    --unlock "$SEALER_ADDRESS" \
    --password "$PASSWORD_FILE" \
    --mine \
    --miner.etherbase "$SEALER_ADDRESS" \
    --nodiscover \
    --verbosity 3
