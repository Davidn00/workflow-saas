import type { AxiosError } from "axios";

export interface ApiError {
  code: string;
  message: string;
  details?: {
    fields?: {
      location: string[];
      type: string;
    }[];
  };
}

export function extractApiError(error: unknown): ApiError {
  const axiosError = error as AxiosError<{
    error?: ApiError;
  }>;

  const apiError = axiosError.response?.data?.error;

  if (apiError?.code) {
    return {
      code: apiError.code,
      message: apiError.message ?? apiError.code,
      details: apiError.details,
    };
  }

  if (axiosError.code === "ERR_NETWORK") {
    return {
      code: "network_error",
      message: "Network connection unavailable.",
    };
  }

  if (axiosError.code === "ECONNABORTED") {
    return {
      code: "request_timeout",
      message: "The request took too long.",
    };
  }

  return {
    code: "unexpected_error",
    message: "An unexpected error occurred.",
  };
}