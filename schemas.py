from pydantic import BaseModel

class WithdrawRequest(BaseModel):
    amount: int

class TransferRequest(BaseModel):
    from_account: int
    to_account: int
    amount: int