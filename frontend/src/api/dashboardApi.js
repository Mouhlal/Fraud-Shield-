import apiClient from "./client";

export const dashboardApi = {
  async getOverview(days = 30) {
    const { data } = await apiClient.get("/dashboard/overview/", {
      params: { days },
    });
    return data;
  },
  async getModelMetrics() {
    const { data } = await apiClient.get("/dashboard/model-metrics/");
    return data;
  },
};
