import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCreateShipment } from '../hooks/useApi';

const MOCK_SHIPMENTS = [
  {
    shipment_id: 'SH-2024-07-001',
    origin_port: 'Port of Shanghai',
    destination_port: 'Port of Rotterdam',
    origin_country: 'China',
    destination_country: 'Netherlands',
    goods_type: 'Electronics',
    cargo_weight_kg: 45000,
    shipping_line: 'Maersk Line',
    estimated_departure: '2024-07-15',
    estimated_arrival: '2024-08-15',
    status: 'in_transit',
  },
  {
    shipment_id: 'SH-2024-07-002',
    origin_port: 'Port of Hong Kong',
    destination_port: 'Port of Los Angeles',
    origin_country: 'China',
    destination_country: 'USA',
    goods_type: 'Semiconductors',
    cargo_weight_kg: 12000,
    shipping_line: 'COSCO Shipping',
    estimated_departure: '2024-07-18',
    estimated_arrival: '2024-08-05',
    status: 'in_transit',
  },
  {
    shipment_id: 'SH-2024-07-003',
    origin_port: 'Port of Singapore',
    destination_port: 'Port of Long Beach',
    origin_country: 'Singapore',
    destination_country: 'USA',
    goods_type: 'Auto Parts',
    cargo_weight_kg: 32000,
    shipping_line: 'Hapag-Lloyd',
    estimated_departure: '2024-07-20',
    estimated_arrival: '2024-08-18',
    status: 'in_transit',
  },
  {
    shipment_id: 'SH-2024-07-004',
    origin_port: 'Port of Rotterdam',
    destination_port: 'Port of Hamburg',
    origin_country: 'Netherlands',
    destination_country: 'Germany',
    goods_type: 'Machinery',
    cargo_weight_kg: 28000,
    shipping_line: 'MSC',
    estimated_departure: '2024-07-14',
    estimated_arrival: '2024-07-17',
    status: 'in_transit',
  },
];

export default function NewShipment() {
  const navigate = useNavigate();
  const createMutation = useCreateShipment();
  const [form, setForm] = useState({
    shipment_id: '',
    origin_port: '',
    destination_port: '',
    origin_country: '',
    destination_country: '',
    goods_type: '',
    cargo_weight_kg: 0,
    shipping_line: '',
    estimated_departure: '',
    estimated_arrival: '',
    status: 'in_transit',
  });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setForm((prev) => ({
      ...prev,
      [name]: name === 'cargo_weight_kg' ? Number(value) : value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await createMutation.mutateAsync(form);
      navigate('/');
    } catch (err) {
      console.error('Failed to create shipment:', err);
    }
  };

  const loadMock = (idx: number) => {
    setForm({ ...MOCK_SHIPMENTS[idx], shipment_id: MOCK_SHIPMENTS[idx].shipment_id + '-' + Date.now().toString(36) });
  };

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">New Shipment</h1>
      <p className="text-gray-500 mb-8">Create a new shipment to monitor for supply chain risks.</p>

      {/* Quick Load */}
      <div className="mb-6">
        <p className="text-sm font-medium text-gray-600 mb-2">Quick load test data:</p>
        <div className="flex flex-wrap gap-2">
          {MOCK_SHIPMENTS.map((s, i) => (
            <button key={i} onClick={() => loadMock(i)} className="text-xs btn-ghost border border-gray-200">
              {s.shipment_id}
            </button>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="card space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Shipment ID *</label>
            <input name="shipment_id" value={form.shipment_id} onChange={handleChange} className="input-field" required />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Shipping Line</label>
            <input name="shipping_line" value={form.shipping_line} onChange={handleChange} className="input-field" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Origin Port *</label>
            <input name="origin_port" value={form.origin_port} onChange={handleChange} className="input-field" required />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Destination Port *</label>
            <input name="destination_port" value={form.destination_port} onChange={handleChange} className="input-field" required />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Origin Country</label>
            <input name="origin_country" value={form.origin_country} onChange={handleChange} className="input-field" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Destination Country</label>
            <input name="destination_country" value={form.destination_country} onChange={handleChange} className="input-field" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Goods Type</label>
            <select name="goods_type" value={form.goods_type} onChange={handleChange} className="input-field">
              <option value="">Select...</option>
              <option value="Electronics">Electronics</option>
              <option value="Semiconductors">Semiconductors</option>
              <option value="Auto Parts">Auto Parts</option>
              <option value="Perishables">Perishables</option>
              <option value="Chemicals">Chemicals</option>
              <option value="Machinery">Machinery</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Cargo Weight (kg)</label>
            <input name="cargo_weight_kg" type="number" value={form.cargo_weight_kg} onChange={handleChange} className="input-field" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Est. Departure</label>
            <input name="estimated_departure" type="date" value={form.estimated_departure} onChange={handleChange} className="input-field" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Est. Arrival</label>
            <input name="estimated_arrival" type="date" value={form.estimated_arrival} onChange={handleChange} className="input-field" />
          </div>
        </div>

        <div className="flex gap-3 pt-4">
          <button type="submit" disabled={createMutation.isPending} className="btn-primary">
            {createMutation.isPending ? 'Creating...' : 'Create Shipment'}
          </button>
          <button type="button" onClick={() => navigate('/')} className="btn-ghost">Cancel</button>
        </div>
      </form>
    </div>
  );
}
