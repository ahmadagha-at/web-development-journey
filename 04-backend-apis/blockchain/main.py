import fastapi as _fastapi
import blockchain as _blockchain
from pydantic import BaseModel

class BlockIn(BaseModel):
    data: str

app = _fastapi.FastAPI()
bc = _blockchain.Blockchain()

@app.get("/chain")
def get_chain():
    return {
        "length": len(bc.chain),
        "chain": bc.get_chain()
    }

@app.post("/add_block")
def add_block(payload: BlockIn):
    bc.add_block(payload.data)
    return {"message": "Block added successfully."}

@app.get("/check_blockchain")
def check_blockchain():
    is_valid = bc.check_blockchain()
    return {"is_valid": is_valid}
