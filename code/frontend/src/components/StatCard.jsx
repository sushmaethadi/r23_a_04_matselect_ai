import React from 'react';

export default function StatCard({
  label,
  value,
  sublabel,
  icon: Icon,
  accent = 'teal',
}) {
  const accents = {
    teal: 'bg-teal-50 text-tealbrand-700 border-teal-100',
    navy: 'bg-slate-100 text-navy-900 border-slate-200',
    emerald: 'bg-emerald-50 text-emerald-700 border-emerald-100',
    amber: 'bg-amber-50 text-amber-700 border-amber-100',
    rose: 'bg-rose-50 text-rose-700 border-rose-100',
  };

  return (
    <div className="panel p-5 transition hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {label}
          </p>
          <p className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
            {value}
          </p>
          {sublabel && (
            <p className="mt-1 text-xs text-slate-500">{sublabel}</p>
          )}
        </div>
        {Icon && (
          <div className={`rounded-lg border p-2.5 ${accents[accent] || accents.teal}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
