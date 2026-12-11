// Single shared axios client. Re-exported from services/api.js so every page gets the
// same token-refresh behaviour (previously this file logged users out on the first 401,
// i.e. every hour when the access token expired, even with a valid refresh token).
import api, { maintenanceAPI, requestAPI } from '../services/api.js';

export { maintenanceAPI, requestAPI };
export default api;
