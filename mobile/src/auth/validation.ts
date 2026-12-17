/** Checks that mirror the server's rules, so mistakes show before sending. */

export function checkName(value: string): string | null {
  const text = value.trim();
  if (!text) return 'Enter your full name.';
  if (text.length < 2) return 'Enter at least 2 characters.';
  if (text.length > 120) return 'Use 120 characters or fewer.';
  return null;
}

export function checkEmail(value: string): string | null {
  const text = value.trim();
  if (!text) return 'Enter your email address.';
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(text)) return 'Enter a valid email address.';
  return null;
}

export function checkPhone(value: string): string | null {
  const text = value.trim();
  if (!text) return null; // optional
  if (!/^\+?[0-9 -]{7,20}$/.test(text)) return 'Use digits only, for example +977 98XXXXXXXX.';
  return null;
}

export function checkPassword(value: string): string | null {
  if (!value) return 'Enter a password.';
  if (value.length < 8) return 'Use at least 8 characters.';
  if (value.length > 128) return 'Use 128 characters or fewer.';
  return null;
}

export function checkSamePassword(password: string, again: string): string | null {
  if (!again) return 'Enter the password again.';
  return password === again ? null : 'The passwords do not match.';
}
