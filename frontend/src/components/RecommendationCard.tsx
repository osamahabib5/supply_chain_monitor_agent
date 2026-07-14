import { useState } from 'react';
import RiskBadge from './RiskBadge';
import { useReviewRecommendation } from '../hooks/useApi';

interface AlternativeRoute {
  port?: string;
  eta?: string;
  additional_days?: number;
  cost_impact?: number;
}

interface RecommendationCardProps {
  recommendation: {
    id: string;
    recommendation_type: string;
    recommendation_text: string;
    alternative_routes: AlternativeRoute[] | null;
    estimated_cost_impact: number;
    approval_status: string;
    approval_timestamp: string | null;
    approval_notes: string | null;
    risk_assessment?: {
      risk_level: string;
      risk_score: number;
    };
  };
}

export default function RecommendationCard({ recommendation }: RecommendationCardProps) {
  const [notes, setNotes] = useState('');
  const reviewMutation = useReviewRecommendation();

  const handleReview = (action: 'approve' | 'reject') => {
    reviewMutation.mutate({ recommendationId: recommendation.id, action, notes });
    setNotes('');
  };

  const typeLabels: Record<string, string> = {
    reroute: 'Reroute',
    delay: 'Delay',
    expedite: 'Expedite',
    escalate: 'Escalate',
    proceed: 'Proceed as Planned',
    escalate_supplier: 'Escalate to Supplier',
  };

  const approvalStatusColor: Record<string, string> = {
    pending: 'bg-yellow-50 border-yellow-200',
    approved: 'bg-green-50 border-green-200',
    rejected: 'bg-red-50 border-red-200',
  };

  return (
    <div
      className={`card border-2 ${approvalStatusColor[recommendation.approval_status] || 'bg-white border-gray-200'} hover:shadow-md transition-shadow`}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <span className="inline-block px-2.5 py-1 bg-blue-100 text-blue-800 rounded-full text-xs font-semibold uppercase">
            {typeLabels[recommendation.recommendation_type] || recommendation.recommendation_type}
          </span>
        </div>
        <span
          className={`px-2 py-0.5 rounded-full text-xs font-medium ${
            recommendation.approval_status === 'approved'
              ? 'bg-green-100 text-green-700'
              : recommendation.approval_status === 'rejected'
              ? 'bg-red-100 text-red-700'
              : 'bg-yellow-100 text-yellow-700'
          }`}
        >
          {recommendation.approval_status.toUpperCase()}
        </span>
      </div>

      {/* Text */}
      <p className="text-gray-700 mb-4 text-sm leading-relaxed">
        {recommendation.recommendation_text}
      </p>

      {/* Alternative Routes */}
      {recommendation.alternative_routes && recommendation.alternative_routes.length > 0 && (
        <div className="mb-4">
          <p className="text-xs font-medium text-gray-500 mb-2">ALTERNATIVE ROUTES</p>
          <div className="space-y-2">
            {recommendation.alternative_routes.map((route, idx) => (
              <div key={idx} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg text-xs">
                <span className="font-medium text-gray-700">{route.port || 'Unknown'}</span>
                <span className="text-gray-500">
                  {route.additional_days ? `+${route.additional_days}d` : ''}
                  {route.cost_impact ? ` • $${route.cost_impact.toLocaleString()}` : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Cost Impact */}
      <div className="mb-4 p-3 bg-gray-50 rounded-lg">
        <p className="text-xs text-gray-500">ESTIMATED COST IMPACT</p>
        <p className={`text-lg font-bold ${recommendation.estimated_cost_impact < 0 ? 'text-red-600' : 'text-green-600'}`}>
          {recommendation.estimated_cost_impact < 0 ? '-' : '+'}$
          {Math.abs(recommendation.estimated_cost_impact || 0).toLocaleString()}
        </p>
      </div>

      {/* Approval Notes */}
      {recommendation.approval_notes && (
        <div className="mb-4 p-2 bg-gray-50 rounded text-xs text-gray-600">
          <span className="font-medium">Notes:</span> {recommendation.approval_notes}
        </div>
      )}

      {/* Approval Interface */}
      {recommendation.approval_status === 'pending' && (
        <div className="space-y-3 pt-3 border-t border-gray-200">
          <textarea
            className="input-field text-sm"
            rows={2}
            placeholder="Add approval notes (optional)..."
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
          <div className="flex gap-2">
            <button
              onClick={() => handleReview('approve')}
              disabled={reviewMutation.isPending}
              className="btn-success flex-1 text-sm"
            >
              ✓ Approve
            </button>
            <button
              onClick={() => handleReview('reject')}
              disabled={reviewMutation.isPending}
              className="btn-danger flex-1 text-sm"
            >
              ✗ Reject
            </button>
          </div>
        </div>
      )}

      {/* Timestamp */}
      {recommendation.approval_timestamp && (
        <p className="text-xs text-gray-400 mt-3 pt-2 border-t border-gray-100">
          {recommendation.approval_status === 'approved' ? 'Approved' : 'Rejected'}:{' '}
          {new Date(recommendation.approval_timestamp).toLocaleString()}
        </p>
      )}
    </div>
  );
}
