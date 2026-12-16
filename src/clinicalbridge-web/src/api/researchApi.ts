const API_BASE_URL =
  import.meta.env.VITE_RESEARCH_API_URL ??
  "http://127.0.0.1:8002";

export interface ClinicalMessageSummary {
  id: number;
  message_control_id: string;
  message_type: string;
  trigger_event: string;
  source_system: string;
  source_facility: string;
  patient_id: string;
  patient_name: string;
  processed_at: string;
  transformation_version: string;
}

export interface PaginatedMessages {
  items: ClinicalMessageSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ClinicalMessageDetail {
  id: number;
  message_control_id: string;
  message_type: string;
  trigger_event: string;

  patient: {
    patient_id: string;
    first_name: string | null;
    last_name: string | null;
    date_of_birth: string | null;
    sex: string | null;
  };

  source_system: string;
  source_facility: string;
  raw_message: string;
  normalized_data: Record<string, unknown>;
  processed_at: string;
  transformation_version: string;
}

async function apiGet<T>(
  endpoint: string,
  signal?: AbortSignal
): Promise<T> {
  const response = await fetch(
    `${API_BASE_URL}${endpoint}`,
    {
      method: "GET",
      headers: {
        Accept: "application/json",
      },
      signal,
    }
  );

  if (!response.ok) {
    throw new Error(
      `Research API error: ${response.status} ${response.statusText}`
    );
  }

  return (await response.json()) as T;
}

export const researchApi = {
  getMessages(
    limit = 25,
    signal?: AbortSignal
  ): Promise<ClinicalMessageSummary[]> {
    return apiGet<ClinicalMessageSummary[]>(
      `/api/records/messages?limit=${limit}`,
      signal
    );
  },

  getMessage(
    id: number,
    signal?: AbortSignal
  ): Promise<ClinicalMessageDetail> {
    return apiGet<ClinicalMessageDetail>(
      `/api/records/messages/${id}`,
      signal
    );
  },

  getMessagesPage(
    page = 1,
    pageSize = 25,
    search = "",
    messageType = "ALL",
    signal?: AbortSignal
  ): Promise<PaginatedMessages> {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
      search,
      message_type: messageType,
    });

    return apiGet<PaginatedMessages>(
      `/api/records/messages-page?${params.toString()}`,
      signal
    );
  },
};