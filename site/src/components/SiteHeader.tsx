import { SITE } from '../config';
import { ExternalIcon, GitHubIcon } from './ui';

export function SiteHeader() {
  return (
    <header id="top" className="shell">
      <div className="masthead">
        <p>
          <a href={SITE.links.home} className="font-serif hover:text-pass">roberttolan.com</a>{' '}
          <span>·</span> v0.9.0 <span>·</span> Global Primary Filings
        </p>
        <a className="nameplate" href="#top">{SITE.name}</a>
        <div className="flex items-center justify-end gap-4">
          <a href={SITE.links.paper} className="hidden sm:inline-flex sm:items-center sm:gap-1 font-medium">
            Paper (PDF) <ExternalIcon />
          </a>
          <a href={SITE.links.repo} className="flex items-center gap-2 font-semibold sm:border-l sm:border-rule sm:pl-4">
            <GitHubIcon width={17} height={17} /> GitHub <ExternalIcon />
          </a>
        </div>
      </div>
      <nav aria-label="Sections" className="sections">
        <a href="#twin-pairs">Twin-Pair Eval</a>
        <a href="#adversarial">Adversarial<span className="hidden lg:inline"> Slice</span></a>
        <a href="#leaderboard">Leaderboard</a>
        <a href="#frontier">Frontier</a>
        <a href="#corpus">Corpus</a>
        <a href="#traces">Traces</a>
        <a href="#paper">Paper</a>
        <a href="#methodology">Methodology</a>
        <a href="#reproduce">Cite</a>
      </nav>
    </header>
  );
}
