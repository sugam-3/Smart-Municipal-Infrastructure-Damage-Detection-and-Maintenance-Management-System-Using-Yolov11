export type Role = 'engineer' | 'officer' | 'admin';

export type User = {
  id: number;
  full_name: string;
  email: string;
  phone: string | null;
  /** Empty until an administrator approves the account. */
  role: Role | null;
  account_status: 'pending' | 'active' | 'disabled';
  created_at: string;
};
