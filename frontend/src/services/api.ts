import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE || '/api';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
});

// ─── Shipments ─────────────────────────────────────────────

export async function fetchShipments(params?: { status?: string; limit?: number; offset?: number }) {
  const { data } = await api.get('/shipments/', { params });
  return data;
}

export async function fetchShipment(shipmentId: string) {
  const { data } = await api.get(`/shipments/${shipmentId}`);
  return data;
}

export async function createShipment(shipmentData: Record<string, unknown>) {
  const { data } = await api.post('/shipments/', shipmentData);
  return data;
}

export async function deleteShipment(shipmentId: string) {
  await api.delete(`/shipments/${shipmentId}`);
}

// ─── Risk Assessments ──────────────────────────────────────

export async function triggerRiskAssessment(shipmentId: string, llmProvider?: string) {
  const { data } = await api.post('/risks/assess', {
    shipment_id: shipmentId,
    llm_provider: llmProvider || null,
  });
  return data;
}

export async function fetchRiskAssessments(params?: {
  shipment_id?: string;
  risk_level?: string;
  limit?: number;
  offset?: number;
}) {
  const { data } = await api.get('/risks/list', { params });
  return data;
}

export async function fetchRiskAssessment(assessmentId: string) {
  const { data } = await api.get(`/risks/${assessmentId}`);
  return data;
}

// ─── Recommendations ──────────────────────────────────────

export async function fetchRecommendations(params?: {
  shipment_id?: string;
  approval_status?: string;
  limit?: number;
  offset?: number;
}) {
  const { data } = await api.get('/recommendations/list', { params });
  return data;
}

export async function fetchRecommendation(recommendationId: string) {
  const { data } = await api.get(`/recommendations/${recommendationId}`);
  return data;
}

export async function reviewRecommendation(
  recommendationId: string,
  action: 'approve' | 'reject',
  notes?: string,
  userEmail?: string
) {
  const { data } = await api.post('/recommendations/review', {
    recommendation_id: recommendationId,
    action,
    notes,
    user_email: userEmail || 'manager@company.com',
  });
  return data;
}

// ─── Audit Trail ──────────────────────────────────────────

export async function fetchAuditLogs(params?: {
  shipment_id?: string;
  action_type?: string;
  user_email?: string;
  limit?: number;
  offset?: number;
}) {
  const { data } = await api.get('/audit/log', { params });
  return data;
}

// ─── Health Check ─────────────────────────────────────────

export async function healthCheck() {
  const { data } = await api.get('/health');
  return data;
}
