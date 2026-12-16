const EHR_API_URL =
  import.meta.env.VITE_EHR_API_URL ??
  "http://127.0.0.1:5001";

export interface AdtSendResponse {
  patient: {
    patientId: string;
    firstName: string;
    lastName: string;
    dateOfBirth: string;
    sex: string;
    assigningAuthority: string;
  };
  message: string;
  acknowledgment: string;
}

export const ehrApi = {
  async sendAdmission(
    signal?: AbortSignal
  ): Promise<AdtSendResponse> {
    const response = await fetch(
      `${EHR_API_URL}/api/hl7/adt/a01/send`,
      {
        method: "POST",
        headers: {
          Accept: "application/json",
        },
        signal,
      }
    );

    if (!response.ok) {
      throw new Error(
        `EHR API error: ${response.status} ${response.statusText}`
      );
    }

    return (await response.json()) as AdtSendResponse;
  },

  async sendOrder(
    signal?: AbortSignal
  ): Promise<AdtSendResponse> {
    const response = await fetch(
      `${EHR_API_URL}/api/hl7/orm/o01/send`,
      {
        method: "POST",
        headers: {
          Accept: "application/json",
        },
        signal,
      }
    );

    if (!response.ok) {
      throw new Error(
        `EHR API error: ${response.status} ${response.statusText}`
      );
    }

    return (await response.json()) as AdtSendResponse;
  },

  async sendResult(
    signal?: AbortSignal
  ): Promise<AdtSendResponse> {
    const response = await fetch(
      `${EHR_API_URL}/api/hl7/oru/r01/send`,
      {
        method: "POST",
        headers: {
          Accept: "application/json",
        },
        signal,
      }
    );

    if (!response.ok) {
      throw new Error(
        `EHR API error: ${response.status} ${response.statusText}`
      );
    }

    return (await response.json()) as AdtSendResponse;
  },
};