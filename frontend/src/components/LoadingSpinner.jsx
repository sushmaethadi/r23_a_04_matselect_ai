import React from 'react';
import { Loader2 } from 'lucide-react';

export default function LoadingSpinner({ label = 'Running seven-agent workflow...' }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white py-14 px-6 text-center">
      <Loader2 className="h-8 w-8 animate-spin text-tealbrand-600" />
      <p className="mt-3 text-sm font-semibold text-slate-800">{label}</p>
      <p className="mt-1 text-xs text-slate-500">
        Verifying source evidence before applying condition checks and ranking.
      </p>
    </div>
  );
}
