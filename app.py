import json
import random
import string
import time
from datetime import datetime
from pathlib import Path
import streamlit as st


class Bank:
    DATABASE = Path("data.json")

    def __init__(self):
        self.data = self._load_data()

    def _load_data(self):
        if not self.DATABASE.exists():
            return []
        try:
            content = self.DATABASE.read_text(encoding="utf-8").strip()
            return json.loads(content) if content else []
        except (json.JSONDecodeError, OSError):
            return []

    def _save_data(self):
        with open(self.DATABASE, "w", encoding="utf-8") as fs:
            json.dump(self.data, fs, indent=4)

    def _generate_account_number(self):
        existing_ids = {acc.get("AccountNum.") for acc in self.data}
        while True:
            alpha = "".join(random.choices(string.ascii_uppercase, k=3))
            num = "".join(random.choices(string.digits, k=7))
            acc_num = f"{alpha}{num}"
            if acc_num not in existing_ids:
                return acc_num

    def find_account(self, account_number):
        clean_acc = account_number.strip().upper()
        for account in self.data:
            if account.get("AccountNum.") == clean_acc:
                return account
        return None

    def create_account(self, name, age, gender, email, pin):
        if not name.strip() or not email.strip():
            return False, "Name and Email are required."
        if age < 16:
            return False, "Sorry, you must be at least 16 years old to open an account."
        if len(pin) != 4 or not pin.isdigit():
            return False, "PIN must be exactly 4 digits."

        acc_num = self._generate_account_number()
        new_account = {
            "Name": name.strip(),
            "Age": int(age),
            "Gender": gender,
            "Email": email.strip(),
            "PIN": pin,
            "AccountNum.": acc_num,
            "Amount": 1000.0,
            "Transactions": [
                {
                    "type": "Opening Bonus",
                    "amount": 1000.0,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
            ],
        }
        self.data.append(new_account)
        self._save_data()
        return True, new_account

    def deposit(self, account_number, amount):
        if amount <= 0:
            return False, "Deposit amount must be greater than 0."

        account = self.find_account(account_number)
        if not account:
            return False, "Account not found."

        account["Amount"] = round(account.get("Amount", 0.0) + amount, 2)
        account.setdefault("Transactions", []).append(
            {
                "type": "Deposit",
                "amount": amount,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        self._save_data()
        return True, account["Amount"]

    def withdraw(self, account_number, pin, amount):
        if amount <= 0:
            return False, "Withdrawal amount must be greater than 0."

        account = self.find_account(account_number)
        if not account:
            return False, "Account not found."
        if account.get("PIN") != pin:
            return False, "Incorrect PIN."

        current_balance = account.get("Amount", 0.0)
        if amount > current_balance:
            return False, f"Insufficient balance (Available: ₹{current_balance:,.2f})."

        account["Amount"] = round(current_balance - amount, 2)
        account.setdefault("Transactions", []).append(
            {
                "type": "Withdrawal",
                "amount": -amount,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        self._save_data()
        return True, account["Amount"]

    def verify_account(self, account_number, pin):
        account = self.find_account(account_number)
        if not account:
            return False, "Account not found."
        if account.get("PIN") != pin:
            return False, "Incorrect PIN."
        return True, account

    def delete_account(self, account_number, pin):
        success, result = self.verify_account(account_number, pin)
        if not success:
            return False, result

        self.data.remove(result)
        self._save_data()
        return True, "Account deleted successfully."


# ---------------- STREAMLIT UI ---------------- #

st.set_page_config(page_title="BKS Bank Portal", page_icon="🏦", layout="centered")
bank = Bank()

st.title("🏦 BKS Bank Digital Portal")
st.caption("Simple, fast, and secure personal banking")

menu = st.sidebar.radio(
    "Navigation",
    [
        "Check Balance & History",
        "Deposit Money",
        "Withdraw Money",
        "Create Account",
        "Delete Account",
    ],
)

if menu == "Create Account":
    st.subheader("Open a New Account")
    st.info("New accounts receive a **₹1,000.00** welcome deposit!")

    with st.form("create_account_form", clear_on_submit=True):
        name = st.text_input("Full Name")
        col1, col2 = st.columns(2)
        with col1:
            age = st.number_input("Age", min_value=1, max_value=120, value=18)
        with col2:
            gender = st.selectbox("Gender", ["Male", "Female", "Other", "Prefer not to say"])
        email = st.text_input("Email Address")
        pin = st.text_input("Set 4-Digit Security PIN", type="password", max_chars=4)

        submitted = st.form_submit_button("Create Account")
        if submitted:
            success, result = bank.create_account(name, age, gender, email, pin)
            if success:
                st.success("Account created successfully!")
                st.warning(f"**Save your Account Number:** `{result['AccountNum.']}`")
                st.json(
                    {
                        "Name": result["Name"],
                        "Account Number": result["AccountNum."],
                        "Email": result["Email"],
                        "Initial Balance": f"₹{result['Amount']:,.2f}",
                    }
                )
            else:
                st.error(result)

elif menu == "Deposit Money":
    st.subheader("Deposit Funds")
    with st.form("deposit_form", clear_on_submit=True):
        acc_num = st.text_input("Account Number (e.g., ABC1234567)")
        amount = st.number_input("Deposit Amount", min_value=1.0, step=100.0)
        submitted = st.form_submit_button("Deposit")

        if submitted:
            with st.spinner("Processing transaction..."):
                time.sleep(1)
                success, result = bank.deposit(acc_num, amount)
            if success:
                st.success(f"Deposited ₹{amount:,.2f} successfully!")
                st.metric("Updated Balance", f"₹{result:,.2f}")
            else:
                st.error(result)

elif menu == "Withdraw Money":
    st.subheader("Withdraw Funds")
    with st.form("withdraw_form", clear_on_submit=True):
        acc_num = st.text_input("Account Number")
        pin = st.text_input("4-Digit PIN", type="password", max_chars=4)
        amount = st.number_input("Withdrawal Amount", min_value=1.0, step=100.0)
        submitted = st.form_submit_button("Withdraw")

        if submitted:
            with st.spinner("Verifying and dispensing..."):
                time.sleep(1)
                success, result = bank.withdraw(acc_num, pin, amount)
            if success:
                st.success(f"Withdrew ₹{amount:,.2f} successfully!")
                st.metric("Remaining Balance", f"₹{result:,.2f}")
            else:
                st.error(result)

elif menu == "Check Balance & History":
    st.subheader("Account Summary")
    with st.form("balance_form"):
        acc_num = st.text_input("Account Number")
        pin = st.text_input("4-Digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("View Account")

    if submitted:
        success, result = bank.verify_account(acc_num, pin)
        if success:
            st.success(f"Welcome back, **{result['Name']}**!")
            col1, col2 = st.columns(2)
            col1.metric("Current Balance", f"₹{result['Amount']:,.2f}")
            col2.metric("Account Number", result["AccountNum."])

            st.markdown("#### Recent Transactions")
            txns = result.get("Transactions", [])
            if txns:
                st.table(list(reversed(txns)))
            else:
                st.write("No transactions recorded yet.")
        else:
            st.error(result)

elif menu == "Delete Account":
    st.subheader("Close & Delete Account")
    st.warning("This action is permanent and cannot be undone.")
    with st.form("delete_form", clear_on_submit=True):
        acc_num = st.text_input("Account Number")
        pin = st.text_input("4-Digit PIN", type="password", max_chars=4)
        confirm = st.checkbox("I confirm that I want to permanently delete this account.")
        submitted = st.form_submit_button("Delete Account")

        if submitted:
            if not confirm:
                st.error("Please tick the confirmation checkbox first.")
            else:
                success, message = bank.delete_account(acc_num, pin)
                if success:
                    st.success(message)
                else:
                    st.error(message)
