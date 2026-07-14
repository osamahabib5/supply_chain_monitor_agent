interface ShipmentCardProps {
  shipment: {
    id: string;
    shipment_id: string;
    origin_port: string;
    destination_port: string;
    goods_type: string;
    cargo_weight_kg: number;
    shipping_line: string;
    status: string;
    estimated_arrival: string;
  };
  onAssess?: (shipmentId: string) => void;
  isAssessing?: boolean;
}

export default function ShipmentCard({ shipment, onAssess, isAssessing }: ShipmentCardProps) {
  const statusColor =
    shipment.status === 'in_transit'
      ? 'text-blue-600 bg-blue-50'
      : shipment.status === 'delayed'
      ? 'text-red-600 bg-red-50'
      : 'text-green-600 bg-green-50';

  return (
    <div className="card hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="font-semibold text-lg text-gray-900">{shipment.shipment_id}</h3>
          <p className="text-sm text-gray-500">
            {shipment.shipping_line || 'Unknown carrier'}
          </p>
        </div>
        <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${statusColor}`}>
          {shipment.status.replace('_', ' ').toUpperCase()}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div>
          <p className="text-xs text-gray-400 uppercase tracking-wide">Origin</p>
          <p className="font-medium text-gray-800">{shipment.origin_port}</p>
        </div>
        <div>
          <p className="text-xs text-gray-400 uppercase tracking-wide">Destination</p>
          <p className="font-medium text-gray-800">{shipment.destination_port}</p>
        </div>
        <div>
          <p className="text-xs text-gray-400 uppercase tracking-wide">Goods</p>
          <p className="font-medium text-gray-800">{shipment.goods_type || 'General'}</p>
        </div>
        <div>
          <p className="text-xs text-gray-400 uppercase tracking-wide">Weight</p>
          <p className="font-medium text-gray-800">
            {shipment.cargo_weight_kg ? `${shipment.cargo_weight_kg.toLocaleString()} kg` : 'N/A'}
          </p>
        </div>
      </div>

      {shipment.estimated_arrival && (
        <p className="text-xs text-gray-500 mb-4">
          ETA: {new Date(shipment.estimated_arrival).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
          })}
        </p>
      )}

      {onAssess && (
        <button
          onClick={() => onAssess(shipment.shipment_id)}
          disabled={isAssessing}
          className="btn-primary w-full text-sm"
        >
          {isAssessing ? 'Assessing...' : 'Assess Risk'}
        </button>
      )}
    </div>
  );
}
