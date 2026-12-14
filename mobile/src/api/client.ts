import axios from 'axios';

const baseURL = process.env.EXPO_PUBLIC_API_URL;

if (!baseURL) {
  throw new Error('EXPO_PUBLIC_API_URL is missing. Add it to mobile/.env.');
}

/** The one Axios instance every API call in the app goes through. */
export const api = axios.create({ baseURL, timeout: 10000 });