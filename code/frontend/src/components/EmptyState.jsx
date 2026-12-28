import React from 'react';
import { useNavigate } from 'react-router-dom';
import { FlaskConical, Play } from 'lucide-react';

export default function EmptyState({
  title = 'No analysis run loaded',
  description = 'Configure your component requirements in Agent 1 or launch a quick screening run.',
  actionLabel = 'Configure Requirements',
  actionTo = '/agents/requirements',
}) {
  const navigate = useNavigate();
  return (
    <div className="panel flex flex-col items-center justify-center py-16 px-6 text-center">
      <div className="rounded-full bg-teal-50 p-4 text-tealbrand-600">
        <FlaskConical className="h-8 w-8" />
      </div>
      <h3 className="mt-4 text-lg font-bold text-slate-900">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-slate-500">{description}</p>
      <button
        type="button"
        onClick={() => navigate(actionTo)}
        className="btn-primary mt-5"
      >
        <Play className="h-4 w-4" />
        {actionLabel}
      </button>
    </div>
  );
}
