import { API_URL } from "@/constants/commom";
import { useAuthStore } from "@/stores/useAuthStore";
import axios, {
  AxiosResponse,
  AxiosError,
  InternalAxiosRequestConfig,
} from "axios";

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = useAuthStore.getState().token;
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    const idempotentMethods = ["post", "put", "delete", "patch"];
    if (idempotentMethods.includes(config.method?.toLowerCase() || "")) {
      config.headers["x-request-id"] = self.crypto.randomUUID();
    }

    return config;
  },
  (error: AxiosError) => Promise.reject(error),
);

api.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout();
      // if (typeof window !== "undefined") {
      //   window.location.href = "/auth/login";
      // }
    }
    return Promise.reject(error);
  },
);
