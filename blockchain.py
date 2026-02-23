from block import Block
import hashlib


class Blockchain:
    target = "0000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"

    def __init__(self):
        self.chain = []
        self.add_block("Genesis Block")

    def mining(self, block_num: int, nonce: int, data: str, previous_hash: str) -> tuple[str, int]: 
        hex_hash = hashlib.sha256((str(block_num) + str(nonce) + data + previous_hash).encode()).hexdigest()
        try:
            while int(hex_hash, 16) > int(self.target, 16):
                nonce += 1
                hex_hash = hashlib.sha256((str(block_num) + str(nonce) + data + previous_hash).encode()).hexdigest()

            return hex_hash, nonce
        
        except Exception as e:            
            print(f"An error occurred during mining: {e}")
            return None, None

    def add_block(self, data: str):
        if len(self.chain) == 0:
            block_num = 0
            prev_hash = "0"
        else:

            prev_block = self.chain[-1]
            block_num = prev_block.block_id + 1
            prev_hash = prev_block.hash
            
        hex_hash, nonce = self.mining(block_num, 0, data, prev_hash)
        
        try: 
            if len(self.chain) > 1 and hex_hash is not None:
                for i in range(len(self.chain)):
                    if data == self.chain[i].data:
                        print("Data already exists in the blockchain. Block not added.")
                        return

            new_block = Block(block_num, nonce, data, prev_hash, hex_hash)

            self.chain.append(new_block)

        except Exception as e:
            print(f"An error occurred while adding the block: {e}")
    
    def check_blockchain(self) -> bool:
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]

            if current_block.previous_hash != previous_block.hash:
                return False

            recalculated_hash = hashlib.sha256((str(current_block.block_id) + str(current_block.nonce) + current_block.data + current_block.previous_hash).encode()).hexdigest()
            if current_block.hash != recalculated_hash:
                return False
            
            if current_block.hash != current_block.compute_hash():
                return False
            
            if int(current_block.hash, 16) > int(self.target, 16):
                return False

        return True
    
    def get_chain(self):
        result = []
        for i in self.chain:
            result.append({
                "block_id": i.block_id,
                "nonce": i.nonce,
                "data": i.data,
                "previous_hash": i.previous_hash,
                "hash": i.hash
            })
        return result
    


