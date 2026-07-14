import { clsx } from 'clsx';

interface RiskBadgeProps {
  level: string;
  className?: string;
}

const levelStyles: Record<string, string> = {
  low: 'badge-risk-low',
  medium: 'badge-risk-medium',
  high: 'badge-risk-high',
  critical: 'badge-risk-critical',
};

export default function RiskBadge({ level, className }: RiskBadgeProps) {
  return (
    <span className={clsx(levelStyles[level] || 'badge-risk-low', className)}>
      {level.toUpperCase()}
    </span>
  );
}
