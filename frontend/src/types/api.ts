export type PlatformRole =
  | "super_admin"
  | "org_admin"
  | "org_staff"
  | "document_owner";

export interface User {
  id: string;
  email: string;
  full_name: string;
  platform_role: PlatformRole;
  is_active: boolean;
  is_verified: boolean;
  is_suspended: boolean;
  mfa_enabled: boolean;
  created_at: string;
}

export interface TokenPairResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_seconds: number;
  user: User;
  dev_verification_token?: string | null;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  organization_type: string;
  registration_number: string | null;
  country: string;
  website_url: string | null;
  contact_email: string;
  description: string | null;
  verification_status: string;
  verification_notes: string | null;
  issuer_wallet_address: string | null;
  blockchain_authorized: boolean;
  is_suspended: boolean;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  public_document_id: string;
  organization_id: string;
  owner_user_id: string | null;
  owner_email: string | null;
  owner_name: string | null;
  title: string;
  document_type: string;
  certificate_number: string | null;
  status: string;
  current_version: number;
  allow_public_download: boolean;
  allow_owner_download: boolean;
  sharing_enabled: boolean;
  qr_access_revoked: boolean;
  metadata_json: Record<string, unknown>;
  issued_at: string | null;
  created_at: string;
  sha256_digest?: string | null;
  commitment_hex?: string | null;
  tx_hash?: string | null;
  tx_status?: string | null;
  verification_url?: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export type VerificationStatus =
  | "VERIFIED"
  | "INVALID"
  | "MODIFIED"
  | "REVOKED"
  | "PENDING"
  | "NOT_FOUND"
  | "UNAVAILABLE";

export interface VerificationResult {
  status: VerificationStatus;
  public_document_id: string;
  document_title: string | null;
  document_type: string | null;
  issuer_name: string | null;
  issuer_verified: boolean;
  issuer_wallet: string | null;
  issued_at: string | null;
  revoked_at: string | null;
  revocation_reason: string | null;
  commitment_hex: string | null;
  tx_hash: string | null;
  block_number: number | null;
  confirmations: number;
  blockchain_checked: boolean;
  file_hash_matched: boolean | null;
  message: string;
}

export interface AIAnalysisResult {
  id: string;
  document_id: string;
  ocr_engine: string;
  extracted_text: string;
  extracted_entities: Record<string, unknown>;
  predicted_category: string;
  category_confidence: number;
  duplicate_detected: boolean;
  duplicate_matches: Array<Record<string, unknown>>;
  tampering_risk_score: number;
  tampering_flags: string[];
  advisory_summary: string;
  is_advisory_only: boolean;
  created_at: string;
}

export interface OverviewAnalytics {
  total_documents: number;
  issued_documents: number;
  revoked_documents: number;
  pending_transactions: number;
  failed_transactions: number;
  total_transactions: number;
  total_verifications: number;
  verified_verifications: number;
  verification_success_rate: number;
  total_organizations?: number;
  active_organizations?: number;
  total_users?: number;
  security_alerts?: number;
  network_status?: Record<string, unknown>;
}
