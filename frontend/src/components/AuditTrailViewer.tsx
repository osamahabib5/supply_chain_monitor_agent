interface AuditLogEntry {
  id: string;
  action_type: string;
  user_email: string;
  action_details: Record<string, unknown> | null;
  timestamp: string;
  status: string;
}

interface AuditTrailViewerProps {
  logs: AuditLogEntry[];
  isLoading?: boolean;
}

const actionLabels: Record<string, string> = {
  risk_assessed: 'Risk Assessed',
  recommendation_created: 'Recommendation Created',
  recommendation_approved: 'Recommendation Approved ✓',
  recommendation_rejected: 'Recommendation Rejected ✗',
  action_executed: 'Action Executed',
};

export default function AuditTrailViewer({ logs, isLoading }: AuditTrailViewerProps) {
  if (isLoading) {
    return <div className="text-center text-gray-500 py-8">Loading audit trail...</div>;
  }

  if (!logs || logs.length === 0) {
    return <div className="text-center text-gray-400 py-8">No audit records found.</div>;
  }

  return (
    <div className="space-y-3">
      {logs.map((log) => (
        <div key={log.id} className="flex items-start gap-3 p-3 bg-white rounded-lg border border-gray-100 hover:border-gray-200 transition-colors">
          {/* Timeline dot */}
          <div className="mt-1.5 w-2 h-2 rounded-full bg-blue-400 flex-shrink-0" />

          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm font-medium text-gray-800">
                {actionLabels[log.action_type] || log.action_type}
              </span>
              <span className="text-xs text-gray-400">
                {new Date(log.timestamp).toLocaleString()}
              </span>
            </div>
            {log.user_email && (
              <p className="text-xs text-gray-500">by {log.user_email}</p>
            )}
            {log.action_details && (
              <pre className="mt-1 text-xs text-gray-500 bg-gray-50 p-2 rounded overflow-x-auto max-h-24">
                {JSON.stringify(log.action_details, null, 2)}
              </pre>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
