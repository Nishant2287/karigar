# Local account management

To delete one account from the local demo, open PowerShell in the project folder and run:

```powershell
python scripts/manage_accounts.py
```

The tool lists local accounts, then asks for the exact email of the account to remove. It shows how many products and orders are linked and requires typing `DELETE <email>` before proceeding. It removes that account, its products and photos, and orders where that account was the buyer or artisan. A blank answer or any other confirmation cancels the operation.

This tool manages accounts in the local database on this PC. It does not delete accounts from a hosted website or any external service.
