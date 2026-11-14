from abc import ABC, abstractmethod
import random, string
from typing import Optional

"""
Class Transactions
- This is for log generation purpose, so it would need teller_id and account_id. 
Probably amount for withdrawal and Deposit
- Argument: account_id, teller_id, (amount)
"""
class Transactions(ABC):
    def __init__(self, teller_id):
        self._teller_id = teller_id

    # Define an abstract function to print the transaction
    @abstractmethod
    def transaction_description(self) -> str:
        pass
class RegisterCustomer(Transactions):
    def __init__(self, teller_id, customer_id):
        super().__init__(teller_id)
        self._customer_id = customer_id
    
    def transaction_description(self) -> str:
        return f"{self._teller_id} registered {self._customer_id} into the BankSystem"
class Deposit(Transactions):
    def __init__(self, account_id, teller_id, amount):
        super().__init__(teller_id)
        self._amount = amount
        self._account_id = account_id
    
    def transaction_description(self):
        return f"{self._teller_id} deposited {self._amount} to account {self._account_id}"
class Withdrawal(Transactions):
    def __init__(self, account_id, teller_id, amount):
        super().__init__(teller_id)
        self._amount = amount
        self._account_id = account_id
        
    def transaction_description(self):
        return f"{self._teller_id} withdrew {self._amount} from account {self._account_id}"
class OpenAccount(Transactions):
    def __init__(self, account_id, teller_id, amount: int = 0):
        super().__init__(teller_id)
        self._balance = amount
        self._account_id = account_id
    
    def transaction_description(self):
        return f"{self._teller_id} opened account, account id: {self._account_id}. Current balance is {self._balance}"

"""
Class Teller
- Need Teller_id and track their salary
- Arguments: teller_id, salary
"""
class Teller():
    # Class Variable to track the number of the teller and assign the id accordingly
    teller_count = 0
    ID_DIGIT = 10
    
    def __init__(self, name: str, salary: int):
        self._teller_id = f"T{self.teller_count:0{Teller.ID_DIGIT}d}"
        self._name = name
        self._salary = salary
        Teller.teller_count += 1
    
    @property
    def salary(self):
        return self._salary
    @property
    def teller_id(self):
        return self._teller_id
    @property
    def name(self):
        return self._name
    
    def match_teller(self, teller_id, name):
        if self._name == name and self._teller_id == teller_id:
            return True
        return False

"""
Class BankAccount
- Need the information of customer's name and a unique account_id, and the amount of money
they have in their account
- Argument: customer_name, account_id, balance
"""
class BankAccount():
    def __init__(self, customer_id, account_id, balance):
        self._customer_id = customer_id
        self._account_id = account_id
        self._balance = balance
    
    @property
    def balance(self):
        return self._balance
    @property
    def customer_id(self):
        return self._customer_id
    @property
    def account_id(self):
        return self._account_id
    
    def deposit(self, amount):
        print(f"{self._customer_id} deposited {amount} to account {self._account_id}")
        self._balance += amount
    def withdrawal(self, amount):
        print(f"{self._customer_id} withdrew {amount} from account {self._account_id}")
        self._balance -= amount
"""
Class Customer
This object stores customers' name and all of the account they hold
arguments: customer_name, account_id (list)
"""
class Customer():
    def __init__(self, customer_name, account_id=None):
        self._customer_name = customer_name
        if isinstance(account_id, list):
            self._accounts_id = account_id
        else:
            self._accounts_id = [account_id] if account_id else []
    
    def get_customer_name(self):
        return self._customer_name

    def get_accounts_id(self):
        return self._accounts_id

