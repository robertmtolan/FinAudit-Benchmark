import { useState } from 'react';
import { BIBTEX, COMMANDS, SITE } from '../config';
import { trackMethodologyFaqExpand, trackReproduceCommandCopy } from '../lib/analytics';
import { CopyButton, ExternalIcon } from './ui';

export function Reproduce() {
  const [index, setIndex] = useState(0);
  const active = COMMANDS[index]!;
  return (
    <section id="reproduce" className="shell mt-10 border-t-2 border-line pt-4">
      <p className="kicker">Reproducibility &amp; Citation</p>
      <div className="mt-3 grid gap-7 md:grid-cols-[1.3fr_1fr]">
        <div className="min-w-0">
          <h2 className="section-title">Run the benchmark</h2>
          <div className="mt-4 flex flex-wrap gap-x-5 border-b border-rule text-sm" role="tablist" aria-label="Evaluation CLI">
            {COMMANDS.map(({ label }, i) => (
              <button key={label} role="tab" aria-selected={index === i} tabIndex={index === i ? 0 : -1}
                id={`cli-${i}`} aria-controls="command" onClick={() => setIndex(i)}
                className="border-b-2 border-transparent pb-2 aria-selected:border-claret aria-selected:font-semibold aria-selected:text-claret"
                onKeyDown={(e) => {
                  if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(e.key)) return;
                  e.preventDefault();
                  const n = COMMANDS.length;
                  const next = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + n) % n;
                  setIndex(next);
                  document.getElementById(`cli-${next}`)?.focus();
                }}>{label}</button>
            ))}
          </div>
          <div role="tabpanel" id="command" aria-labelledby={`cli-${index}`} className="bg-paper-deep p-4">
            <pre className="mb-3 text-[13px] break-words whitespace-pre-wrap">{active.command}</pre>
            <CopyButton key={index} text={active.command} label="Copy command" onCopied={() => {
              const lbl = active.label.toLowerCase();
              const cmdType = lbl.includes('inspect') ? 'inspect_ai' : lbl.includes('lm') ? 'lm_eval' : active.command.includes('pip install') ? 'pip' : 'cli_run';
              trackReproduceCommandCopy(cmdType);
            }} />
          </div>
          <details id="submit" className="method" onToggle={(e) => { if (e.currentTarget.open) trackMethodologyFaqExpand('submit_model_run'); }}>
            <summary>Submit a model run</summary>
            <p className="my-2">Use a pinned release. Add the measured results, traces and exact command under <code>submissions/&lt;org&gt;_&lt;model&gt;_&lt;YYYYMMDD&gt;/</code>. Keep the harness logs and verify the bundle against the <a className="action" href={SITE.data.schema}>public schema</a>.</p>
            <a href={SITE.links.newPullRequest} className="action">Open a pull request <ExternalIcon /></a>
          </details>
        </div>
        <div id="cite" className="min-w-0 md:border-l md:border-rule md:pl-7">
          <h2 className="section-title">Cite this work</h2>
          <p className="my-4 font-serif text-lg leading-snug">
            {SITE.author} (2026). <em>{SITE.name}. Measuring Silent Failure Rate, Selective Abstention, and Routing Efficiency on Pinned Global Primary Filings.</em>
          </p>
          <p className="mb-4 font-mono text-xs text-ink-muted">
            Version 0.9.0 · <a href={SITE.links.zenodo} className="text-pass hover:underline">DOI {SITE.doi}</a> ·{' '}
            <a href={SITE.links.paper} className="text-pass hover:underline">Paper PDF</a> ·{' '}
            <a href={SITE.links.huggingface} className="text-pass hover:underline">Hugging Face</a>
          </p>
          <CopyButton text={BIBTEX} label="Copy BibTeX" onCopied={() => trackReproduceCommandCopy('bibtex_cite')} />
          <details className="method" onToggle={(e) => { if (e.currentTarget.open) trackMethodologyFaqExpand('view_bibtex'); }}>
            <summary>View BibTeX</summary>
            <pre className="mt-2 text-xs break-all whitespace-pre-wrap">{BIBTEX}</pre>
          </details>
        </div>
      </div>
    </section>
  );
}
