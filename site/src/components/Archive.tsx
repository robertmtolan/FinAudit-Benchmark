import { SITE } from '../config';
import { dataUrl } from '../lib/data';

const FILES = [
  ['results.json', 'Track A results (12 tasks, 13 model runs)'],
  ['traces.json', 'Track A audit traces'],
  ['schema.json', 'JSON Schema for the Track A files'],
  ['baselines.json', 'Track A offline baselines'],
  ['adversarial_pilot.json', 'Adversarial forensic pilot'],
  ['corpus.json', 'Pinned global filing corpus'],
  ['withdrawal.json', 'Withdrawn pilot runs'],
] as const;

export function Archive() {
  return (
    <section id="archive" className="shell mt-10 border-t border-rule pt-4" aria-labelledby="archive-title">
      <h2 id="archive-title" className="kicker">v0.9.0 archive</h2>
      <p className="mt-2 max-w-3xl text-sm text-ink-soft">
        Data from release v0.9.0. It is not part of the v{SITE.version} paper and is kept for reference.
      </p>
      <ul className="mt-2 grid gap-y-1 font-mono text-xs sm:grid-cols-2">
        {FILES.map(([file, label]) => (
          <li key={file}>
            <a href={dataUrl(`data/${file}`)} className="text-pass hover:underline">{file}</a>{' '}
            <span className="font-sans text-ink-muted">{label}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
