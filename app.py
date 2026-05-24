from fastapi import FastAPI
from sqlalchemy import text
from db import SessionLocal
from schemas import WithdrawRequest, TransferRequest
import time

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Contention Lab Running"}

# -----------------------------------
# CHECK ACCOUNT
# -----------------------------------

@app.get("/account/{account_id}")
def get_account(account_id: int):

    db = SessionLocal()

    try:
        row = db.execute(
            text(
                """
                SELECT *
                FROM accounts
                WHERE id = :id
                """
            ),
            {"id": account_id}
        ).fetchone()

        return dict(row._mapping)

    finally:
        db.close()

# -----------------------------------
# NAIVE WITHDRAW
# -----------------------------------

@app.post("/withdraw-naive/{account_id}")
def withdraw_naive(
    account_id: int,
    request: WithdrawRequest
):

    db = SessionLocal()

    try:
        db.begin()

        row = db.execute(
            text(
                """
                SELECT *
                FROM accounts
                WHERE id = :id
                """
            ),
            {"id": account_id}
        ).fetchone()

        balance = row.balance

        if balance < request.amount:
            db.rollback()
            return {"message": "insufficient funds"}

        # race condition window
        time.sleep(5)

        new_balance = balance - request.amount

        db.execute(
            text(
                """
                UPDATE accounts
                SET balance = :balance
                WHERE id = :id
                """
            ),
            {
                "balance": new_balance,
                "id": account_id
            }
        )

        db.commit()

        return {
            "message": "withdraw success",
            "balance": new_balance
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

# -----------------------------------
# PESSIMISTIC LOCK
# -----------------------------------

@app.post("/withdraw-lock/{account_id}")
def withdraw_lock(
    account_id: int,
    request: WithdrawRequest
):

    db = SessionLocal()

    try:
        db.begin()

        row = db.execute(
            text(
                """
                SELECT *
                FROM accounts
                WHERE id = :id
                FOR UPDATE
                """
            ),
            {"id": account_id}
        ).fetchone()

        balance = row.balance

        if balance < request.amount:
            db.rollback()
            return {"message": "insufficient funds"}

        time.sleep(5)

        new_balance = balance - request.amount

        db.execute(
            text(
                """
                UPDATE accounts
                SET balance = :balance
                WHERE id = :id
                """
            ),
            {
                "balance": new_balance,
                "id": account_id
            }
        )

        db.commit()

        return {
            "message": "withdraw success",
            "balance": new_balance
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

# -----------------------------------
# OPTIMISTIC LOCK
# -----------------------------------

@app.post("/withdraw-optimistic/{account_id}")
def withdraw_optimistic(
    account_id: int,
    request: WithdrawRequest
):

    db = SessionLocal()

    try:
        db.begin()

        row = db.execute(
            text(
                """
                SELECT *
                FROM accounts
                WHERE id = :id
                """
            ),
            {"id": account_id}
        ).fetchone()

        balance = row.balance
        version = row.version

        if balance < request.amount:
            db.rollback()
            return {"message": "insufficient funds"}

        time.sleep(5)

        new_balance = balance - request.amount

        result = db.execute(
            text(
                """
                UPDATE accounts
                SET balance = :balance,
                    version = version + 1
                WHERE id = :id
                AND version = :version
                """
            ),
            {
                "balance": new_balance,
                "id": account_id,
                "version": version
            }
        )

        if result.rowcount == 0:
            db.rollback()
            return {
                "message": "optimistic lock failed"
            }

        db.commit()

        return {
            "message": "withdraw success",
            "balance": new_balance
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

# -----------------------------------
# BOOK SEAT
# -----------------------------------

@app.post("/book/{seat_id}")
def book_seat(seat_id: int):

    db = SessionLocal()

    try:
        db.begin()

        row = db.execute(
            text(
                """
                SELECT *
                FROM seats
                WHERE id = :id
                FOR UPDATE
                """
            ),
            {"id": seat_id}
        ).fetchone()

        if row.booked:
            db.rollback()
            return {"message": "seat already booked"}

        time.sleep(5)

        db.execute(
            text(
                """
                UPDATE seats
                SET booked = TRUE
                WHERE id = :id
                """
            ),
            {"id": seat_id}
        )

        db.commit()

        return {"message": "seat booked"}

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

# -----------------------------------
# TRANSFER
# -----------------------------------

@app.post("/transfer")
def transfer(request: TransferRequest):

    db = SessionLocal()

    try:
        db.begin()

        sender = db.execute(
            text(
                """
                SELECT *
                FROM accounts
                WHERE id = :id
                FOR UPDATE
                """
            ),
            {"id": request.from_account}
        ).fetchone()

        time.sleep(3)

        receiver = db.execute(
            text(
                """
                SELECT *
                FROM accounts
                WHERE id = :id
                FOR UPDATE
                """
            ),
            {"id": request.to_account}
        ).fetchone()

        if sender.balance < request.amount:
            db.rollback()
            return {"message": "insufficient funds"}

        db.execute(
            text(
                """
                UPDATE accounts
                SET balance = balance - :amount
                WHERE id = :id
                """
            ),
            {
                "amount": request.amount,
                "id": request.from_account
            }
        )

        db.execute(
            text(
                """
                UPDATE accounts
                SET balance = balance + :amount
                WHERE id = :id
                """
            ),
            {
                "amount": request.amount,
                "id": request.to_account
            }
        )

        db.commit()

        return {"message": "transfer success"}

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()