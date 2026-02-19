# Ethereum CLI Setup

Setting up a private Ethereum test network using Geth CLI, creating accounts, and executing transactions.

References:
- https://www.ethereum.org/cli
- http://ethdocs.org/en/latest/contracts-and-transactions/account-types-gas-and-transactions.html

## Requirements

- [Geth](https://geth.ethereum.org/) (Go Ethereum client)
- Python 3.8+

Install Geth:

```bash
sudo add-apt-repository -y ppa:ethereum/ethereum
sudo apt-get update
sudo apt-get install -y geth
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Start the private network

```bash
bash setup_geth.sh
```

The script automatically:
1. Creates two accounts (sealer + recipient) in the Geth keystore
2. Generates `genesis.json` with addresses and initial balances
3. Initializes the blockchain
4. Starts the node with HTTP RPC on `localhost:8545`

### 2. List accounts

```bash
python geth_interact.py accounts
```

### 3. Create a new account

```bash
python geth_interact.py newaccount mypassword
```

### 4. Send ETH

```bash
python geth_interact.py send <from> <to> <amount_ETH> <password>
```

### 5. View a transaction

```bash
python geth_interact.py tx <hash>
```

### 6. Block info

```bash
python geth_interact.py block [number]
```

### 7. Control mining

```bash
python geth_interact.py mine start
python geth_interact.py mine stop
```

## Project Structure

```
├── setup_geth.sh       — automated private Geth network setup
├── genesis.json        — genesis block configuration (Clique PoA)
├── geth_interact.py    — CLI: accounts, balances, transactions, blocks, mining
├── requirements.txt    — Python dependencies
└── .gitignore          — git exclusions
```

## Security

- Account passwords are stored in `geth-data/password.txt` (not committed)
- The `geth-data/` directory is added to `.gitignore`
- Use this project on test networks only
