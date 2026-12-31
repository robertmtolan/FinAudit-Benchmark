import { SITE } from '../config';
import { dataUrl } from '../lib/data';

export function SiteFooter() {
  return (
    <footer className="shell mt-10 border-t-4 border-double border-line py-5 text-xs text-ink-muted">
      <div className="flex flex-wrap justify-between gap-3">
        <p>
          {SITE.name} · v{SITE.version} · By{' '}
          <a href={SITE.links.home} className="font-serif underline decoration-rule underline-offset-2 hover:text-pass">
            {SITE.author}
          </a>{' '}
          (<a href={SITE.links.home} className="hover:text-pass">roberttolan.com</a>) ·{' '}
          <a href={SITE.links.license}>{SITE.license} License</a>
        </p>
        <div className="flex flex-wrap gap-x-4 gap-y-2">
          <a href={SITE.links.paper} className="hover:text-pass">Paper (PDF)</a>
          <a href={SITE.links.repo} className="hover:text-pass">GitHub</a>
          <a href={SITE.links.huggingface} className="hover:text-pass">Hugging Face</a>
          <a href={SITE.links.zenodo} className="font-mono hover:text-pass">DOI {SITE.doi}</a>
        </div>
        <a href="#top">Back to top ↑</a>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <p>
          Independent research. Not affiliated with or endorsed by any securities regulator. Not investment, accounting, audit or legal advice.
          Filing-level data-set lookup uses{' '}
          <a href="https://github.com/HansjoergW/sec-fincancial-statement-data-set" className="underline decoration-rule underline-offset-2 hover:text-pass">
            secfsdstools
          </a>{' '}
          by Hansjoerg Wingeier (Apache-2.0). Those conditions are implemented and not yet evaluated.
        </p>
        <div className="flex flex-wrap gap-x-4 gap-y-1 font-mono">
          <a href={dataUrl(SITE.data.step2)}>step2_twin_pairs.json</a>
          <a href={dataUrl('data/withdrawal.json')}>withdrawal.json</a>
          <a href="/llms.txt">llms.txt</a>
        </div>
      </div>
    </footer>
  );
}
