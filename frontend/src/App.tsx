import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Shell } from "./components/Shell";
import { Loading } from "./components/ui";
import ClassPage from "./pages/Class";

const Decides = lazy(() => import("./pages/Decides"));
const Upload = lazy(() => import("./pages/Upload"));

export default function App() {
  return (
    <BrowserRouter basename="/app">
      <Shell>
        <Suspense fallback={<Loading />}>
          <Routes>
            <Route path="/" element={<ClassPage />} />
            <Route path="/decides" element={<Decides />} />
            <Route path="/upload" element={<Upload />} />
            {/* Old pages, merged into the three above: keep bookmarks working. */}
            <Route path="/tips" element={<Navigate to="/" replace />} />
            <Route path="/uncertainty" element={<Navigate to="/decides" replace />} />
            <Route path="/validation" element={<Navigate to="/decides" replace />} />
            <Route path="/transparency" element={<Navigate to="/decides" replace />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </Shell>
    </BrowserRouter>
  );
}
