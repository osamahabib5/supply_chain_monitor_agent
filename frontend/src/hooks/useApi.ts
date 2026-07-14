import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  fetchShipments,
  fetchShipment,
  createShipment,
  deleteShipment,
  triggerRiskAssessment,
  fetchRiskAssessments,
  fetchRecommendations,
  reviewRecommendation,
  fetchAuditLogs,
} from '../services/api';

// ─── Shipments ─────────────────────────────────────────────

export function useShipments(status?: string) {
  return useQuery({
    queryKey: ['shipments', status],
    queryFn: () => fetchShipments({ status }),
  });
}

export function useShipment(shipmentId: string) {
  return useQuery({
    queryKey: ['shipment', shipmentId],
    queryFn: () => fetchShipment(shipmentId),
    enabled: !!shipmentId,
  });
}

export function useCreateShipment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createShipment,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['shipments'] });
    },
  });
}

export function useDeleteShipment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteShipment,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['shipments'] });
    },
  });
}

// ─── Risk Assessment ──────────────────────────────────────

export function useRiskAssessments(shipmentId?: string) {
  return useQuery({
    queryKey: ['riskAssessments', shipmentId],
    queryFn: () => fetchRiskAssessments({ shipment_id: shipmentId }),
    enabled: !!shipmentId,
  });
}

export function useTriggerRiskAssessment() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ shipmentId, provider }: { shipmentId: string; provider?: string }) =>
      triggerRiskAssessment(shipmentId, provider),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['riskAssessments'] });
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
    },
  });
}

// ─── Recommendations ──────────────────────────────────────

export function useRecommendations(shipmentId?: string, approvalStatus?: string) {
  return useQuery({
    queryKey: ['recommendations', shipmentId, approvalStatus],
    queryFn: () => fetchRecommendations({ shipment_id: shipmentId, approval_status: approvalStatus }),
  });
}

export function useReviewRecommendation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      recommendationId,
      action,
      notes,
    }: {
      recommendationId: string;
      action: 'approve' | 'reject';
      notes?: string;
    }) => reviewRecommendation(recommendationId, action, notes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['recommendations'] });
      queryClient.invalidateQueries({ queryKey: ['auditLogs'] });
    },
  });
}

// ─── Audit Trail ──────────────────────────────────────────

export function useAuditLogs(shipmentId?: string) {
  return useQuery({
    queryKey: ['auditLogs', shipmentId],
    queryFn: () => fetchAuditLogs({ shipment_id: shipmentId, limit: 100 }),
    enabled: !!shipmentId,
  });
}
