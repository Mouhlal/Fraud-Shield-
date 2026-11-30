import apiClient from "./client";

export const authApi = {
  async login(username, password) {
    const { data } = await apiClient.post("/auth/token/", { username, password });
    return data;
  },
  async getProfile() {
    const { data } = await apiClient.get("/auth/me/");
    return data;
  },
  async updateProfile(payload) {
    const { data } = await apiClient.patch("/auth/me/", payload);
    return data;
  },
  async changePassword(payload) {
    const { data } = await apiClient.post("/auth/change-password/", payload);
    return data;
  },
  async listUsers(params) {
    const { data } = await apiClient.get("/auth/users/", { params });
    return data;
  },
  async createUser(payload) {
    const { data } = await apiClient.post("/auth/users/", payload);
    return data;
  },
  async updateUser(userId, payload) {
    const { data } = await apiClient.patch(`/auth/users/${userId}/`, payload);
    return data;
  },
};
