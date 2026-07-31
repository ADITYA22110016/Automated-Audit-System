import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuditDetail } from './pages/AuditDetail'
import { AuditList } from './pages/AuditList'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AuditList />} />
        <Route path="/audits/:auditId" element={<AuditDetail />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