"""
Class BankSystem
- Map a unique customer_id to the BankAccount
"""
class BankSystem():
    def __init__(self):
        self._accounts = {} # account_id to BankAccount
        self._transactions = {
            "Open Account": [], 
            "Deposit": [], 
            "Withdrawal": [], 
            "Register Customer": []
        }
        self._customers = {} # customer_id to Customer
        
    # Define getter
    def get_accounts(self):
        return self._accounts
    def get_transactions(self):
        return self._transactions
    
    def registercustomer(self, customer_name, teller_id) -> str: # pyright: ignore[reportUnknownParameterType]
        while True:
            customer_id_format = string.ascii_uppercase + string.digits
            customer_id = 'C' + "".join(random.choices(customer_id_format, k = 12))
            if customer_id not in self._customers: # pyright: ignore[reportUnknownMemberType]
                # Add the customer to the self._customers
                self._customers[customer_id] = Customer(customer_name)
                transact = RegisterCustomer(teller_id, customer_id)
                self._transactions["Register Customer"].append(transact)
                return customer_id
            
    def generate_account_id(self):
        while True:
            account_format = string.ascii_uppercase + string.digits
            account_id = "ACCOUNT" + "".join(random.choices(account_format, k=20))
            if account_id not in self._accounts:
                return account_id
            
    """Validation Method"""
    def is_valid_amount(self, amount):
        if amount < 0:
            raise ValueError("Amount can not be negative")
    def is_valid_customer_id(self, customer_id):
        if customer_id not in self._customers:
            raise ValueError(f"{customer_id} is not in the BankSystem. Please register first.")
    def is_valid_account_id(self, account_id):
        if account_id not in self._accounts:
            raise ValueError(f"{account_id} is not in the BankSystem. Please open the account first.")
    
    def open_account(self, customer_id, amount, teller_id):
        self.is_valid_amount(amount)
        self.is_valid_customer_id(customer_id)
        
        # Generate an account_id and add this account_id to the BankSystem
        account_id = self.generate_account_id()
        self._accounts[account_id] = BankAccount(customer_id, account_id, amount) # Add account_id to the BankSystem
        self._customers[customer_id].get_accounts_id().append(account_id) # Add account_id to the class Customer
        
        # Update into transaction
        transact = OpenAccount(account_id, teller_id, amount)
        self._transactions["Open Account"].append(transact)
        print(f"Successfully opened account for customer {customer_id} and the account_id is {account_id}.")
        print(f"Current balance for this account: {self._accounts[account_id].balance}")
        return account_id
        
    def select_account(self, customer_id):
        customer = self._customers[customer_id]
        if len(customer.get_accounts_id()) == 1:
            return customer.get_accounts_id()[0]
        elif not customer.get_accounts_id():
            raise ValueError(f"{customer_id} hasn't opened account yet")
        
        for idx, account in enumerate(customer.get_accounts_id()):
            print(f"{idx + 1}: {account}")
        while True:
            account_num = input(f"Select the number of your account_id: ")
            if account_num.isdigit() and 1 <= int(account_num) <= len(customer.get_accounts_id()):
                return customer.get_accounts_id()[int(account_num) - 1]
    
    def deposit(self, customer_id, teller_id, amount, account_id=None):
        self.is_valid_amount(amount)
        self.is_valid_customer_id(customer_id)
        
        # If the user forgets their account_id
        if not account_id:
            account_id = self.select_account(customer_id)

        # If user provided account_id
        if account_id not in self._accounts:
            raise ValueError(f"{account_id} does not exist in the BankSystem")
        # Check if customer_id given by the user matches the one in the BankAccount
        if customer_id != self._accounts[account_id].customer_id:
            raise ValueError(f"Given customer_id: {customer_id} does not match the customer_id in the account. Please make sure you provide the correct customer_id or account_id")
        
        # Update the bank account
        account = self._accounts[account_id]
        account.deposit(amount)
        
        # Update the transaction
        transact = Deposit(account_id, teller_id, amount)
        self._transactions["Deposit"].append(transact)
        
    def withdrawal(self, customer_id, teller_id, amount, account_id=None):
        self.is_valid_amount(amount)
        self.is_valid_customer_id(customer_id)
        
        # If the user forgets their account_id
        if not account_id:
            account_id = self.select_account(customer_id)

        # If the user provieded account_id
        if account_id not in self._accounts:
            raise ValueError(f"{account_id} does not exist in the BankSystem")
        # Check if customer_id given by the user matches the one in the BankAccount
        if customer_id != self._accounts[account_id].customer_id: 
            raise ValueError(f"Given customer_id: {customer_id} does not match the customer_id in the account. Please make sure you provide the correct customer_id or account_id")

        # Update the bank account
        account = self._accounts[account_id]
        if account.balance < amount:
            raise ValueError(f"{account_id} doesn't have enough money")

        account.withdrawal(amount)
        
        # Update the transacetion
        transact = Withdrawal(account_id, teller_id, amount)
        self._transactions["Withdrawal"].append(transact)
        
