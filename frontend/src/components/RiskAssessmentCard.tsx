import RiskBadge from './RiskBadge';

interface RiskFactor {
  weather?: number;
  geopolitical?: number;
  customs?: number;
  port_congestion?: number;
  supplier?: number;
}

interface RiskAssessmentCardProps {
  assessment: {
    id: string;
    risk_level: string;
    risk_score: number;
    risk_factors: RiskFactor;
    llm_provider: string;
    assessment_timestamp: string;
    llm_response?: Record<string, unknown>;
  };
  reasoning?: string;
}

export default function RiskAssessmentCard({ assessment, reasoning }: RiskAssessmentCardProps) {
  const factors = assessment.risk_factors || {};

  const getFactorBarColor = (score: number) => {
    if (score >= 7) return 'bg-red-500';
    if (score >= 4) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  return (
    <div className="card border-l-4 border-l-gray-300 hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-4">
        <RiskBadge level={assessment.risk_level} />
        <div className="text-right">
          <p className="text-2xl font-bold text-gray-900">{assessment.risk_score}</p>
          <p className="text-xs text-gray-400">/ 10</p>
        </div>
      </div>

      {/* Risk Factors */}
      <div className="space-y-2 mb-4">
        {Object.entries(factors).map(([key, value]) => {
          const score = typeof value === 'number' ? value : 0;
          return (
            <div key={key}>
              <div className="flex justify-between text-xs mb-0.5">
                <span className="capitalize text-gray-600">{key.replace('_', ' ')}</span>
                <span className="text-gray-500">{score.toFixed(1)}</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-1.5">
                <div
                  className={`h-1.5 rounded-full ${getFactorBarColor(score)}`}
                  style={{ width: `${Math.min(score * 10, 100)}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Meta */}
      <div className="flex items-center justify-between text-xs text-gray-400 pt-3 border-t border-gray-100">
        <span>
          Provider: <span className="font-medium text-gray-600">{assessment.llm_provider}</span>
        </span>
        <span>
          {new Date(assessment.assessment_timestamp).toLocaleString()}
        </span>
      </div>

      {reasoning && (
        <div className="mt-4 p-3 bg-gray-50 rounded-lg">
          <p className="text-xs font-medium text-gray-500 mb-1">REASONING</p>
          <p className="text-sm text-gray-700 whitespace-pre-wrap">{reasoning}</p>
        </div>
      )}
    </div>
  );
}
