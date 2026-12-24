import { SITE } from '../config';
import { dataUrl } from '../lib/data';
import type { ResultsFile } from '../types/finaudit';

export function SiteFooter({ results }: { results: ResultsFile }) {
  return (
    <footer className="shell mt-10 border-t-4 border-double border-line py-5 text-xs text-ink-muted">
      <div className="flex flex-wrap justify-between gap-3">
        <p>
          {SITE.name} · By{' '}
          <a href={SITE.links.home} className="font-serif underline decoration-rule underline-offset-2 hover:text-pass">
            {SITE.author}
          </a>{' '}
          (<a href={SITE.links.home} className="hover:text-pass">roberttolan.com</a>) ·{' '}
          <a href={SITE.links.license}>{SITE.license} License</a>
        </p>
        <div className="flex flex-wrap gap-x-4 gap-y-2 font-mono">
          <span>Schema {results.schema_version}</span>
          {Object.entries(SITE.data).map(([name, path]) => <a key={name} href={dataUrl(path)}>{name}.json</a>)}
        </div>
        <a href="#top">Back to top ↑</a>
      </div>
      <p className="mt-3">Independent research. Not affiliated with or endorsed by any securities regulator. Not investment, accounting, audit or legal advice.</p>
    </footer>
  );
}
