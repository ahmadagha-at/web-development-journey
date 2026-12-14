# Blockchain API

A simple blockchain implementation built with Python and FastAPI.

This project demonstrates the fundamental ideas behind a blockchain, including blocks, cryptographic hashes, proof-of-work mining, hash-based linking, duplicate-data checks, and chain validation. A REST API makes it possible to add blocks, inspect the chain, and verify its integrity.

> This project is intended for learning purposes. It is not a production-ready or decentralized blockchain network.

## Features

- Automatically creates a genesis block
- Links each block to the hash of the previous block
- Calculates block hashes with SHA-256
- Uses a proof-of-work target during mining
- Rejects duplicate block data in the existing chain
- Validates hashes, links, and proof-of-work requirements
- Exposes blockchain operations through a FastAPI REST API
- Provides interactive API documentation through Swagger UI

## How It Works

Each block contains:

- a block ID
- a nonce
- data
- the previous block's hash
- its own SHA-256 hash

When a new block is added, the application searches for a nonce that produces a hash below the configured proof-of-work target. The resulting block stores the previous block's hash, connecting the blocks and forming a chain.

The validation process recalculates every block hash and checks that:

1. Each block references the correct previous hash.
2. The stored hash matches the block's current contents.
3. The block satisfies the proof-of-work target.

If block data is changed after mining, validation fails because the recalculated hash no longer matches the stored hash.
