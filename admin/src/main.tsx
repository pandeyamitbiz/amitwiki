import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, NavLink, Navigate, Route, Routes } from 'react-router-dom';
import { Edit } from './pages/Edit';
import { List } from './pages/List';
import { Publish } from './pages/Publish';
import { TABLES } from './tables';
import './styles.css';

const groups = ['Wiki', 'Apps', 'Inbox'] as const;

function Shell() {
  return (
    <div className="shell">
      <nav className="side">
        <div className="brand">Hub admin</div>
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
          <Route path="/" element={<Navigate to="/entities" />} />
          <Route path="/publish" element={<Publish />} />
          <Route path="/:table" element={<List />} />
          <Route path="/:table/:id" element={<Edit />} />
        </Routes>
      </main>
    </div>
  );
}

createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={new QueryClient()}><BrowserRouter><Shell /></BrowserRouter></QueryClientProvider>,
);
