import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useShipments, useTriggerRiskAssessment } from '../hooks/useApi';
import ShipmentCard from '../components/ShipmentCard';
import { Plus, RefreshCw, Package } from 'lucide-react';

export default function Dashboard() {
  const [statusFilter, setStatusFilter] = useState('');
  const { data: shipments, isLoading, refetch } = useShipments(statusFilter || undefined);
  const assessMutation = useTriggerRiskAssessment();
  const [assessingId, setAssessingId] = useState<string | null>(null);

  const handleAssess = async (shipmentId: string) => {
    setAssessingId(shipmentId);
    try {
      await assessMutation.mutateAsync({ shipmentId });
    } finally {
      setAssessingId(null);
    }
  };

  return (
    <div>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Supply Chain Monitor</h1>
          <p className="text-gray-500 mt-1">
            Track shipments, assess risks, and manage disruptions
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => refetch()}
            className="btn-ghost flex items-center gap-2"
          >
            <RefreshCw size={16} />
            Refresh
          </button>
          <Link to="/shipments/new" className="btn-primary flex items-center gap-2">
            <Plus size={16} />
            New Shipment
          </Link>
        </div>
      </div>

      {/* Filters */}
      <div className="flex gap-2 mb-6">
        {['', 'in_transit', 'delayed', 'delivered', 'diverted'].map((status) => (
          <button
            key={status}
            onClick={() => setStatusFilter(status)}
            className={`px-3 py-1.5 rounded-full text-sm font-medium transition-colors ${
              statusFilter === status
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {status ? status.replace('_', ' ').toUpperCase() : 'All'}
          </button>
        ))}
      </div>

      {/* Shipment Grid */}
      {isLoading ? (
        <div className="text-center py-12 text-gray-400">
          <Package size={48} className="mx-auto mb-4 opacity-50" />
          <p>Loading shipments...</p>
        </div>
      ) : shipments && shipments.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {shipments.map((s: Record<string, unknown>) => (
            <ShipmentCard
              key={s.id as string}
              shipment={s as any}
              onAssess={handleAssess}
              isAssessing={assessingId === (s.shipment_id as string)}
            />
          ))}
        </div>
      ) : (
        <div className="text-center py-16 card">
          <Package size={48} className="mx-auto mb-4 text-gray-300" />
          <h3 className="text-lg font-medium text-gray-600 mb-2">No shipments found</h3>
          <p className="text-gray-400 mb-4">Create your first shipment to start monitoring</p>
          <Link to="/shipments/new" className="btn-primary inline-flex items-center gap-2">
            <Plus size={16} />
            Create Shipment
          </Link>
        </div>
      )}
    </div>
  );
}
