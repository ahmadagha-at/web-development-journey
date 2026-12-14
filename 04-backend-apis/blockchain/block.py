import hashlib

class Block:
    def __init__(self, block_num: int, nonce: int ,data: str, previous_hash: str, hash: str):
        self.block_id = block_num
        self.nonce = nonce
        self.data = data
        self.previous_hash = previous_hash
        self.hash = hash
        

    def compute_hash(self) -> str:
        return hashlib.sha256((str(self.block_id) + str(self.nonce) + self.data + self.previous_hash).encode()).hexdigest()

    def __repr__(self):
        return f"Block(#{self.block_id}\n [{self.data}])"