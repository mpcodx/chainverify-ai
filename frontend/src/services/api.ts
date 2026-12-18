import type {
  AIAnalysisResult,
  DocumentItem,
  Organization,
  OverviewAnalytics,
  PaginatedResponse,
  TokenPairResponse,
  User,
  VerificationResult,
} from "@/types/api";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("cv_access_token");
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "API_ERROR") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  auth = true
): Promise<T> {
  const headers = new Headers(options.headers);
  if (auth) {
    const token = getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }
  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let code = `HTTP_${res.status}`;
    try {
      const payload = await res.json();
      if (payload?.error?.message) {
        message = payload.error.message;
        code = payload.error.code || code;
      } else if (payload?.detail) {
        message = String(payload.detail);
      }
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(message, res.status, code);
  }

  return (await res.json()) as T;
}

export const api = {
  // Auth
  register: (body: {
    email: string;
    full_name: string;
    password: string;
    role: string;
  }) =>
    request<TokenPairResponse>(
      "/auth/register",
      { method: "POST", body: JSON.stringify(body) },
      false
    ),

  login: (body: { email: string; password: string }) =>
    request<TokenPairResponse>(
      "/auth/login",
      { method: "POST", body: JSON.stringify(body) },
      false
    ),

  logout: (refreshToken?: string | null) =>
    request<{ message: string }>("/auth/logout", {
      method: "POST",
      body: JSON.stringify(refreshToken ? { refresh_token: refreshToken } : {}),
    }),

  me: () => request<User>("/auth/me"),

  // Organizations
  listOrganizations: (page = 1, status?: string) => {
    const qs = new URLSearchParams({ page: String(page), page_size: "50" });
    if (status) qs.set("status", status);
    return request<PaginatedResponse<Organization>>(`/organizations?${qs}`);
  },

  createOrganization: (body: {
    name: string;
    organization_type: string;
    registration_number?: string;
    country: string;
    website_url?: string;
    contact_email: string;
    description?: string;
    issuer_wallet_address?: string;
  }) =>
    request<Organization>("/organizations", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  approveOrganization: (
    orgId: string,
    body: { approved: boolean; notes?: string; authorize_on_chain?: boolean }
  ) =>
    request<Organization>(`/organizations/${orgId}/approve`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  suspendOrganization: (
    orgId: string,
    body: { suspended: boolean; reason: string }
  ) =>
    request<Organization>(`/organizations/${orgId}/suspend`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listMembers: (orgId: string) =>
    request<Array<Record<string, unknown>>>(`/organizations/${orgId}/members`),

  addMember: (
    orgId: string,
    body: {
      email: string;
      full_name: string;
      role_name: string;
      can_issue_documents: boolean;
      can_revoke_documents: boolean;
    }
  ) =>
    request(`/organizations/${orgId}/members`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listApiKeys: (orgId: string) =>
    request<Array<Record<string, unknown>>>(`/organizations/${orgId}/api-keys`),

  createApiKey: (orgId: string, body: { name: string; scopes: string }) =>
    request<Record<string, unknown>>(`/organizations/${orgId}/api-keys`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listTemplates: (orgId: string) =>
    request<Array<Record<string, unknown>>>(`/organizations/${orgId}/templates`),

  createTemplate: (
    orgId: string,
    body: { organization_id: string; name: string; description?: string }
  ) =>
    request<Record<string, unknown>>(`/organizations/${orgId}/templates`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  // Documents
  listDocuments: (params?: {
    page?: number;
    status?: string;
    search?: string;
    organization_id?: string;
  }) => {
    const qs = new URLSearchParams({
      page: String(params?.page ?? 1),
      page_size: "25",
    });
    if (params?.status) qs.set("status", params.status);
    if (params?.search) qs.set("search", params.search);
    if (params?.organization_id)
      qs.set("organization_id", params.organization_id);
    return request<PaginatedResponse<DocumentItem>>(`/documents?${qs}`);
  },

  getDocument: (id: string) => request<DocumentItem>(`/documents/${id}`),

  getDocumentHistory: (id: string) =>
    request<Record<string, unknown>>(`/documents/${id}/history`),

  uploadDocument: (formData: FormData) =>
    request<DocumentItem>("/documents/upload", {
      method: "POST",
      body: formData,
    }),

  bulkUploadDocuments: (formData: FormData) =>
    request<DocumentItem[]>("/documents/bulk-upload", {
      method: "POST",
      body: formData,
    }),

  issueDocument: (body: {
    document_id: string;
    owner_email?: string;
    owner_name?: string;
    certificate_number?: string;
  }) =>
    request<DocumentItem>("/documents/issue", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  revokeDocument: (documentId: string, reason: string) =>
    request<DocumentItem>(`/documents/${documentId}/revoke`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  updateSharing: (
    documentId: string,
    body: {
      sharing_enabled: boolean;
      allow_public_download: boolean;
      allow_owner_download: boolean;
    }
  ) =>
    request<DocumentItem>(`/documents/${documentId}/sharing`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  // Verification (public)
  verifyById: (documentId: string) =>
    request<VerificationResult>(
      `/verify/${encodeURIComponent(documentId)}`,
      {},
      false
    ),

  verifyWithUpload: (documentId: string, file: File) => {
    const fd = new FormData();
    fd.append("document_id", documentId);
    fd.append("file", file);
    return request<VerificationResult>(
      "/verify/upload",
      { method: "POST", body: fd },
      false
    );
  },

  // AI
  analyzeDocument: (documentId: string) =>
    request<AIAnalysisResult>("/ai/documents/analyze", {
      method: "POST",
      body: JSON.stringify({ document_id: documentId }),
    }),

  getDocumentAnalysis: (documentId: string) =>
    request<AIAnalysisResult>(`/ai/documents/${documentId}/analysis`),

  // Analytics & Blockchain & Admin
  getOverviewAnalytics: (orgId?: string) => {
    const qs = orgId ? `?organization_id=${orgId}` : "";
    return request<OverviewAnalytics>(`/analytics/overview${qs}`);
  },

  getDocumentAnalytics: (orgId?: string) => {
    const qs = orgId ? `?organization_id=${orgId}` : "";
    return request<{
      monthly_issuance: Array<{ month: string; count: number }>;
      by_status: Record<string, number>;
      by_type: Record<string, number>;
    }>(`/analytics/documents${qs}`);
  },

  getBlockchainStatus: () =>
    request<Record<string, unknown>>("/blockchain/status", {}, false),

  listTransactions: (page = 1) =>
    request<PaginatedResponse<Record<string, unknown>>>(
      `/blockchain/transactions?page=${page}&page_size=25`
    ),

  syncBlockchainEvents: () =>
    request<{ synced_events: number }>("/blockchain/events/sync", {
      method: "POST",
    }),

  listAuditLogs: (page = 1) =>
    request<PaginatedResponse<Record<string, unknown>>>(
      `/admin/audit-logs?page=${page}&page_size=25`
    ),

  verifyAuditChain: () =>
    request<{ chain_valid: boolean; entries_checked: number }>(
      "/admin/audit-logs/verify"
    ),

  listUsers: (page = 1) =>
    request<PaginatedResponse<User>>(`/admin/users?page=${page}&page_size=25`),

  toggleUserSuspension: (userId: string, suspended: boolean) =>
    request<User>(`/admin/users/${userId}/suspend?suspended=${suspended}`, {
      method: "PATCH",
    }),

  listNotifications: () =>
    request<Array<Record<string, unknown>>>("/admin/notifications"),

  getQrBlobUrl: async (documentId: string, fmt: "png" | "svg" = "png") => {
    const token = getAccessToken();
    const res = await fetch(
      `${API_BASE}/documents/${documentId}/qr?fmt=${fmt}`,
      {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );
    if (!res.ok) throw new ApiError("Failed to load QR code", res.status);
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },
};