"""
class BankBranch
Branch is used to hold cash and teller, providing service such as deposit, withdrawal, register, and open account
"""
class BankBranch():
    def __init__(self, address, cash_on_hand, bank_system) -> None:
        self._address = address
        self._cash_on_hand = cash_on_hand
        self._bank_system = bank_system
        self._tellers: dict[str, Teller] = {}
    
    def add_tellers(self, teller: Teller):
        # Check if the teller already in the Bank
        if teller in self:
            raise ValueError(f"{teller.teller_id} existed in the bank")
        self._tellers[teller.teller_id] = teller
    
    def __contains__(self, item):
        if isinstance(item, Teller):
            return item.teller_id in self._tellers
        if isinstance(item, str):
            return item in self._tellers
        return False

    def _get_available_teller(self) -> Teller:
        if not self._tellers:
            raise ValueError(f"Branch does not have any tellers")
        return random.choice(list(self._tellers.values()))
    
    def register_customer(self, customer_name) -> str:
        teller = self._get_available_teller()
        return self._bank_system.registercustomer(customer_name, teller.teller_id) # Return customer_id
    
    def open_account(self, customer_id, amount): # Return account_id
        teller = self._get_available_teller()
        account_id = self._bank_system.open_account(customer_id, amount, teller.teller_id)
        # Update the cash for this branch
        self._cash_on_hand += amount
        return account_id
    
    def deposit(self, customer_id, amount, account_id=None):
        teller = self._get_available_teller()
        self._bank_system.deposit(customer_id, teller.teller_id, amount, account_id)
        self._cash_on_hand += amount
    
    def withdraw(self, customer_id, amount, account_id=None):
        if amount < 0:
            raise ValueError(f"Withdrawal amount can not be negative")
        if self._cash_on_hand < amount:
            raise ValueError(f"Branch does not have enough cash in hand")
        teller = self._get_available_teller()
        self._bank_system.withdrawal(customer_id, teller.teller_id, amount, account_id)
        self._cash_on_hand -= amount
    
    def collect_cash(self, ratio):
        if ratio < 0 or ratio > 1:
            raise ValueError(f"Provide ratio can not be negative or over 1")
        cash_to_collect = round(self._cash_on_hand * ratio)
        self._cash_on_hand -= cash_to_collect
        return cash_to_collect
    
    def provide_cash(self, amount):
        if amount < 0:
            raise ValueError(f"Provide amount can not be negative")
        self._cash_on_hand += amount
        print(f"Bank at {self._address}'s total cash is: {self._cash_on_hand}")

"""
class Bank (Headquarter)
This class is used to track all branches, bank system, and total money of this bank
arguments: bank_system, total_cash
"""
class Bank():
    def __init__(self, bank_system: BankSystem, total_cash: int) -> None:
        self._branches = []
        self._bank_system = bank_system
        self._total_cash = total_cash
        self._total_count = 0
    
    def add_branch(self, address, initial_funds):
        if initial_funds < 0:
            raise ValueError("Inital funds cannot be negative")
        if self._total_cash < initial_funds:
            raise ValueError(f"Headquarter does not have enough cash to open a new branch")
        self._total_cash -= initial_funds
        branch = BankBranch(address + str(self._total_count), initial_funds, self._bank_system)
        self._total_count += 1
        self._branches.append(branch)
        return branch
    
    def collect_cash(self, ratio):
        if ratio < 0 or ratio > 1:
            raise ValueError(f"Provide ratio can not be negative or over 1")
        for branch in self._branches:
            self._total_cash += branch.collect_cash(ratio)
    
    def print_transaction(self):
        for tx_type, transactions in self._bank_system.get_transactions().items():
            print(f"==={tx_type} (total {len(transactions)} number)")
            for transaction in transactions:
                print(f"{tx_type}: {transaction.transaction_description()}")
    

def assert_raises_value_error(test_name: str, func, *args, **kwargs):
    """Helper function to verify that calling func raises a ValueError as expected."""
    try:
        func(*args, **kwargs)
    except ValueError as e:
        print(f"[PASS] {test_name} -> Caught expected error: {e}")
    else:
        print(f"[FAIL] {test_name} -> Expected ValueError, but execution succeeded!")


