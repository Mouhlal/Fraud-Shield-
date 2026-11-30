import apiClient from "./client";

export const alertsApi = {
  async listAlerts(params) {
    const { data } = await apiClient.get("/alerts/", { params });
    return data;
  },
  async getAlert(id) {
    const { data } = await apiClient.get(`/alerts/${id}/`);
    return data;
  },
  async reviewAlert(id, payload) {
    const { data } = await apiClient.post(`/alerts/${id}/review/`, payload);
    return data;
  },
  async getAlertHistory(id) {
    const { data } = await apiClient.get(`/alerts/${id}/history/`);
    return data;
  },
};
