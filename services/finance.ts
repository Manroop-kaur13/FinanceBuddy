import type { Tx } from '../data/models';

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

export type TransactionAccount = {
  id: string;
  account_name: string;
  account_type: string;
  currency: string;
  current_balance: string;
};

type ApiTransaction = {
  id: string;
  account_id: string;
  transaction_type: 'income' | 'expense' | 'transfer';
  amount: string;
  category: string;
  description: string;
  transaction_date: string;
  notes: string | null;
};

type CreateTransaction = {
  account_id: string;
  transaction_type: 'income' | 'expense' | 'transfer';
  amount: number;
  category: string;
  description: string;
  transaction_date: string;
  merchant?: string;
  notes?: string;
};

async function getJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === 'string' ? body.detail : `API request failed (${response.status})`;
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

function toTx(transaction: ApiTransaction, accounts: TransactionAccount[]): Tx {
  const type = transaction.transaction_type;
  return {
    id: transaction.id,
    date: transaction.transaction_date,
    description: transaction.description,
    category: transaction.category,
    account: accounts.find((account) => account.id === transaction.account_id)?.account_name ?? 'Unknown account',
    type: type === 'income' ? 'Income' : type === 'transfer' ? 'Transfer' : 'Expense',
    amount: Number(transaction.amount),
    note: transaction.notes ?? undefined,
  };
}

export const financeService = {
  async getTransactionWorkspace() {
    const accounts = await getJson<TransactionAccount[]>('/api/transactions/accounts');
    const transactions = await getJson<ApiTransaction[]>('/api/transactions');
    return { accounts, transactions: transactions.map((transaction) => toTx(transaction, accounts)) };
  },

  async createTransaction(data: CreateTransaction, accounts: TransactionAccount[]) {
    const transaction = await getJson<ApiTransaction>('/api/transactions', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    return toTx(transaction, accounts);
  },
};
