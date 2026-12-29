import os
import uuid
import pandas as pd
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.transaction import Transaction, Customer
from app.models.system import UploadedDataset

REQUIRED_COLUMNS = {
    "transaction_id",
    "customer_code",
    "amount",
    "transaction_type",
    "timestamp",
    "sender_account",
    "receiver_account",
    "location",
    "merchant_category",
    "payment_method",
}


def process_uploaded_dataset(
    file_path: str,
    filename: str,
    user_id: int,
    db: Session,
    error_dir: str = "uploads/errors",
) -> UploadedDataset:
    os.makedirs(error_dir, exist_ok=True)
    dataset = UploadedDataset(
        filename=filename,
        uploaded_by=user_id,
        status="Processing",
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    errors = []
    try:
        # Stage 1: File validation & loading
        ext = os.path.splitext(filename)[1].lower()
        if ext == ".csv":
            df = pd.read_csv(file_path)
        elif ext in (".xlsx", ".xls"):
            df = pd.read_excel(file_path)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")

        total_records = len(df)
        dataset.total_records = total_records

        # Stage 2: Schema validation
        df.columns = [str(c).strip().lower() for c in df.columns]
        missing_cols = REQUIRED_COLUMNS - set(df.columns)
        if missing_cols:
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing_cols))}")

        # Stage 3: Missing-value detection
        missing_values_count = int(df[list(REQUIRED_COLUMNS)].isna().sum().sum())
        dataset.missing_values_count = missing_values_count

        # Stage 4: Duplicate detection (within file)
        dup_mask = df.duplicated(subset=["transaction_id"], keep="first")
        duplicate_records = int(dup_mask.sum())
        for idx in df[dup_mask].index:
            errors.append({"row": int(idx) + 2, "transaction_id": str(df.loc[idx, "transaction_id"]), "error": "Duplicate transaction_id in file"})
        df = df[~dup_mask].copy()

        # Stage 5 & 6 & 7: Data type correction, outlier flagging, data cleaning
        valid_rows = []
        invalid_records = 0

        # Compute IQR bounds for outlier analysis
        numeric_amounts = pd.to_numeric(df["amount"], errors="coerce").dropna()
        if len(numeric_amounts) > 4:
            q1, q3 = numeric_amounts.quantile(0.25), numeric_amounts.quantile(0.75)
            iqr = q3 - q1
            upper_outlier = q3 + 3.0 * iqr
        else:
            upper_outlier = float("inf")

        outlier_count = 0
        user_txn_ids = {
            r[0] for r in db.query(Transaction.transaction_id).filter(
                Transaction.owner_id == user_id,
                Transaction.transaction_id.in_(df["transaction_id"].dropna().astype(str).tolist()),
            ).all()
        }
        global_txn_ids = {
            r[0] for r in db.query(Transaction.transaction_id).filter(
                Transaction.transaction_id.in_(df["transaction_id"].dropna().astype(str).tolist()),
            ).all()
        }

        for idx, row in df.iterrows():
            row_num = int(idx) + 2
            # Check missing required fields
            if any(pd.isna(row[col]) or str(row[col]).strip() == "" for col in REQUIRED_COLUMNS):
                invalid_records += 1
                errors.append({"row": row_num, "transaction_id": str(row.get("transaction_id", "")), "error": "Missing required field(s)"})
                continue

            txn_id = str(row["transaction_id"]).strip()
            if txn_id in user_txn_ids:
                duplicate_records += 1
                errors.append({"row": row_num, "transaction_id": txn_id, "error": "Duplicate transaction_id already in your dataset"})
                continue
            if txn_id in global_txn_ids:
                txn_id = f"{txn_id}-U{user_id}"

            try:
                amount = float(row["amount"])
                if amount <= 0:
                    raise ValueError("Amount must be positive")
            except Exception:
                invalid_records += 1
                errors.append({"row": row_num, "transaction_id": txn_id, "error": f"Invalid amount: {row['amount']}"})
                continue

            if amount > upper_outlier:
                outlier_count += 1

            try:
                ts = pd.to_datetime(row["timestamp"], utc=True).to_pydatetime()
            except Exception:
                invalid_records += 1
                errors.append({"row": row_num, "transaction_id": txn_id, "error": f"Invalid timestamp: {row['timestamp']}"})
                continue

            valid_rows.append({
                "transaction_id": txn_id,
                "customer_code": str(row["customer_code"]).strip(),
                "amount": amount,
                "transaction_type": str(row["transaction_type"]).strip(),
                "timestamp": ts,
                "sender_account": str(row["sender_account"]).strip(),
                "receiver_account": str(row["receiver_account"]).strip(),
                "location": str(row["location"]).strip(),
                "merchant_category": str(row["merchant_category"]).strip(),
                "payment_method": str(row["payment_method"]).strip(),
                "device_info": str(row["device_info"]).strip() if "device_info" in df.columns and pd.notna(row.get("device_info")) else None,
                "status": str(row["status"]).strip() if "status" in df.columns and pd.notna(row.get("status")) else "Completed",
            })

        # Stage 8 & 9: Feature preparation & Database insertion
        customer_cache = {
            c.customer_code: c.id
            for c in db.query(Customer).filter(
                Customer.customer_code.in_(list({r["customer_code"] for r in valid_rows}))
            ).all()
        }

        for r in valid_rows:
            if r["customer_code"] not in customer_cache:
                cust = Customer(customer_code=r["customer_code"], name=f"Customer {r['customer_code']}")
                db.add(cust)
                db.flush()
                customer_cache[r["customer_code"]] = cust.id

            txn = Transaction(
                owner_id=user_id,
                transaction_id=r["transaction_id"],
                customer_id=customer_cache[r["customer_code"]],
                amount=r["amount"],
                transaction_type=r["transaction_type"],
                timestamp=r["timestamp"],
                sender_account=r["sender_account"],
                receiver_account=r["receiver_account"],
                location=r["location"],
                merchant_category=r["merchant_category"],
                payment_method=r["payment_method"],
                device_info=r["device_info"],
                status=r["status"],
            )
            db.add(txn)

        db.commit()

        # Stage 10: Processing summary & error report
        error_report_path = None
        if errors:
            error_report_path = os.path.join(error_dir, f"dataset_{dataset.id}_errors_{uuid.uuid4().hex[:6]}.csv")
            pd.DataFrame(errors).to_csv(error_report_path, index=False)

        dataset.processed_records = len(valid_rows)
        dataset.invalid_records = invalid_records
        dataset.duplicate_records = duplicate_records
        dataset.error_report_path = error_report_path
        dataset.status = "Completed"
        dataset.summary = {
            "total_records": total_records,
            "processed_records": len(valid_rows),
            "invalid_records": invalid_records,
            "duplicate_records": duplicate_records,
            "missing_values": missing_values_count,
            "outliers_detected": outlier_count,
            "error_count": len(errors),
        }
        db.commit()
        db.refresh(dataset)
        return dataset

    except Exception as exc:
        dataset.status = "Failed"
        dataset.summary = {"error": str(exc)}
        db.commit()
        db.refresh(dataset)
        return dataset
