import { ShieldCheck, Info } from 'lucide-react';
import { UIStrings } from '../i18n/translations';

interface DisclaimerBannerProps {
  t: UIStrings;
}

export function DisclaimerBanner({ t }: DisclaimerBannerProps) {
  return (
    <div className="rounded-xl border border-amber-500/30 bg-[#0F172A] text-[#FAFAF9] p-4 shadow-sm">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <Info className="h-5 w-5 shrink-0 text-[#D97706] mt-0.5" />
          <div>
            <p className="text-sm font-semibold text-amber-300">{t.disclaimerTitle}</p>
            <p className="mt-1 text-xs sm:text-sm text-slate-300 leading-relaxed">
              {t.disclaimerBody}
            </p>
          </div>
        </div>
        <div className="inline-flex shrink-0 items-center gap-1.5 self-start rounded-full border border-emerald-400/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
          <ShieldCheck className="h-3.5 w-3.5" />
          <span>{t.privacyBadge}</span>
        </div>
      </div>
    </div>
  );
}
