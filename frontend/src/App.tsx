import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import JobsList from './pages/JobsList';
import JobDetail from './pages/JobDetail';
import JobCreate from './pages/JobCreate';
import SchedulesList from './pages/SchedulesList';
import ScheduleDetail from './pages/ScheduleDetail';
import ScheduleCreate from './pages/ScheduleCreate';

function App() {
  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/jobs" element={<JobsList />} />
          <Route path="/jobs/new" element={<JobCreate />} />
          <Route path="/jobs/:id" element={<JobDetail />} />
          <Route path="/schedules" element={<SchedulesList />} />
          <Route path="/schedules/new" element={<ScheduleCreate />} />
          <Route path="/schedules/:id" element={<ScheduleDetail />} />
        </Routes>
      </Layout>
    </Router>
  );
}

export default App;

