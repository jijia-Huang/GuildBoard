import "./App.css";
import { HashRouter, Navigate, Route, Routes } from "react-router-dom";

import { GuidanceProvider } from "./components";
import { McpConnectionProvider } from "./mcp/McpConnectionProvider";
import { AppShell } from "./shell/AppShell";

import { BoardPage } from "./pages/BoardPage";
import { ConnectionPage } from "./pages/ConnectionPage";
import { NextTaskPage } from "./pages/NextTaskPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { TaskDetailPage } from "./pages/TaskDetailPage";
import { TaskEditPage } from "./pages/TaskEditPage";

export default function App() {
  return (
    <GuidanceProvider>
      <McpConnectionProvider>
        <HashRouter>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/" element={<Navigate to="/board" replace />} />
              <Route path="/board" element={<BoardPage />} />
              <Route path="/tasks/new" element={<TaskEditPage />} />
              <Route path="/tasks/:taskId" element={<TaskDetailPage />} />
              <Route path="/tasks/:taskId/edit" element={<TaskEditPage />} />
              <Route path="/next" element={<NextTaskPage />} />
              <Route path="/connection" element={<ConnectionPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Routes>
        </HashRouter>
      </McpConnectionProvider>
    </GuidanceProvider>
  );
}
