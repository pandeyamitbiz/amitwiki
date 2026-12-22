import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, NavLink, Route, Routes, useParams } from 'react-router-dom';
import { Edit } from './pages/Edit';
import { ActivityLog } from './pages/ActivityLog';
import { Feedback } from './pages/Feedback';
import { List } from './pages/List';
import { Overview } from './pages/Overview';
import { Publish } from './pages/Publish';
import { TABLES } from './tables';
import './styles.css';

const groups = ['Wiki', 'Apps'] as const;

// A new key per table, so one table's search never carries over to the next.
const ListFor = () => <List key={useParams().table} />;

function Shell() {
  return (
    <div className="shell">
      <nav className="side">
        <div className="brand">Hub admin</div>
        <NavLink to="/" end>Overview</NavLink>
        <NavLink to="/feedback">Feedback</NavLink>
        <NavLink to="/activity">Activity</NavLink>
        {groups.map((g) => (
          <div key={g}>
            <div className="group">{g}</div>
            {Object.entries(TABLES).filter(([, d]) => d.group === g).map(([k, d]) => <NavLink key={k} to={`/${k}`}>{d.label}</NavLink>)}
            {g === 'Apps' && <NavLink to="/publish">Publish</NavLink>}
          </div>
        ))}
      </nav>
      <main className="main">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/feedback" element={<Feedback />} />
          <Route path="/activity" element={<ActivityLog />} />
          <Route path="/publish" element={<Publish />} />
          <Route path="/:table" element={<ListFor />} />
          <Route path="/:table/:id" element={<Edit />} />
        </Routes>
      </main>
    </div>
  );
}

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 10_000 } } });

createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={queryClient}><BrowserRouter><Shell /></BrowserRouter></QueryClientProvider>,
);
