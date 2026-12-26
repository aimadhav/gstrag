import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import './styles.css';
import './refinements.css';
import './admin.css';
import './revamp.css';
import '@fontsource-variable/manrope';
import './typography.css';

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
