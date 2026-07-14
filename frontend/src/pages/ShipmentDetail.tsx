import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  useShipment,
  useRiskAssessments,
  useRecommendations,
  useAuditLogs,
  useTriggerRiskAssessment,
} from '../hooks/useApi';
import RiskAssessmentCard from '../components/RiskAssessmentCard';
import RecommendationCard from '../components/RecommendationCard';
import AuditTrailViewer from '../components/AuditTrailViewer';
import RiskBadge from '../components/RiskBadge';
import { ArrowLeft, ShieldAlert, CheckCircle, History } from 'lucide-react';

type Tab = 'overview' | 'risks' | 'recommendations' | 'audit';

export default function ShipmentDetail() {
  const { shipmentId } = useParams<{ shipmentId: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<Tab>('overview');

  const { data: shipment, isLoading } = useShipment(shipmentId || '');
  const { data: riskAssessments } = useRiskAssessments(shipmentId);
  const { data: recommendations } = useRecommendations(shipmentId);
  const { data: auditLogs } = useAuditLogs(shipmentId);
  const assessMutation = useTriggerRiskAssessment();

  const handleAssess = async () => {
    if (shipmentId) {
      await assessMutation.mutateAsync({ shipmentId });
    }
  };

  if (isLoading) {
    return <div className="text-center py-12 text-gray-400">Loading shipment...</div>;
  }

  if (!shipment) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">Shipment not found.</p>
        <button onClick={() => navigate('/')} className="btn-ghost mt-4">Back to Dashboard</button>
      </div>
    );
  }

  const latestRisk = riskAssessments?.[0];
  const tabs: { key: Tab; label: string; icon: JSX.Element }[] = [
    { key: 'overview', label: 'Overview', icon: <Package size={16} /> },
    { key: 'risks', label: 'Risk Assessments', icon: <ShieldAlert size={16} /> },
    { key: 'recommendations', label: 'Recommendations', icon: <CheckCircle size={16} /> },
    { key: 'audit', label: 'Audit Trail', icon: <History size={16} /> },
  ];

  return (
    <div>
      {/* Back + Header */}
      <button onClick={() => navigate('/')} className="flex items-center gap-2 text-gray-500 hover:text-gray-700 mb-4">
        <ArrowLeft size={16} /> Back to Dashboard
      </button>

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{shipment.shipment_id}</h1>
          <p className="text-gray-500">
            {shipment.origin_port} → {shipment.destination_port}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {latestRisk && <RiskBadge level={latestRisk.risk_level} />}
          <button
            onClick={handleAssess}
            disabled={assessMutation.isPending}
            className="btn-primary flex items-center gap-2"
          >
            <ShieldAlert size={16} />
            {assessMutation.isPending ? 'Assessing...' : 'Assess Risk'}
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 border-b border-gray-200">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              activeTab === tab.key
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="card">
            <h3 className="font-semibold mb-4">Shipment Details</h3>
            <dl className="space-y-3 text-sm">
              {[
                ['Status', shipment.status],
                ['Origin', shipment.origin_port],
                ['Destination', shipment.destination_port],
                ['Origin Country', shipment.origin_country],
                ['Dest. Country', shipment.destination_country],
                ['Goods Type', shipment.goods_type],
                ['Cargo Weight', shipment.cargo_weight_kg ? `${shipment.cargo_weight_kg} kg` : 'N/A'],
                ['Shipping Line', shipment.shipping_line],
                ['ETA', shipment.estimated_arrival ? new Date(shipment.estimated_arrival).toLocaleDateString() : 'N/A'],
              ].map(([label, value]) => (
                <div key={label} className="flex justify-between">
                  <dt className="text-gray-500">{label}</dt>
                  <dd className="font-medium text-gray-800 capitalize">{value || 'N/A'}</dd>
                </div>
              ))}
            </dl>
          </div>

          {latestRisk && (
            <div>
              <h3 className="font-semibold mb-4">Latest Risk Assessment</h3>
              <RiskAssessmentCard
                assessment={latestRisk}
                reasoning={latestRisk.llm_response?.reasoning as string}
              />
            </div>
          )}
        </div>
      )}

      {activeTab === 'risks' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {riskAssessments && riskAssessments.length > 0 ? (
            riskAssessments.map((ra: Record<string, unknown>) => (
              <RiskAssessmentCard
                key={ra.id as string}
                assessment={ra as any}
                reasoning={(ra.llm_response as any)?.reasoning}
              />
            ))
          ) : (
            <p className="text-gray-400 col-span-2 text-center py-8">No risk assessments yet.</p>
          )}
        </div>
      )}

      {activeTab === 'recommendations' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {recommendations && recommendations.length > 0 ? (
            recommendations.map((rec: Record<string, unknown>) => (
              <RecommendationCard key={rec.id as string} recommendation={rec as any} />
            ))
          ) : (
            <p className="text-gray-400 col-span-2 text-center py-8">
              No recommendations yet. Run a risk assessment first.
            </p>
          )}
        </div>
      )}

      {activeTab === 'audit' && (
        <AuditTrailViewer
          logs={(auditLogs || []) as any}
          isLoading={false}
        />
      )}
    </div>
  );
}

function Package(props: { size?: number }) {
  return <span>📦</span>;
}
