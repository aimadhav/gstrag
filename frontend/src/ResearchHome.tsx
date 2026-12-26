import { useState } from 'react';
import { ArrowRight, ArrowUpRight, Bell, BookOpen, FileText, Layers3, MessageCircle, Search, ShieldCheck, History, ChevronRight } from 'lucide-react';
import { dateLabel } from './helpers';
import { Busy, Empty, ErrorNotice, PageHeading } from './ui';
import type { PublishedNotification } from './types';
import bharatHero from './assets/bharat-gst-hero.png';

/** AI-generated decorative artwork; Bharat GST is an independent project. */
export function HeritageArt() {
  return <img className="heritage-art" src={bharatHero} alt="" aria-hidden="true" width={2172} height={724} fetchPriority="high" />;
}

export function ResearchHero() {
  return <header className="research-hero"><div className="hero-copy"><span className="eyebrow">INDIA’S GST RESEARCH ASSISTANT <i /></span>
    <h1>Clear GST answers<br />for a stronger Bharat.</h1>
    <p>Explore GST provisions and notifications with document-backed<br className="desktop-break" /> answers, clear references and review when needed.</p>
    <div className="hero-assurance"><ShieldCheck size={15} />Document-backed. Reviewed when needed.</div></div><HeritageArt /></header>;
}

const starters = [
  { icon: FileText, title: 'Explain a provision', description: 'Understand a concept in plain English', prompt: 'Explain the meaning of composite supply and the conditions that need to be checked.' },
  { icon: Layers3, title: 'Understand a transaction', description: 'Look at the facts that matter', prompt: 'I need help classifying a bundled supply. Which transaction facts should I provide?' },
  { icon: BookOpen, title: 'Interpret a notification', description: 'Check its scope and effective date', prompt: 'Help me understand a GST notification. I will provide its number, year and the transaction context.' },
  { icon: MessageCircle, title: 'Ask a follow-up', description: 'Go deeper with the relevant context', prompt: 'I have a follow-up about a GST explanation. Here are the earlier question and the additional facts: ' },
];

export function QuickStarts({ onPrompt }: { onPrompt: (text: string) => void }) {
  return <section className="quick-starts" aria-label="Question starters"><div className="section-caption"><h2>Start with a good question.</h2><span>A few ways to begin</span></div>
    <div className="starter-grid">{starters.map(({ icon: Icon, title, description, prompt }) => <button key={title} className="starter-card" onClick={() => onPrompt(prompt)}><span className="starter-icon"><Icon size={22} strokeWidth={1.6} /></span><span><strong>{title}</strong><small>{description}</small></span><ArrowRight size={17} /></button>)}</div>
    <p className="research-disclaimer">An independent research project. Not affiliated with the Government of India.<br />Answers depend on the loaded documents and are not a substitute for professional tax advice.</p>
  </section>;
}

export function NotificationRail({ rows, loading, error, onAll, onPrompt }: { rows: PublishedNotification[]; loading: boolean; error: string; onAll: () => void; onPrompt: (text: string) => void }) {
  return <section className="notification-rail" aria-label="Published notifications"><div className="rail-heading"><h2>Workspace updates</h2><button onClick={onAll}>See all <ArrowUpRight size={12} /></button></div>
    <p className="rail-caption">Available in this workspace</p><ErrorNotice error={error} />
    {loading ? <Busy text="Loading notifications…" /> : !error && (rows.length ? <ol className="notification-timeline">{rows.slice(0, 3).map(row => <li key={row.key}><button onClick={() => onPrompt(`Explain ${row.title}, including its scope, conditions and effective date.`)}><time dateTime={row.issued_on}>{dateLabel(row.issued_on)}</time><strong>{row.title}</strong><span>Effective {dateLabel(row.effective_from)}</span></button></li>)}</ol> : <p className="rail-empty">No published notifications yet. New PDFs appear here after publication.</p>)}
    <p className="rail-source-note">Published corpus only.<br />Not a complete or live government feed.</p>
  </section>;
}

export function ResearchShortcuts({ onNotifications, onHistory, onQuestion }: { onNotifications: () => void; onHistory: () => void; onQuestion: () => void }) {
  return <section className="research-shortcuts" aria-label="Research shortcuts"><h2>Useful shortcuts</h2>
    <button onClick={onNotifications}><span className="shortcut-icon violet"><Search size={18} /></span><span><strong>Notification search</strong><small>Find a published notification</small></span><ChevronRight size={14} /></button>
    <button onClick={onHistory}><span className="shortcut-icon blue"><History size={18} /></span><span><strong>Conversation history</strong><small>Revisit your research</small></span><ChevronRight size={14} /></button>
    <button onClick={onQuestion}><span className="shortcut-icon mint"><MessageCircle size={18} /></span><span><strong>Ask a new question</strong><small>Start with the relevant facts</small></span><ChevronRight size={14} /></button>
  </section>;
}

export function NotificationsView({ rows, loading, error, onRetry, onPrompt }: { rows: PublishedNotification[]; loading: boolean; error: string; onRetry: () => void; onPrompt: (text: string) => void }) {
  const [search, setSearch] = useState('');
  const filtered = rows.filter(row => `${row.title} ${row.issued_on} ${row.effective_from}`.toLowerCase().includes(search.toLowerCase()));
  return <section className="content-page notification-page"><PageHeading eyebrow="YOUR RESEARCH · NOTIFICATIONS" title="Updates in your workspace." subtitle="Browse the notifications published to the loaded corpus. A listing does not establish current applicability or a complete amendment chain." />
    <div className="notification-toolbar"><label className="search-input"><Search size={18} /><input aria-label="Search published notifications" placeholder="Search by number, year or date…" value={search} onChange={e => setSearch(e.target.value)} /></label><button className="button secondary" onClick={onRetry}>Refresh notifications</button></div>
    <ErrorNotice error={error} />{loading ? <Busy text="Loading notifications…" /> : !error && <><p className="notification-total">{filtered.length} notification{filtered.length === 1 ? '' : 's'} · Published corpus only</p><div className="notification-catalog">{filtered.map(row => <article key={row.key}><span className="notification-document"><FileText size={25} /></span><div><span className="eyebrow">CENTRAL GOVERNMENT · GST</span><h2>{row.title}</h2><p>Issued {dateLabel(row.issued_on)} <span>·</span> Effective {dateLabel(row.effective_from)}</p></div><button className="button secondary" onClick={() => onPrompt(`Explain ${row.title}, including its scope, conditions and effective date.`)}>Ask about this <ArrowRight size={15} /></button></article>)}</div>{!filtered.length && <Empty title={search ? 'No matching notifications.' : 'No published notifications yet.'} text={search ? 'Try a notification number or year.' : 'An admin can add and review PDFs, then publish them to the corpus. Staged files are not shown here.'} />}</>}
  </section>;
}
