import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode><main className="mx-auto min-h-screen max-w-md p-6"><h1>Kiraiva</h1></main></StrictMode>,
)
