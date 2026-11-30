import apiClient from "./client";

export const transactionsApi = {
  async listTransactions(params) {
    const { data } = await apiClient.get("/transactions/", { params });
    return data;
  },
  async getTransaction(id) {
    const { data } = await apiClient.get(`/transactions/${id}/`);
    return data;
  },
  async getTransactionPredictions(id) {
    const { data } = await apiClient.get(`/transactions/${id}/predictions/`);
    return data;
  },
  async exportTransactionsCsv(params) {
    const response = await apiClient.get("/transactions/export/", {
      params,
      responseType: "blob",
    });
    return response.data;
  },
  async importCsv(file) {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await apiClient.post("/transactions/import/", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },
  async listImports(params) {
    const { data } = await apiClient.get("/transactions/imports/", { params });
    return data;
  },
  async getImportDetail(id) {
    const { data } = await apiClient.get(`/transactions/imports/${id}/`);
    return data;
  },
  async predictSingle(payload) {
    const { data } = await apiClient.post("/predictions/predict/", payload);
    return data;
  },
  async listPredictions(params) {
    const { data } = await apiClient.get("/predictions/", { params });
    return data;
  },
  async getPrediction(id) {
    const { data } = await apiClient.get(`/predictions/${id}/`);
    return data;
  },
};