if __name__ == "__main__":
    print("==========================================")
    print("     PART 1: NORMAL WORKFLOW TESTING      ")
    print("==========================================\n")
    # 1. Initialize the core bank system and headquarter
    system = BankSystem()
    hq = Bank(bank_system=system, total_cash=1_000_000)

    # 2. Create two branches (leave branch2 empty without tellers for later edge-case testing)
    branch1 = hq.add_branch("Taipei_Branch_", initial_funds=50_000)
    branch2 = hq.add_branch("Hsinchu_Branch_", initial_funds=30_000)

    # 3. Create tellers and verify ID generation and lookup methods
    t1 = Teller("Alice_Teller", 45000)
    t2 = Teller("Bob_Teller", 48000)
    print(f"Teller IDs generated: {t1.name}={t1.teller_id}, {t2.name}={t2.teller_id}")
    assert t1.teller_id != t2.teller_id, "Teller IDs must be unique!"

    branch1.add_tellers(t1)
    branch1.add_tellers(t2)
    assert t1 in branch1 and t1.teller_id in branch1, "__contains__ check failed!"
    assert t1.match_teller(t1.teller_id, "Alice_Teller"), "match_teller check failed!"

    # 4. Register customers and open bank accounts
    cust_alice = branch1.register_customer("Alice")
    cust_bob = branch1.register_customer("Bob")

    acc_alice = branch1.open_account(cust_alice, amount=5_000)
    acc_bob = branch1.open_account(cust_bob, amount=100_000)

    # 5. Test deposit and withdrawal operations
    # Omit account_id for Alice to test automatic single-account selection
    branch1.deposit(cust_alice, amount=3_000)
    # Explicitly pass account_id for withdrawal
    branch1.withdraw(cust_alice, amount=2_000, account_id=acc_alice)

    accounts = system.get_accounts()
    print(f"\n[Balance Check] Expected: 6000, Actual: {accounts[acc_alice].balance}")
    assert accounts[acc_alice].balance == 6_000, "Account balance mismatch!"

    # 6. Test cash management between headquarter and branches
    hq.collect_cash(ratio=0.2)
    branch1.provide_cash(amount=5_000)

    # 7. Print all recorded transactions
    print("\n--- System Transaction Logs ---")
    hq.print_transaction()

    print("\n==========================================")
    print("   PART 2: EDGE CASES & VALIDATION TESTS  ")
    print("==========================================\n")

    # Test 1: Operating on a branch with no tellers assigned
    assert_raises_value_error(
        "Branch with no tellers",
        branch2.register_customer, "Charlie"
    )

    # Test 2: Adding a duplicate teller to the same branch
    assert_raises_value_error(
        "Duplicate teller addition",
        branch1.add_tellers, t1
    )

    # Test 3: Withdrawal exceeding customer's account balance (Alice has 6000)
    assert_raises_value_error(
        "Insufficient account balance",
        branch1.withdraw, cust_alice, 10_000, acc_alice
    )

    # Test 4: Withdrawal exceeding branch's physical cash on hand (Bob has 100k, branch1 has < 80k)
    hq.collect_cash(ratio=0.5)
    assert_raises_value_error(
        "Insufficient branch cash on hand",
        branch1.withdraw, cust_bob, 80_000, acc_bob
    )

    # Test 5: Negative deposit and withdrawal amounts
    assert_raises_value_error(
        "Negative deposit amount",
        branch1.deposit, cust_alice, -500, acc_alice
    )
    assert_raises_value_error(
        "Negative withdrawal amount",
        branch1.withdraw, cust_alice, -500, acc_alice
    )

    # Test 6: Customer ID does not own the target account ID
    assert_raises_value_error(
        "Mismatched customer_id and account_id",
        branch1.withdraw, cust_bob, 1_000, acc_alice
    )

    # Test 7: Invalid cash collection ratios (outside [0, 1])
    assert_raises_value_error(
        "Collection ratio greater than 1",
        hq.collect_cash, 1.5
    )
    assert_raises_value_error(
        "Collection ratio less than 0",
        hq.collect_cash, -0.1
    )

    # Test 8: Opening a branch with initial funds exceeding headquarter's total cash
    assert_raises_value_error(
        "Insufficient headquarter funds for new branch",
        hq.add_branch, "Kaohsiung_Branch_", 10_000_000
    )

        
        
        
        
        
        
        
    
    
